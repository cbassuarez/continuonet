"""One fit, separate calibration shapes, then one internal holdout and deployment checks."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import mean
import json,math,os,sys
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[key]='1'
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import collect as source
import rank38 as rank

def label_rows(batch,split):
    result=[]
    for i,r in enumerate(batch):
        if r['split']!=split:continue
        for slot in r['slots']:
            for j,v in enumerate(slot['routes']):
                g=slot['grip']
                x=rank.features(r['assignments'],g['t'],g['z'],v['role'],v['sign'],v['proposal'])
                result.append(dict(shape=r['shape'],order=j,site=(i,slot['i']),x=x,y=v['y'],
                    route=(v['role'],v['sign']),degree=r['degree'],instrument=r['cfg']['instrument'],
                    school=r['cfg']['school'],reserved=slot['reserved'],earlier=r['earlier'],request=i,
                    seed='new' if r['cfg']['seed'] in source.NEW else 'previous'))
    return result

def wts(rows):
    c=Counter(r['shape'] for r in rows)
    return np.array([len(rows)/(len(c)*c[r['shape']]) for r in rows])

def logistic(matrix,y,w,center,penalty):
    b=center.copy()
    for _ in range(35):
        p=1/(1+np.exp(-np.clip(matrix@b,-35,35)))
        g=matrix.T@(w*(p-y))+penalty*(b-center)
        h=matrix.T@((w*p*(1-p))[:,None]*matrix)+np.diag(penalty)
        delta=np.linalg.solve(h,g)
        b-=delta
        if max(abs(delta))<1e-9:break
    return b

def data(rows,keys):
    return np.array([[1.]+[r['x'][k] for k in keys] for r in rows])

def fit(train,cal,keys,shuffle=False):
    rng=np.random.default_rng(38027)
    def labels(rows):
        y=np.array([r['y'] for r in rows],dtype=float)
        if shuffle:
            for shape in sorted({r['shape'] for r in rows}):
                indices=[i for i,r in enumerate(rows) if r['shape']==shape]
                y[indices]=rng.permutation(y[indices])
        return y
    b=logistic(data(train,keys),labels(train),wts(train),np.zeros(len(keys)+1),np.array([.25]+[1.]*len(keys)))
    z=data(cal,keys)@b
    alpha,beta=logistic(np.column_stack((np.ones(len(z)),z)),labels(cal),wts(cal),np.array([0.,1.]),np.array([2.,2.]))
    w=b*beta
    w[0]+=alpha
    return w,dict(raw=b.tolist(),intercept=alpha,slope=beta)

def baseline(train,key):
    sums=Counter()
    totals=Counter()
    for r,w in zip(train,wts(train),strict=True):
        sums[key(r)]+=r['y']*w
        totals[key(r)]+=w
    return lambda r:float((sums[key(r)]+1)/(totals[key(r)]+2))

def metrics(rows,name):
    y=np.array([v['y'] for v in rows])
    p=np.clip([v['pred'][name] for v in rows],1e-10,1-1e-10)
    w=wts(rows)/len(rows)
    ll=-y*np.log(p)-(1-y)*np.log1p(-p)
    bins=[]
    for i in range(5):
        mask=(5*p).astype(int)==i
        if mask.any():
            bins.append(dict(bin=i,n=int(mask.sum()),pred=float((p[mask]*w[mask]).sum()/w[mask].sum()),
                observed=float((y[mask]*w[mask]).sum()/w[mask].sum())))
    return dict(logloss=float(ll@w),brier=float(((p-y)**2)@w),
        predicted=float(p@w),observed=float(y@w),bins=bins)

def grouped(rows,key):
    items={}
    for r in rows:items.setdefault(r[key],[]).append(r)
    return items

def choices(rows,name):
    c=Counter()
    byshape={}
    first=[]
    for v in grouped(rows,'site').values():
        if name=='original':score=lambda r:0
        elif name=='free':score=lambda r:r['x']['available']
        else:score=lambda r:r['pred'][name]
        opts=sorted(v,key=lambda r:-score(r))
        success=next((i for i,r in enumerate(opts) if r['y']),None)
        c['first']+=opts[0]['y']
        c['calls']+=len(v) if success is None else 1+success
        c['hits']+=success is not None
        c['sites']+=1
        first.append(opts[0]['route'])
        byshape.setdefault(opts[0]['shape'],[]).append(opts[0]['y'])
    c['shape_accuracy']=mean(mean(values) for values in byshape.values())
    return dict(c),first

def coverage(batch):
    slots=[s for r in batch for s in r['slots']]
    sites=[s for s in slots if s['routes']]
    routes=[v for s in slots for v in s['routes']]
    return dict(requests=len(batch),declines=sum('decline' in r for r in batch),
       incomplete=sum('incomplete' in r for r in batch),written=sum(r['cfg']['passes'] for r in batch),
       inspected=len(slots),natural_inspected=sum(not s['reserved'] for s in slots),
       eligible=sum('decline' not in s for s in slots),sites=len(sites),
       eligible_without_route=sum('decline' not in s and not s['routes'] for s in slots),
       proposals=len(routes),positive=sum(v['y'] for v in routes),with_success=sum(any(v['y'] for v in s['routes']) for s in slots),
       refusals=Counter(s['decline'] for s in slots if 'decline' in s),
       filters=Counter(e for s in slots for e in s['excluded']),
       failures=Counter(v['reason'] for v in routes if not v['y']))

def evaluate(rows,predictors,detail=False):
    for r in rows:r['pred']={k:f(r) for k,f in predictors.items()}
    classification={k:metrics(rows,k) for k in predictors}
    order={k:choices(rows,k) for k in ['original','free',*predictors]}
    ranking={k:v[0] for k,v in order.items()}
    summary=dict(routes=len(rows),requests=len({r['request'] for r in rows}),positive=sum(r['y'] for r in rows),
          classification=classification,ranking=ranking,
          quantized_first_changes=sum(a!=b for a,b in zip(order['float'][1],order['byte'][1])),
          largest_probability_shift=max(abs(r['pred']['byte']-r['pred']['float']) for r in rows))
    if not detail:
        for m in classification.values():m.pop('bins')
    return summary

def main():
    assert __debug__
    pins=json.loads((HERE/'split.json').read_bytes())
    assert pins['script']==source.sha(HERE/'collect.py') and pins['plan']==source.sha(HERE/'PLAN.md')
    path=source.LOCAL/'labels.jsonl'
    batch=list(map(json.loads,path.read_bytes().splitlines()))
    items=source.tasks()
    assert all(all(r[k]==v for k,v in t.items()) for r,t in zip(batch,items,strict=True))
    train=label_rows(batch,'train')
    cal=label_rows(batch,'calibration')
    full,coef=fit(train,cal,rank.FEATURES)
    reduced,_=fit(train,cal,rank.PLAIN)
    shuffled,_=fit(train,cal,rank.FEATURES,True)
    scale=float(max(abs(full[1:]))/127 or 1.)
    payload=dict(features=list(rank.FEATURES),bias=float(full[0]),float=full[1:].tolist(),scale=scale,
        signed=np.rint(full[1:]/scale).astype(int).tolist())
    weights=HERE/'rank38.json'
    weights.write_text(json.dumps(payload,sort_keys=True,indent=1)+'\n')
    rank.load.cache_clear()
    assert rank.load()==payload and max(map(abs,payload['signed']))==127
    def logistic_predict(b,keys):
        return lambda r:float(1/(1+np.exp(-float(b@data([r],keys)[0]))))
    predictors=dict(pooled=baseline(train,lambda r:0),route=baseline(train,lambda r:r['route']),
       hand_rule=baseline(train,lambda r:r['x']['available']),no_fingers=logistic_predict(reduced,rank.PLAIN),
       shuffled=logistic_predict(shuffled,rank.FEATURES),float=lambda r:rank.score(r['x'],False),
       byte=lambda r:rank.score(r['x'],True))
    rivals=dict(pooled=predictors['pooled'](None),
                route={str((k,d)):predictors['route'](dict(route=(k,d))) for k in (5,3) for d in (-1,1)},
                hand_rule=[predictors['hand_rule'](dict(x=dict(available=i))) for i in (0,1)],
                no_fingers=reduced.tolist(),shuffled=shuffled.tolist())
    (HERE/'controls38.json').write_text(json.dumps(rivals,sort_keys=True,indent=1)+'\n')
    import controls38
    controls38.load.cache_clear()
    for r in train+cal:
        assert abs(logistic_predict(full,rank.FEATURES)(r)-predictors['float'](r))<1e-10
        parity=controls38.scores(r['x'],*r['route'])
        assert all(abs(f(r)-parity[k])<1e-10 for k,f in predictors.items())
    test=label_rows(batch,'test')
    groups=dict(train=train,calibration=cal,test=test)
    report=dict(pins={k:source.sha(HERE/k) for k in ('split.json','collect.py','fit.py','rank38.py','rank38.json','controls38.py','controls38.json')},
                labels=source.sha(path),coef=coef,cohort=coverage(batch),
                coverage={k:coverage([r for r in batch if r['split']==k]) for k in groups},
                folds={k:evaluate(v,predictors,True) for k,v in groups.items()})
    report['by']={key:{str(k):evaluate(v,predictors) for k,v in grouped(test,key).items()}
        for key in ('shape','instrument','degree','school','reserved','earlier','seed')}
    loc=report['folds']['test']
    loss=loc['classification']
    rankers=loc['ranking']
    gates=dict(lower_loss=all(loss['byte'][metric]<loss[k][metric]
                   for metric in ('logloss','brier') for k in ('pooled','route','hand_rule','no_fingers','shuffled')),
               first=rankers['byte']['first']>rankers['original']['first'] and
                     rankers['byte']['first']>=rankers['free']['first'],
               calls=rankers['byte']['calls']<=min(rankers[k]['calls'] for k in ('original','free')))
    report['gates']=gates
    report['passed']=all(gates.values())
    (HERE/'results.json').write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
    print(report['cohort'])
    print({k:(v['logloss'],v['brier']) for k,v in loss.items()})
    print(rankers,gates)

if __name__=='__main__':main()
