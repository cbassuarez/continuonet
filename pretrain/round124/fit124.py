"""Adapt the same pulse network. All event sequences stay in the approved local folds."""
from pathlib import Path
import sys,json,time
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path[:0]=[str(D.parent/'round108'),str(D)]
from fold108 import (corpus,panels,merge,np,learn,law,load,digest,report,predict,Examples,streams,evidence)
from codec99 import store,unpack
from gradient99 import hidden_backward
from precision108 import choice
import fold108
BASE=D.parent/'round108/pulse108.json'
TASKS=('entry','rhythm','group')
DEV=('work','composer','live')
TAIL=('earlier','test')
def save(f,d):
    f.write_text(json.dumps(d,indent=1,allow_nan=False)+'\n')
def pins():
    return {str(p.relative_to(D.parent)):digest(p) for p in (
        D/'PLAN.md',D/'SUPPORT.md',Path(__file__),BASE,D.parent/'round108/choice.json',Path(fold108.__file__),
        Path(learn.__file__),D.parent/'round099/gradient99.py',D.parent/'round101/windows101.py')}
def select(x):
    steady=x[:,13]==1
    repeat=(x[:,11]==1)&(x[:,19]==1)
    return (x[:,14]==0)&(steady|repeat)
def opportunities(d):
    selected=select(d.x)
    return selected,selected & (d.y[:,2:11].sum(axis=1)>0)
def totals(d):
    def group(mask):
        return [int(mask.sum()),len(set(d.group[mask]))]
    use,active=opportunities(d)
    out={}
    for label,kind in [('all',use),('restated',use&(d.x[:,11]==1)),('continuing',use&(d.x[:,13]==1))]:
        out[label]=dict(eligible=group(kind),active=group(kind&active),
            joined=group(kind&active&(d.y[:,12]==1)))
    return dict(pulses=len(d.x),groups=len(set(d.group)),stream=len(d.lengths),support=out)
def split(p):
    attack=p[...,2:11].sum(axis=-1)
    denom=np.maximum(1.e-7,attack)
    return (attack,p[...,2:11]/denom[...,None],np.minimum(1.,p[...,12]/denom))
def fit_weight(bundle,mass):
    d,w,live=bundle
    use=select(d.x)
    # Each source retains its full-trial weight and a share of the interior trial.
    def normalize(sub):
        return sum(sub*(live==m)*(fraction/sub[live==m].sum())for m,fraction in ((True,.35),(False,.65)))
    both=(1-mass)*normalize(w)+mass*normalize(w*use)
    assert abs(both.sum()-1)<1.e-6 and abs(both[live].sum()-.35)<1.e-6
    return both.astype('f')
def baseline(bundle):
    d,_,_=bundle
    w=fit_weight(bundle,1.)*int(select(d.x).sum())
    y=d.y.T@w
    # Smoothed joint mass. Grouped attacks are a subset of active pulses.
    b=np.r_[(y[:11]+.5)/(w.sum()+.5*11),(y[11:]+.5)/(w.sum()+1.)]
    b[12]=b[2:11].sum()*(y[12]+.5)/(y[2:11].sum()+1.)
    return b

def metric(g,y,p):
    q=np.clip(p.astype(float),1.e-6,1-1.e-6)
    if y.ndim==1:
        q=np.c_[1-q,q];y=np.c_[1-y,y]
    pred=q.argmax(axis=1)
    good=y[np.arange(len(q)),pred]
    best=q.max(axis=1);bins=(10*best).astype(int)
    ce=-(y*np.log(q)).sum(axis=1)
    macro=np.mean([ce[g==k].mean()for k in set(g)])
    return dict(loss=round(float(macro),7),brier=round(float(((q-y)**2).sum(axis=1).mean()),7),
        calibration=round(float(sum(abs((best[bins==k]-good[bins==k]).sum())for k in range(10))/len(y)),7))
def metrics(d,p,detail=False):
    use,active=opportunities(d)
    a=d.y[:,2:11].sum(axis=1)
    y=[a,d.y[:,2:11],d.y[:,12]]
    result={}
    for name,kind in [('all',use),('restated',use&(d.x[:,11]==1)),('continuing',use&(d.x[:,13]==1))]:
        if not detail and name!='all':continue
        data={}
        for task,obs,prob in zip(TASKS,y,split(p),strict=True):
            m=kind if task=='entry'else kind&active
            if m.any():data[task]=metric(d.group[m],obs[m],prob[m])
        result[name]=data
    result['ordinary']=report(d,p)['macro']
    return result
def assess(sets,model,detail=False,reset=None):
    return {name:metrics(d,np.broadcast_to(model,d.y.shape) if isinstance(model,np.ndarray)
                         else predict(model,d,reset),detail)for name,d in sets.items()}
def score(stats,heads=TASKS):
    cells={k:np.mean([r['all'][h]['loss']for h in heads])for k,r in stats.items()if all(h in r['all']for h in heads)}
    if 'held2'in cells and 'held3'in cells:
        cells['transfer']=.5*(cells.pop('held2')+cells.pop('held3'))
    return np.asarray(list(cells.values()))
def original(stats):
    return np.asarray([r['ordinary']['loss']for r in stats.values()])
def train(bundle,base,kind,mass):
    d=bundle[0]
    keys={'bias':['c'],'read':['D','c','V']}.get(kind,list(base))
    p={k:x.copy()for k,x in base.items()}
    w=fit_weight(bundle,mass)
    m={k:np.zeros_like(p[k])for k in keys}
    v={k:x.copy()for k,x in m.items()}
    for step in range(1,25):
        z,tape=learn.forward(p,d)
        loss,delta=learn.objective(d.y,z,w)
        if kind in ('bias','read'):
            g={'D':tape[0].T@delta,'V':tape[1].T@delta,'c':delta.sum(axis=0)}
        elif kind=='grad8':
            g=hidden_backward(p,d,tape,delta,bits=8)
        else:g=learn.backward(p,d,tape,delta,truncate=24)
        g={k:g[k]+.0004*(p[k]-base[k])for k in keys}
        rate={'bias':.014,'read':.002}.get(kind,.001)
        norm=learn.adam(p,g,m,v,step,rate)
        assert np.isfinite(norm+loss)
        if step in (4,12,24):yield step,p

def omit(raw,excluded):
    from itertools import zip_longest
    from collections import Counter
    a=fold108.observe98.read('fit')
    b=[(str(i),'live/'+str(g),s)for i,g,s in streams(raw,[k for k in (1,2,3)if k!=excluded])]
    data=Examples([s for pair in zip_longest(a,b)for s in pair if s is not None])
    live=np.char.startswith(data.group,'live/')
    counts=Counter(data.group)
    w=np.array([1/counts[k]if perf else min(1,256/counts[k])for k,perf in zip(data.group,live)])
    w[live]/=w[live].sum();w[~live]/=w[~live].sum()
    assert not any(k.startswith('live/'+str(excluded))for k in data.group)
    return data,w,live
def folds(raw):
    for i in (2,3):
        bundle=omit(raw,i)
        target=Examples(streams(raw,[i]))
        cache=L/f'scratch-{i}.npz'
        stamp=digest(Path(__file__))
        if cache.exists() and cache.with_suffix('.txt').read_text()==stamp+' '+digest(cache):
            with np.load(cache,allow_pickle=False)as f:base=dict(f)
        else:
            (_,base,_),=fold108.steps(bundle,epochs=(56,))
            np.savez(cache,**base)
            cache.with_suffix('.txt').write_text(stamp+' '+digest(cache))
        yield 'held'+str(i),bundle,base,target
def reduced(raw):
    out={}
    for label,bundle,base,target in folds(raw):
        def record(tag,p):
            out.setdefault(tag,{})[label]=assess({label:target},p)[label]
        record('float',base)
        record('original',unpack(store(base,8)))
        record('marginal',baseline(bundle))
        for kind in ('bias','read','state','grad8'):
            for mass in (.25,.55):
                for t,p in train(bundle,base,kind,mass):
                    tag=f'{kind}-{round(mass*100)}-{t}'
                    record(tag,unpack(store(p,8)))
        print(label,totals(target),flush=True)
    return out
def select_run():
    L.mkdir(exist_ok=True)
    raw,_=corpus();evidence(raw)
    bundle=merge(raw);d=bundle[0]
    models=panels(raw)
    original32=choice()[1]
    old=unpack(load(BASE))
    cross=reduced(raw)
    results={}
    def record(tag,p):
        r=dict(assess(models,p),**cross[tag]);results[tag]=r
        return r
    base=record('original',old)
    record('float',original32)
    record('marginal',baseline(bundle))
    rows={}
    for name in ('bias','read','state','grad8'):
        for mass in (.25,.55):
            for t,p in train(bundle,original32,name,mass):
                tag=f'{name}-{round(100*mass)}-{t}'
                raw8=store(p,8);dec=unpack(raw8)
                path=L/(tag+'.json')
                path.write_text(json.dumps(raw8,separators=(',',':'),allow_nan=False)+'\n')
                q=record(tag,dec)
                loss=score(q)
                rows[tag]=dict(pin=digest(path),mean=round(float(loss.mean()),7),
                    eligible=bool(max(loss-score(base))<=.03 and max(original(q)-original(base))<=.008),
                    floatScores=score(assess(models,p)).round(7).tolist())
                print(tag,loss.round(4),rows[tag]['eligible'],flush=True)
    pool=[k for k,v in rows.items()if v['eligible']]
    best=min([np.mean(score(base))]+[rows[k]['mean']for k in pool])
    qualify=[k for k in pool if rows[k]['mean']<=min(best+.003,np.mean(score(base))-.008)]
    name=min(qualify,key=lambda k:(['bias','read','state','grad8'].index(k.split('-')[0]),rows[k]['mean']))if qualify else 'original'
    packet=dict(pins=pins(),sizes={k:totals(v)for k,v in dict(train=d,**models).items()},scores=results,
       candidates=rows,base=score(base).round(7).tolist(),marginal=score(results['marginal']).round(7).tolist(),choice=name)
    save(D/'choice.json',packet)
    print(packet['base'],packet['marginal'],name)
if __name__=='__main__':select_run()
