"""Probe novelty, recent-context matching and transfer without fitting to performances."""
from pathlib import Path
import sys,json,math
from collections import Counter,defaultdict
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from evaluate64 import read,law,train,Data,sha,write
assert sha(D/'line64.json')=='2a89d7ecbeb1f8b4af62122e71e8361e0875c8633cd1e36bceb3c885747f7693'
def mirror(x):
    return x if x[-1]>0 else tuple(-v for v in x)
def quality(data,sel,prob):
    f=data.freq*sel
    total=np.bincount(data.groups,weights=f)
    out=dict(n=int(f.sum()),works=int((total>0).sum()),scores={})
    if not out['n']:return out
    for name,p in prob.items():
        losses=-np.log(p[np.arange(len(p)),data.y])
        v=np.bincount(data.groups,weights=f*losses)/np.maximum(1,total)
        out['scores'][name]=dict(macro=float(v[total>0].mean()),micro=float(f@losses/f.sum()))
    return out
def extreme(data,w,w0):
    p0=train.forward(w0,train.encode(data.x,2))[0]
    out={'two':p0}
    for length in [2,3,4,6,8]:
        out['last'+str(length)]=train.forward(w,train.encode(data.x,length))[0]
    for j in range(0,len(data.x),3):
        np.testing.assert_allclose(out['last8'][j],law.forecast(data.x[j]),rtol=1.e-12,atol=1.e-14)
    return out
def scores(w,w0):
    fit=Data('fit')
    ref=set(map(mirror,fit.x))
    donors=defaultdict(list)
    for i,x in enumerate(fit.x):
        if len(x)==8:donors[mirror(x[-2:])].append(i)
    trials={}
    for key in ('test','external'):
        data=Data(key)
        sel=data.tags['eight']
        fresh=np.array([mirror(x)not in ref for x in data.x])
        p=extreme(data,w,w0)
        # Retain the two latest intervals exactly. Replace the earlier six
        # using a different training window ending with those same intervals.
        # The reflection is matched throughout. Reject identical donors.
        ok=np.zeros_like(sel)
        controls=np.zeros_like(p['last8'])
        rng=np.random.default_rng(64100)
        pool=[]
        for i,x in enumerate(data.x):
            choices=[j for j in donors[mirror(x[-2:])]if mirror(fit.x[j])!=mirror(x)] if len(x)==8 else []
            ok[i]=len(choices)>0
            if ok[i]:
                weights=fit.freq[choices]
                pool.extend([fit.x[j] for j in rng.choice(choices,size=12,p=weights/weights.sum())])
        arr=train.forward(w,train.encode(pool,8))[0].reshape(-1,12,3)
        # Geometric mean gives the mean of the twelve log losses.
        controls[:]=1
        controls[ok]=np.exp(np.log(arr).mean(1))
        trials[key]=dict(full=quality(data,sel,p),new=quality(data,sel&fresh,p),
            known=quality(data,sel&~fresh,p),matched=quality(data,ok,dict(real=p['last8'],other=controls)))
    return trials
def live(w,w0):
    src=D.parents[1]/'round062/contacts'
    assert sha(src/'collect.py')=='80c10a3e08dc3e7c5135223324f45db1c16d57127857b2a8ea5962316a46482d'
    sys.path.insert(0,str(src))
    import collect
    result={}
    parts=collect.read()
    for width in [12000,24000,36000]:
        rows,stat=collect.collect(parts,width)
        assert sum(v['intervals']for v in stat.values())==16122
        stats=defaultdict(list)
        prev=None
        for z in rows:
            valid=z['valid']and z['size']==1
            if not prev or prev['tag']!=z['tag'] or not valid or not prev['valid'] or prev['size']!=1:
                hist=[]
            else:
                d=int(z['mid']-prev['mid'])
                if z['close'] and not z['multi'] and 0<abs(d)<=9:
                    if len(hist)>=2:
                        target=law.family(hist[-1],d)
                        a,b=law.network(w0,hist[-2:]),law.network(w,hist)
                        stats[z['w']].append((z['tag'][1],len(hist),-math.log(a[target]),-math.log(b[target])))
                    hist=(hist+[d])[-8:]
                else:hist=[]
            prev=z
        def group(values):
            q=list(values)
            out=dict(n=len(q),players=len({x[0]for x in q}))
            if q:
                out.update(short=float(np.mean([r[2]for r in q])),long=float(np.mean([r[3]for r in q])))
            return out
        both={}
        for i in range(1,6):
            both[str(i)]={str(depth):group(x for x in stats[i]if x[1]>=depth)for depth in (2,4,8)}
        total=sum(list(stats.values()),[])
        both['all']={str(depth):group(x for x in total if x[1]>=depth)for depth in (2,4,8)}
        result[str(width)]=both
    return result
if __name__=='__main__':
    _,nets,_=read()
    w=law.law()[1]
    w0=law.dequant(train.pack(nets['short'],2))
    out=dict(written=scores(w,w0),live=live(w,w0))
    write(D/'sensitivity.json',out)
    for key,r in out['written'].items():print(key,r['new'],r['matched'])
    print('live',out['live']['24000']['all'])
