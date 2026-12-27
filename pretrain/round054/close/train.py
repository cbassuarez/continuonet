"""Estimate conditional movement, widths and continued activity on real terminal basses."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
import sys,json
import numpy as np
D=Path(__file__).resolve().parent
R=D.parents[2]
sys.path[:0]=[str(D.parent),str(D.parent/'terminal'),str(R/'player')]
import measure,closing54 as law

def dump(path,doc):path.write_text(json.dumps(doc,indent=1,allow_nan=False)+'\n')
def load():
    terminal,_,counts=measure.extract()
    tags={(r['w'],r['m'],r['take']):r for r in terminal}
    assert len(tags)==173
    raw=measure.align.readzip(measure.AZ)[1]
    src=measure.corpus
    music={w:src.prepare(s,src.SIG[w]) for w,s in src.scores(measure.AZ).items()}
    for data in json.loads(measure.ALIGN.read_bytes()):
        w,m,k=tag=data['piece'],data['player'],data['take']
        if tag not in tags:continue
        row=tags[tag]
        seq=music[w]
        notes=raw[tag]
        ids,times=measure.scan.verified(seq,data['groups'],notes)
        anchor=set(ids)
        spans=dict(measure.scan.spans(seq,times))
        past=[]
        for i in range(len(seq)-2,max(-1,len(seq)-18),-1):
            if i not in spans:break
            a,b,_,d=spans[i]
            keys=[((t-a)*1000,p,(t+u-a)*1000) for j,(p,t,u) in enumerate(notes) if a<=t<b and j not in anchor]
            past.insert(0,law.point(seq[i]['b'],d,1000*(b-a),keys))
        row['x']=law.features(seq[-1]['d'],past)
        row['y']=2 if row['repeated'] or row['return_or_figure'] else int(row['label']=='spread')
    return terminal

def weights(rows):
    n=Counter((r['w'],r['m']) for r in rows)
    m=Counter(w for w,_ in n)
    return np.array([1/(len(m)*m[r['w']]*n[r['w'],r['m']]) for r in rows])

def fit(rows,size):
    assert {r['w'] for r in rows}=={1,2,3}
    x=np.array([r['x'][:size] for r in rows])
    y=np.eye(3)[[r['y'] for r in rows]]
    w=weights(rows)
    b=np.zeros((size,3))
    for i in range(6000):
        p=np.exp(x@b)
        p/=p.sum(axis=1,keepdims=True)
        g=x.T@((p-y)*w[:,None])
        g[1:]+=.02*b[1:]
        if np.max(abs(g))<1e-10:break
        b-=.7*g
    assert np.max(abs(g))<1.e-8
    return b

def score(rows,p):
    w=weights(rows)
    y=np.eye(3)[[r['y'] for r in rows]]
    return dict(n=len(rows),support=y.sum(0).tolist(),observed=(w@y).tolist(),predicted=(w@p).tolist(),
        loss=float(-w@(np.log(p)*y).sum(1)),brier=float(w@((p-y)**2).sum(1)),
        calibration=float(np.sum(abs(w@(p-y)))/2))

def atoms(rows):
    # Fractional assignment to the width quartiles avoids overweighting a player.
    rows=sorted(rows,key=lambda r:r['width'])
    m=weights(rows)
    ends=np.cumsum(m)
    out=[]
    for i in range(4):
        sub=np.maximum(0,np.minimum(ends,(i+1)/4)-np.maximum(ends-m,i/4))
        assert abs(sub.sum()-.25)<1e-9
        out.append([float(round(sub@np.array([r[k] for r in rows])*4,3)) for k in ('gap1','gap2')])
    return out

def energy(rows,x,w):
    y=np.array([[r['gap1'],r['gap2']] for r in rows])
    def dist(a,b):return np.linalg.norm(a[:,None,:]-b[None,:,:],axis=2)
    return float(weights(rows)@dist(y,x)@w-.5*w@dist(x,x)@w)

def main():
    rows=load()
    tr=[r for r in rows if r['w']<=3]
    old=json.loads((R/'local/round053/player-6dcb41c88097/r049/gaps49.json').read_bytes())
    other=np.array(old['atoms'])
    prev=np.column_stack((other[:,1]*other[:,2],other[:,1]*(1-other[:,2])))*1000
    up=[r for r in tr if r['post_up3']]
    samples=np.array(atoms(up))
    model=dict(anchors=len(tr),three=len(up),gaps=samples.tolist())
    out=dict(groups={},conditional={},timing={},available=len(rows),
        pins={str(f.relative_to(R)):sha256(f.read_bytes()).hexdigest() for f in
                 (D/'PLAN.md',D.parent/'terminal/measure.py',D.parent/'closing54.py',measure.AZ,measure.ALIGN)})
    def summarize(rs):
        return dict(n=len(rs),people=len({r['m'] for r in rs}),support=Counter(r['label'] for r in rs),
                    motion=sum(bool(r['y']==2) for r in rs),post3=sum(bool(r['post_up3']) for r in rs))
    for w in range(1,6):out['groups'][w]=summarize([r for r in rows if r['w']==w])
    for type_,n in [('prior',1),('recent',7),('long',11)]:
        b=fit(tr,n)
        if n==1:model['prior']=(np.exp(b[0])/np.exp(b[0]).sum()).tolist()
        hold={m:fit([r for r in tr if r['m']!=m],n) for m in sorted({r['m'] for r in tr})}
        v=out['conditional'][type_]=dict(weights=b.T.tolist())
        for w in [0,4,5]:
            rs=tr if w==0 else [r for r in rows if r['w']==w]
            for kind in ['fixed','excluded']:
                p=np.exp(np.array([r['x'][:n]@(b if kind=='fixed' else hold[r['m']]) for r in rs]))
                v[str(w)+kind]=score(rs,p/p.sum(1,keepdims=True))
            print(type_,w,[round(v[str(w)+k][field],4) for k in ('fixed','excluded') for field in ('loss','brier')])
    for k in ('post_up3','free_up3'):
        for w in [4,5]:
            rs=[r for r in rows if r['w']==w and r[k]]
            e=out['timing'][k+str(w)]=summarize(rs)
            if rs:e.update(old=energy(rs,prev,other[:,0]),new=energy(rs,samples,np.ones(4)/4))
            print(w,k,e)
    comp=out['conditional']
    def good(mode):
        return all(comp[mode][str(w)+k][f]<comp['prior'][str(w)+k][f]
                 for w in (4,5) for k in ('fixed','excluded') for f in ('loss','brier'))
    if good('recent'):model['weights']=comp['recent']['weights']
    if good('long') and (not good('recent') or all(comp['long'][str(w)+'fixed']['loss']<
            comp['recent'][str(w)+'fixed']['loss'] for w in (4,5))):model['weights']=comp['long']['weights']
    print(model)
    dump(D/'results.json',out)
    dump(D/'closing54.json',model)
if __name__=='__main__':main()
