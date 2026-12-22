"""Build contiguous decision episodes. Unit = one notated bass attack."""
import json,math
from pathlib import Path
from functools import lru_cache
from collections import Counter
import numpy as np
import corpus,align

K=24
TRAIN=(1,2,3)
DEV=(4,)
TEST=(5,)
def movement(x):
    return [np.clip((x or 0)/6,-1,1),min(abs(x or 0),7)/7,float(x==0),float(x is None)]
def state(score,i):
    e=score[i];b=e['b'];f=e['family']
    def dt(n):
        if 0<=n<len(score):return math.log2(score[n]['d'])
        return 0.
    tones=set(e['parts'][0]['tones'])
    def shared(n):
        return len(tones & set(score[n]['parts'][0]['tones']))/3 if 0<=n<len(score) else 0.
    return [dt(i),dt(i-1)*.5,dt(i+1)*.5,float(e['accent']), (b-49)/12, float(e['multi']),
            float(f!='_'),float(f in ('7','65','43','42','9')),float(f=='6'),float(f in ('64','4')),
            float(e['alter']),shared(i-1),shared(i+1),*movement(e['di']),*movement(e['do'])]
FEATURES=['attacks','holds','distinct','entry','spread','late','duration','overhang','start_keys','end_keys','renew','direction','stagger','steps']
def vector(w):
    # Includes anticipations. Cap evidence at the next bass attack.
    fresh=sorted([(t,m,min(u,1.)) for m,t,u,h in w if not h])
    n=len(fresh);mm=[m for a,m,b in fresh]
    ts=[a for a,m,b in fresh]
    moves=[q-p for p,q in zip(mm,mm[1:])]
    unique=len(set(mm))
    return [
        min(n,8),sum(h and u>.05 for _,a,u,h in w),min(unique,6),
        np.clip(ts[0],-.18,.6) if n else 0.,
        min(1.,ts[-1]-ts[0]) if n else 0.,min(5,sum(a>.30 for a in ts)),
        sum(b-max(0.,a) for a,m,b in fresh)/max(1,n),
        sum(u>=1 for m,t,u,h in w if not h)/max(1,n),
        sum(a<=.18<u for m,a,u,h in w),sum(a<=.84<u for m,a,u,h in w),
        min(3,n-unique),
        np.sign(mm[-1]-mm[0]) if n>1 and ts[-1]-ts[0]>.052 else 0.,
        min(4,sum(b-a>.068 for a,b in zip(ts,ts[1:]))),
        min(4,sum(0<abs(d)<=2 and b-a>.042 for d,a,b in zip(moves,ts,ts[1:])))]
def take_windows(r,score,raw):
    gs=r['groups']
    anchors={(e['b'],g['t']) for e,g in zip(score,gs) if g['t'] is not None}
    unique={(p,t):d for p,t,d in raw}
    seen=set()
    for i,(e,g,w) in enumerate(zip(score,gs,corpus.observed(r,score))):
        if w is None:
            yield None
            continue
        t0=g['t'];dt=gs[i+1]['t']-t0
        out=[]
        for m,a,u,h in w:
            start=min((t for p,t,d in g['notes'] if p==m),key=lambda t:abs(t-t0-a*dt))
            k=m,start
            if k in anchors:continue
            if not h:
                assert k not in seen
                seen.add(k)
            off=(start+unique[k]-t0)/dt
            out.append([m-e['b'],(start-t0)/dt,off,h])
        yield out
@lru_cache(None)
def inputs():
    return corpus.get_scores(),json.loads(Path('aligned.json').read_text()),align.readzip('acord.zip')[1]
def episodes(pieces):
    scores,takes,midi=inputs()
    out=[]
    for r in takes:
        wid=r['piece']
        if wid not in pieces:continue
        score=scores[wid]
        key=wid,r['player'],r['take']
        run=[]
        for i,w in enumerate(take_windows(r,score,midi[key])):
            if w is None:
                if run:out.append(run)
                run=[];continue
            e=score[i]
            run.append(dict(x=state(score,i),v=vector(w),notes=w,ref=(*key,i),d=e['d'],b=e['b'],
                            tones=[(x-e['b'])%12 for x in e['parts'][0]['tones']],multi=e['multi']))
        if run:out.append(run)
    return out

def distances(x,c):
    return ((x*x).sum(1)[:,None]+(c*c).sum(1)[None,:]-2*x@c.T).clip(0)
def fit(runs):
    rows=[q for run in runs for q in run]
    v=np.array([q['v'] for q in rows],dtype=np.float64)
    mu=v.mean(0);sd=v.std(0).clip(.07)
    x=((v-mu)/sd).clip(-4,4)
    rng=np.random.default_rng(314);best=1.e9
    for trial in range(5):
        c=[x[rng.integers(len(x))]]
        for _ in range(1,K):
            d=distances(x,np.asarray(c)).min(1)
            c.append(x[rng.choice(len(x),p=d/d.sum())])
        c=np.stack(c)
        for _ in range(60):
            d=distances(x,c);labels=d.argmin(1)
            new=np.stack([x[labels==i].mean(0) if np.any(labels==i) else c[i] for i in range(K)])
            if np.allclose(c,new):break
            c=new
        loss=d.min(1).mean()
        if loss<best:best=loss;centers=c
    book=dict(center=centers.tolist(),mu=mu.tolist(),sd=sd.tolist(),error=best,names=FEATURES)
    return book

def label(runs,book):
    rows=[q for run in runs for q in run]
    v=np.array([q['v'] for q in rows])
    d=distances(((v-book['mu'])/book['sd']).clip(-4,4),np.asarray(book['center']))
    for q,y,r in zip(rows,d.argmin(1),d.min(1)):q['y']=int(y);q['dist']=float(r)
    return runs
def prepare():
    runs=episodes(TRAIN);book=fit(runs);label(runs,book)
    rows=[q for run in runs for q in run]
    counts=Counter(q['y'] for q in rows)
    book['train']=dict(runs=len(runs),windows=len(rows),positions=len(set((q['ref'][0],q['ref'][-1]) for q in rows)),
                   attacks=sum(sum(not n[-1] for n in q['notes']) for q in rows),counts=counts)
    Path('models/actions.json').write_text(json.dumps(book,indent=1))
    print(book['train'])
    # Separate measured execution examples from the learned policy.
    Path('models/touches.json').write_text(json.dumps([{k:v for k,v in q.items() if k!='v'} for q in rows],separators=(',',':')))
    return runs,book
def load(pieces):
    return label(episodes(pieces),json.loads(Path('models/actions.json').read_text()))
if __name__=='__main__':prepare()
