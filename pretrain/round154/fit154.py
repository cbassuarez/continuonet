"""Group-disjoint development, one forecast conditional on remaining in the grip."""
import sys,gzip,json
from pathlib import Path
from collections import defaultdict,Counter
from hashlib import sha256
from typing import NamedTuple
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import observe154 as obs
import network154 as net
from observe154 import D,L,digest,read
TRIAD='triad'
MIRROR=str.maketrans('012','210')
ROUND=8

class Row(NamedTuple):
    work:str
    author:str
    shape:str
    ranks:str
    lo:int
    hi:int
    fast:int
    y:int
    n:int
    uploader:str

def rows(data,hand='upper'):
    return [Row(r['work'],r['author'],shape,x,u,v,fast,int(y=='returns'),n,r['uploader'])
       for k,r in sorted(data.items()) for shape,y,fast,x,u,v,phase,n in r[hand]
       if y in ('returns','through')]

def design_weights(rr):
    sums=Counter()
    for r in rr:sums[r.work]+=r.n
    total=sum(sums.values())
    return np.array([r.n*.5*(1/total+1/(len(sums)*sums[r.work]))for r in rr],np.float32)

def canon(x):return min(x,x.translate(MIRROR))

def counts(rr,w):
    stats=defaultdict(lambda:[0.,0.])
    n=sum(r.n for r in rr)
    for r,a in zip(rr,w):
        for key in features(r):
            z=stats[key]
            z[0]+=float(a)*n*r.y;z[1]+=float(a)*n
    return stats

def features(r):
    yield ''
    yield r.shape
    for j in range(2,min(len(r.ranks),8)+1):
        x=r.ranks[-j:]
        yield r.shape+':'+x
        yield r.shape+'~'+canon(x)

def count_pred(stats,r,depth,pool=False):
    a,b=stats['']
    p=(a+1)/(b+2)
    if not depth:return p
    a,b=stats.get(r.shape,(0,0))
    p=(a+5*p)/(b+5)
    for j in range(2,min(len(r.ranks),depth)+1):
        t=r.ranks[-j:]
        key=r.shape+('~'+canon(t) if pool else ':'+t)
        a,b=stats.get(key,(0,0))
        p=(a+5*p)/(b+5)
    return p

def fit(rr):
    w=design_weights(rr)
    y=np.array([r.y for r in rr],np.float32)
    assert abs(w.sum()-1)<1.e-5
    tri=np.array([r.shape==TRIAD for r in rr])
    adjust=w*.45+.55*w*tri/sum(w[tri],0.)
    result=dict(counts=dict(counts(rr,w)),nets={})
    for steps,byte in [(2,False),(12,False),(12,True)]:
        x=net.design(rr,steps)
        p=net.train(net.start(),x,y,w,byte=byte)
        label=('byte' if byte else 'full')+str(steps)
        result['nets'][label]={k:v.tolist()for k,v in p.items()}
        if steps==12:
            net.train(p,x,y,adjust,steps=8,rate=.008,byte=byte)
            result['nets'][label+'tri']={k:v.tolist()for k,v in p.items()}
    return result

def forecast(obj,rr,reset=False):
    if reset:rr=[r._replace(ranks=r.ranks[-2:])for r in rr]
    s=obj['counts']
    out={}
    for d in range(9):
        for pool in range(1+int(d>=2)):
            name=('mirror'if pool else 'count')+str(d)
            out[name]=np.array([count_pred(s,r,d,pool)for r in rr])
    out['period']=np.array([
        (1./8 if len(r.ranks)>2 and len(set(r.ranks[-3:]))==3 else p)
        for r,p in zip(rr,out['count0'])])
    for name,weights in obj['nets'].items():
        p={k:np.asarray(v,dtype=np.float32)for k,v in weights.items()}
        x=net.design(rr,2 if '12'not in name else 12)
        for tag,pars in [('',p)]+[('.q'+str(b),net.decode(net.encode(p,b)))for b in (8,4)]:
            out[name+tag]=net.logistic(net.forward(pars,x)[0]).astype(float)
    return out

def summary(rr,p,weights=None):
    w=np.array([r.n for r in rr],float)if weights is None else np.asarray(weights,float)
    assert len(rr)==len(p)==len(w) and (w>=0).all() and np.isfinite(p).all()
    if not w.sum():return dict(works=0,events=0)
    p=np.clip(p,1.e-7,1-1.e-7)
    y=np.array([r.y for r in rr])
    work,indices=np.unique([r.work for r in rr],return_inverse=True)
    groups=np.bincount(indices,weights=w)
    macro=w/np.maximum(groups[indices],1.e-12)/(groups>0).sum()
    loss=np.where(y,-np.log(p),-np.log1p(-p))
    binid=np.minimum(9,(10*p).astype(int))
    ece=abs(np.bincount(binid,weights=macro*(p-y))).sum()
    def num(x):return round(float(x),ROUND)
    return dict(works=int((groups>0).sum()),events=num(w.sum()),largest=num(groups.max()),
        loss=num(macro@loss),brier=num(macro@((p-y)**2)),eventLoss=num(w@loss/w.sum()),
        predict=num(macro@p),observed=num(macro@y),accuracy=num(macro@((p>=.5)==y)),ece10=num(ece))

def evaluate(rr,pred):
    weights=np.array([r.n if r.shape=='triad' else 0 for r in rr])
    out={}
    for k,p in pred.items():
        upper=summary(rr,p)
        exact=summary(rr,p,weights)
        loss=round(.5*(upper['loss']+exact['loss']),ROUND) if exact['works']else None
        out[k]=dict(upper=upper,triad=exact,mean=loss)
        if '.q'in k and len(rr):
            ref=pred[k.split('.')[0]]
            out[k].update(error=round(float(max(abs(ref-p))),ROUND),
                flips=sum(r.n for r,t,v in zip(rr,ref,p)if (v>=.5)!=(t>=.5)))
    return out

def fold(work):
    return int.from_bytes(sha256(('R154/'+work).encode()).digest())%5

def fit_cv(rr):
    raw=[]
    summary=[]
    for i in range(5):
        held=[r for r in rr if fold(r.work)==i]
        train=[r for r in rr if fold(r.work)!=i]
        a=fit(train)
        pred=forecast(a,held)
        print(i,len(train),len(held),'events',sum(r.n for r in held),flush=True)
        summary.append(dict(fold=i,groups=len({r.work for r in held}),
            events=sum(r.n for r in held),triads=sum(r.n for r in held if r.shape==TRIAD)))
        raw.append((held,pred))
    held=[r for test,_ in raw for r in test]
    assert Counter(rr)==Counter(held)
    return dict(folds=summary,scores=evaluate(held,{k:np.concatenate([p[k] for _,p in raw])for k in raw[0][1]}))

def choose(s):
    # The clockwork forecast is a diagnostic. Quantization is a test of
    # the chosen network, never another chance to select its score.
    eligible=[k for k in s if '.'not in k and k!='period']
    for j,k in enumerate(eligible):
        if k.startswith(('count','mirror')):continue
        if abs(s[k+'.q8']['mean']-s[k]['mean'])>.003:eligible[j]=None
    eligible=[k for k in eligible if k]
    best=min(s[k]['mean']for k in eligible)
    winner=next(k for k in eligible if s[k]['mean']<=best+.003)
    return dict(short=min(('count2','mirror2'),key=lambda k:s[k]['mean']),base=winner,
                exported=winner+'.q8'if winner+'.q8'in s else winner,
                order=eligible,minimum=best)

def pins():
    return {k:digest(D/k)for k in ['FIT.md','fit-counts.json','network154.py','observe154.py',
                                   'PLAN.md','fit154.py']}

def save(path,obj):
    path.write_text(json.dumps(obj,sort_keys=True,indent=1)+'\n')

def frozen():
    f=json.loads((D/'development.json').read_bytes())
    assert f['pins']==pins()
    assert f['weights']==digest(L/'weights.json.gz')
    return f,json.loads(gzip.decompress((L/'weights.json.gz').read_bytes()))

def main():
    assert digest(obs.path('fit'))==json.loads((D/'fit-counts.json').read_bytes())['sha256']
    rr=rows(read('fit'))
    checks=net.check()
    out=fit_cv(rr)
    sel=choose(out['scores'])
    full=fit(rr)
    b=gzip.compress(json.dumps(full,sort_keys=True,separators=(',',':')).encode(),mtime=0)
    f=L/'weights.json.gz'
    report=dict(selection=sel,derivative=checks,pins=pins(),weights=sha256(b).hexdigest(),**out)
    if (D/'LOCK.md').exists():
        assert json.loads((D/'development.json').read_bytes())==report and f.read_bytes()==b
    else:
        f.write_bytes(b)
        save(D/'development.json',report)
    print(sel)
    for k,t in out['scores'].items():
        print(k,t['upper']['loss'],t['triad']['loss'],t['mean'],t.get('flips',''))
if __name__=='__main__':main()
