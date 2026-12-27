"""Work-balanced comparisons for sign placement on an exposed keyboard bass."""
from collections import Counter
import gzip
import json
from hashlib import sha256
import math
import os
for key in ('VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS','OPENBLAS_NUM_THREADS'):
    os.environ[key]='1'
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from collect import HERE,DATA,old
import fit
import numpy as np
import policy


def cap(rows):
    n=Counter(r['group'] for r in rows)
    return np.array([min(1.,600/n[r['group']]) for r in rows])


def adapt(rows,center):
    # Prior for the rhythmic and interval slopes. The range of the staff and
    # the frequency of marks in an edition are not transferable observations.
    x=fit.vector(rows)
    mass=cap(rows)
    y=np.array([r['label']!='plain' for r in rows])
    w=np.zeros(x.shape[1])
    mu=np.array([0 if i<4 else center[k] for i,k in enumerate(fit.NAMES)])
    ridge=np.full(len(w),4.)
    ridge[0]=.25
    for _ in range(30):
        p=fit.softmax(x,w[None,:])[:,1]
        grad=x.T@(mass*(p-y))+ridge*(w-mu)
        h=(x.T*(mass*p*(1-p)))@x+np.diag(ridge)
        step=np.linalg.solve(h,grad)
        w-=step
        if abs(step).max()<1.e-8:
            break
    assert np.max(abs(step))<1.e-6
    return dict(zip(fit.NAMES,w.tolist()))


def adjust(rows,model):
    # A calibration counterfactual on the older training rows only.
    q=fit.predict(fit.vector(rows),model)[:,0]
    observed=np.array([r['label']!='plain' for r in rows])
    mass=cap(rows)
    a,b=-20.,20.
    for _ in range(60):
        c=(a+b)/2
        m=(1-q)/(1-q+np.exp(-c)*q)
        if (mass*(m-observed)).sum()>0:
            b=c
        else:
            a=c
    return dict(model,mark=[dict(model['mark'][0],bias=model['mark'][0]['bias']+c)])


def summarize(rows,models):
    groups=Counter(r['group'] for r in rows)
    w=np.array([1/groups[r['group']]/len(groups) for r in rows])
    x=fit.vector(rows)
    label=np.array([policy.CLASSES.index(r['label']) for r in rows])
    marked=label>0
    low=x[:,1]<0
    out=dict(groups=len(groups),count=len(rows),marks=int(marked.sum()),low=int(low.sum()),
             low_marks=int(marked[low].sum()),rate=float(w@marked),scores={})
    def conditional(loss,ix):
        return float(w[ix]@loss[ix]/w[ix].sum()) if ix.any() else None
    for name,m in models.items():
        p=fit.predict(x,m)
        q=1.-p[:,0]
        c=-np.log(np.where(marked,q,1-q))
        family=-np.log(p[np.arange(len(x)),label]/q)
        n=sum((w[group]@c[group])<(w[group]@reference[group])
              for group in fit.index(rows,lambda r:r['group']).values()) if name!='old' else 0
        if name=='old':
            reference=c
        # A fixed 10% per work budget compares within-work ranking.
        top=np.zeros(len(x),bool)
        for ids in fit.index(rows,lambda r:r['group']).values():
            k=math.ceil(len(ids)/10)
            top[np.array(ids)[np.argsort(-q[ids],kind='stable')[:k]]]=True
        out['scores'][name]=dict(loss=float(w@c),brier=float(w@((marked-q)**2)),estimate=float(w@q),
                         low=conditional(c,low),positive=conditional(c,marked),
                         recall_at_tenth=conditional(top,marked),family=conditional(family,marked),
                         better_groups=int(n))
    return out


def main():
    raw=gzip.decompress((DATA/'events.jsonl.gz').read_bytes())
    inv=json.loads((HERE/'inventory.json').read_bytes())
    assert sha256(raw).hexdigest()==inv['sha256']
    bank=list(map(json.loads,raw.splitlines()))
    initial=old()
    train=[r for r in initial if r['split']=='train']
    lower=[r for r in bank if r['side']=='lower']
    upper=[r for r in bank if r['side']=='upper' and r['split']=='train']
    combined=train+[r for r in lower if r['split']=='train']
    assert len(train)==19595
    tests={src:[r for r in initial if r['split']!='train' and r['source']==src]
           for src in sorted({r['source'] for r in initial if r['split']!='train'})}
    tests.update(fresh=[r for r in lower if r['split']=='fresh'])
    for author in ('Rameau','BuxWV'):
        selection=[r for r in lower if r['split']=='external' and r['group'].startswith(author)]
        if selection:
            tests[author]=selection
    assert not {r['group'] for r in combined+upper}&{r['group'] for s in tests.values() for r in s}
    models={'old':policy.load(),'clock':policy.load(policy.WEIGHTS.with_name('clock.json'))}
    for name in ('lower','lower_clock','shuffle','upper'):
        print('fitting',name,flush=True)
        models[name]=fit.fit(upper if name=='upper' else combined,
                      'clock' if name=='lower_clock' else 'full',shuffle=name=='shuffle')
    models['transfer']=dict(models['lower'],mark=[adapt(combined,models.pop('upper')['mark'][0])])
    for name in ('lower','transfer'):
        models[name+'_cal']=adjust(train,models[name])
    for name,m in models.items():
        for r in tests['fresh'][::151]:
            actual=policy.predict(m,policy.features(**r['x']))
            assert np.allclose(list(actual.values()),fit.predict(fit.vector([r]),m)[0],rtol=1.e-11)
    report={k:summarize(s,models) for k,s in tests.items()}
    for k,r in report.items():
        print(k,r['groups'],r['marks'],{a:round(1000*t['loss'],3) for a,t in r['scores'].items()})
    for filename,content in (('metrics',report),('weights',{k:m for k,m in models.items() if k not in ('old','clock')})):
        (HERE/(filename+'.json')).write_text(json.dumps(content,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    main()
