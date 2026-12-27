"""Predict a lower sign before observing it. No performance data or unlabelled pseudo-examples."""
from collections import Counter,defaultdict
from pathlib import Path
from hashlib import sha256
import gzip,json,math,sys
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path[:0]=[str(HERE),str(ROOT/'pretrain/specials/left'),str(ROOT/'pretrain/round027/bass')]
import policy, fit, history31, space27
PIN='99ee94fd9dbd57e4b6f8fd33f4c880e3e155063eb25640ecdf0919bb46b7d4c7'
digest=lambda p:sha256(p.read_bytes()).hexdigest()
def save(name,data):
    (HERE/(name+'.json')).write_text(json.dumps(data,indent=1,allow_nan=False)+'\n')

def partition(rows,key):
    return {k:np.array(v) for k,v in fit.index(rows,lambda r:r[key]).items()}

def dataset():
    buf=gzip.decompress((ROOT/'local/round027/bass/events.jsonl.gz').read_bytes())
    assert sha256(buf).hexdigest()==PIN
    rows=list(map(json.loads,buf.splitlines()))
    grouped=defaultdict(set)
    for r in rows: grouped[r['group']].add(r['fold'])
    assert all(len(f)==1 for f in grouped.values())
    x=fit.vector(rows)
    y=np.array([int(r['label']!='plain') for r in rows])
    tr=np.array([r['fold']=='train' for r in rows])
    files=partition(rows,'file')
    for ids in files.values():
        assert all(np.diff(ids)==1) and len(set(tr[ids]))==1
    return rows,x,y,tr,files

def train(rows,x,y,tr,files):
    trainfiles=[ids for ids in files.values() if tr[ids[0]]]
    groups=Counter(r['group'] for r,t in zip(rows,tr) if t)
    mass=np.array([min(1.,600/groups[r['group']]) for r,t in zip(rows,tr) if t])
    out={}
    rng=np.random.default_rng(310512)
    for name in ('constant','clock','bass','shuffle'):
        yi=y.copy()
        if name=='shuffle':
            for ids in trainfiles:yi[ids]=rng.permutation(y[ids])
        width=fit.WIDTH.get(name,len(fit.NAMES))
        params,=fit.regression(x[tr,:width],yi[tr],mass,2,4.)
        slope=np.array([params.get(k,0.) for k in fit.NAMES])
        hazard=np.logaddexp(0,x@slope)
        counts=[(int(yi[i].sum()),float(hazard[i].sum())) for i in trainfiles]
        def loss(a):
            return math.fsum(math.lgamma(a)-math.lgamma(a+k)+k*math.log(a)+(a+k)*math.log1p(e/a)
                             for k,e in counts)
        alpha=float(min(np.logspace(-2,3,201),key=loss))
        out[name]=dict(alpha=alpha,bias=params.pop('bias'),slopes=params)
    bass=out['bass']
    scale=max(abs(v) for v in bass['slopes'].values())/127
    out['int8']=dict(bass,scale=scale,slopes={k:round(v/scale) for k,v in bass['slopes'].items()})
    assert max(map(abs,out['int8']['slopes'].values()))==127
    return out

def predict(x,y,files,m,permuted=False):
    slopes=np.array([m['slopes'].get(k,0.) for k in fit.NAMES])*m.get('scale',1.)
    hazard=np.logaddexp(0,m['bias']+x@slopes)
    alpha=m['alpha']
    p=np.zeros(len(y))
    rng=np.random.default_rng(310513)
    for ids in files.values():
        n=y[ids]
        if permuted:n=rng.permutation(n)
        a=alpha+np.r_[0,n.cumsum()[:-1]]
        b=alpha+np.r_[0,hazard[ids].cumsum()[:-1]]
        p[ids]=-np.expm1(-a*np.log1p(hazard[ids]/b))
    return p,-np.expm1(-hazard)

def verify(rows,x,y,files,m,p):
    worst=0.
    changed=y.copy()
    prefix=[]
    for ids in files.values():
        count=0
        exposure=0.
        for i in ids:
            u,h=history31.forecast(m,policy.features(**rows[i]['x']),count,exposure)
            worst=max(worst,abs(p[i]-u))
            count+=int(y[i])
            exposure+=h
        k=len(ids)//2
        changed[ids[k:]]=1-y[ids[k:]]
        prefix.extend(ids[:k+1])
    altered=predict(x,changed,files,m)[0]
    assert np.array_equal(altered[prefix],p[prefix]) and worst<1e-11
    return dict(max_error=worst,unchanged=len(prefix),suffix_effect=int(np.sum(abs(p-altered)>1e-12)))

def evaluate(rows,y,tr,scores):
    names=list(scores)
    p=np.stack(list(scores.values()),axis=1)
    assert np.isfinite(p).all() and p.min()>0 and p.max()<1
    loss=np.where(y[:,None]>0,-np.log(p),-np.log1p(-p))
    brier=(y[:,None]-p)**2
    label=np.array([r['label']=='mordent' for r in rows])
    subset=np.array([space27.support(r['x']) and all(r['x'][k]!=None for k in ('prev','nxt')) for r in rows])
    report={}
    details={}
    for mode,mask in [('all',~tr),('neighbors',~tr&subset)]:
        by=defaultdict(list)
        groups=partition(rows,'group')
        details[mode]={}
        for group,ix in groups.items():
            ids=ix[mask[ix]]
            if not len(ids):continue
            src,fold=rows[ids[0]]['source'],rows[ids[0]]['fold']
            assert all(rows[i]['source']==src for i in ids)
            stats=np.stack([loss[ids].mean(0),brier[ids].mean(0),p[ids].mean(0)],axis=1)
            by[src].append((group,fold,stats,ids))
            details[mode][group]=dict(source=src,n=len(ids),marks=int(y[ids].sum()),mordents=int(label[ids].sum()),
                                       scores=stats.round(10).tolist())
        def fmt(arr):
            return {k:dict(zip(('loss','brier','prediction'),v)) for k,v in zip(names,arr.tolist())}
        sources={}
        held={}
        for src,parts in sorted(by.items()):
            ids=np.concatenate([v[3] for v in parts])
            work=np.array([v[2] for v in parts])
            assert len({v[1] for v in parts})==1
            fold=parts[0][1]
            means=work.mean(0)
            if fold=='test':held[src]=means
            sources[src]=dict(fold=fold,groups=len(parts),hosts=len(ids),marks=int(y[ids].sum()),
                mordents=int(label[ids].sum()),actual=float(np.mean([y[v[3]].mean() for v in parts])),
                scores=fmt(means),wins={k:int((work[:,names.index('adaptive_bass'),0]<work[:,j,0]).sum())
                                      for j,k in enumerate(names)})
        matrix=np.stack(list(held.values()))
        overall=matrix.mean(0)
        omitted={k:fmt(np.delete(matrix,i,0).mean(0)) for i,k in enumerate(held)}
        beats={}
        for rival in ('fixed_bass','adaptive_constant','adaptive_clock','old_lower','old_clock','shuffle','permuted'):
            diff=matrix[:,names.index(rival),0]-matrix[:,names.index('adaptive_bass'),0]
            beats[rival]=dict(sources=int((diff>0).sum()),avg=float(diff.mean()),
                              worst_omission=float((diff.sum()-diff.max())/(len(diff)-1)))
        gate=all(beats[k]['avg']>0 and 2*beats[k]['sources']>len(held)
                 for k in ('fixed_bass','adaptive_constant','adaptive_clock','old_lower'))
        gate=gate and all(beats[k]['worst_omission']>0 for k in ('fixed_bass','adaptive_clock'))
        report[mode]=dict(sources=sources,test_count=len(held),mean=fmt(overall),
                          omit=omitted,vs=beats,passed=gate)
    save('works',dict(models=names,columns=['loss','brier','prediction'],works=details))
    return report

def main():
    rows,x,y,tr,files=dataset()
    models=train(rows,x,y,tr,files)
    save('weights',models)
    models=json.loads((HERE/'weights.json').read_bytes())
    scores={}
    prior=ROOT/'pretrain/round024/bank/weights.json'
    assert digest(prior)=='eefdbd95c4295ba3051f46fe4bfc1e8a414306b10dea17f25adb3e30b3c11e9e'
    old=json.loads(prior.read_bytes())
    for label,k in [('old_lower','lower'),('old_clock','lower_clock')]:
        scores[label]=1-fit.predict(x,old[k])[:,0]
    for name,m in models.items():
        a,b=predict(x,y,files,m)
        if name in ('shuffle','int8'): scores[name]=a
        else:
            scores['adaptive_'+name]=a
            scores['fixed_'+name]=b
    scores['permuted']=predict(x,y,files,models['bass'],True)[0]
    audit={k:verify(rows,x,y,files,models[k],scores[n]) for k,n in [('bass','adaptive_bass'),('int8','int8')]}
    report=evaluate(rows,y,tr,scores)
    test=np.array([r['fold']=='test' for r in rows])
    a,b=scores['adaptive_bass'][test],scores['int8'][test]
    metrics=dict(rows=len(y),training=int(tr.sum()),training_marks=int(y[tr].sum()),test=int(test.sum()),
        training_groups=len({r['group'] for r,t in zip(rows,tr) if t}),inference=audit,
        alpha={k:v['alpha'] for k,v in models.items()},int8=dict(max_abs=float(abs(a-b).max()),
        changed=int(((a>=.01)!=(b>=.01)).sum()),over=int((a>=.01).sum()),threshold=.01))
    sources={str(path.relative_to(ROOT)):digest(path) for path in
             [HERE/'learn.py',HERE/'history31.py',HERE/'weights.json',HERE/'works.json',HERE.parent/'PLAN.md',
              Path(fit.__file__),Path(policy.__file__),Path(space27.__file__),prior]}
    save('results',dict(source=PIN,pins=sources,counts=metrics,**report))
    print(metrics)
    for name,v in report.items():print(name,v['test_count'],v['passed'],v['vs'])

if __name__=='__main__':main()
