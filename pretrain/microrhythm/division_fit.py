"""Fit relative time on field recordings. Freeze weights before separate validation."""
import json,sys,hashlib
from pathlib import Path
from collections import Counter
import math
import numpy as np
from division_clock import basis,cell,design,predict,shape

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'local/rhythm/micro-10'
SRC=OUT/'runs/rows.jsonl'
OLD=OUT.parent/'micro-05/player'
sys.path.insert(0,str(OLD))
import feather13
PROFILE=json.loads((OLD/'models/feather13.json').read_text())['profile']


def save(path,obj):
    path.write_text(json.dumps(obj,allow_nan=False,indent=1,ensure_ascii=False,default=lambda a:a.tolist())+'\n')


def weights(rows):
    count=Counter(r['player'] for r in rows)
    return np.array([1./(len(count)*count[r['player']]) for r in rows])


def target(r):
    g=np.log(r['gaps'])
    return g-g.mean()


def fit_mean(rows,mode,shuffle=False):
    XX=XY=0.
    rng=np.random.default_rng(122210)
    for r,w in zip(rows,weights(rows)):
        X=design(r['pitches'],sum(r['gaps']),mode)
        Y=target(r)
        if shuffle:Y=rng.permutation(Y)
        XX+=w/len(Y)*X.T@X
        XY+=w/len(Y)*X.T@Y
    return np.linalg.solve(XX+.014*np.eye(len(XY)),XY).tolist()


def old_shape(r):
    # V13's mean profile before its historical pace and residual sampler.
    d=np.diff(r['pitches'])
    steps=np.r_[0,np.cumsum(np.sign(d)*np.ceil(abs(d)/2))].tolist()
    return feather13.shape_x(steps)@PROFILE


def compare(model,rows):
    sums=Counter()
    for r,w in zip(rows,weights(rows)):
        ps=r['pitches'];t=sum(r['gaps']);y=target(r)
        fits={m:predict(model,ps,t,m) for m in ['even','position','path']}
        fits.update(old=old_shape(r),shuffled=design(ps,t,'path')@model['shuffled'])
        for k,v in fits.items():sums[k]+=w*np.mean((y-v)**2)
    return {k:math.sqrt(x) for k,x in sums.items()}


def residual(model,r):
    span=sum(r['gaps']);n=len(r['gaps'])
    err=target(r)-predict(model,r['pitches'],span)
    return n,cell(n,span/n),basis(n).T@err


def fit_cov(model,rows):
    # Smooth length-specific scatter toward a speed-specific spherical fit.
    # Shuffling residuals uniformly leaves only trace/(n-1) in the contrast space.
    count=Counter();sums=Counter();cov={};var=0.
    for r,w in zip(rows,weights(rows)*len(rows)):
        n,k,u=residual(model,r);bucket=k.split('/')[1]
        count[bucket]+=w;sums[bucket]+=w*(u@u)/(n-1)
        var+=w*(u@u)/(n-1)/len(rows)
        count[k]+=w;cov[k]=cov.get(k,0.)+w*np.outer(u,u)
    model['var']=var
    cells=model['cells']={}
    for n in range(4,11):
        for b in ['quick','broad']:
            k=f'{n}/{b}';eye=np.eye(n-1)
            prior=(sums[b]+10*var)/(count[b]+10)
            C=(cov.get(k,0.)+32*prior*eye)/(count[k]+32)
            cells[k]=dict(joint=C.tolist(),scrambled=np.trace(C)/(n-1),effective_weight=count[k])


def loss(model,rows):
    acc=Counter()
    for w,r in zip(weights(rows),rows):
        n,k,u=residual(model,r);d=n-1
        for m in ('constant','scrambled','joint'):
            c=model['cells'][k]
            V=np.asarray(c['joint']) if m=='joint' else np.eye(d)*(model['var'] if m=='constant' else c[m])
            acc[m]+=w*.5*(np.linalg.slogdet(V)[1]+u@np.linalg.solve(V,u)+d*math.log(2*math.pi))/d
    return dict(acc)


def evaluate(model,rows,details=True):
    performers=sorted(set(r['player'] for r in rows))
    out=dict(n=len(rows),people=len(performers),gaps=sum(len(r['gaps']) for r in rows),
             rmse=compare(model,rows),nll=loss(model,rows))
    if details:out['players']={p:evaluate(model,[r for r in rows if r['player']==p],False) for p in performers}
    return out


def main():
    rows=[json.loads(s) for s in SRC.read_text().splitlines()]
    samples={k:[r for r in rows if r['split']==k] for k in ('train','dev','test','external')}
    assert sum(len(set(x['player'] for x in v))for v in samples.values())==len(set(r['player'] for r in rows))
    train=samples['train']
    dev=samples['dev']
    counts=Counter(r['player']for r in dev)
    select=[r for r in dev if counts[r['player']]>=10]
    model=dict(version='MR10',coeff={m:fit_mean(train,m) for m in ('position','path')},
               shuffled=fit_mean(train,'path',True),input_sha256=hashlib.sha256(SRC.read_bytes()).hexdigest())
    comparison=compare(model,select)
    model['mean']=min(['even','position','path'],key=comparison.get)
    fit_cov(model,train)
    cv=loss(model,select)
    model['variation']='joint' if cv['joint']<min(cv['constant'],cv['scrambled']) else 'off'
    dest=OUT/'clock.json'
    save(dest,model)
    frozen=json.loads(dest.read_text())
    for row in train[::19]:
        x=(row['pitches'],sum(row['gaps']),[1010,3])
        assert shape(model,*x)==shape(frozen,*x)
    report={k:evaluate(frozen,g) for k,g in [('selection',select),*samples.items()]}
    report['model_sha256']=hashlib.sha256(dest.read_bytes()).hexdigest()
    report['chosen']=[model['mean'],model['variation']]
    for k,g in report.items():
        if isinstance(g,dict):print(k,g['n'],*[{m:round(v,5) for m,v in g[t].items()} for t in ('rmse','nll')])
    for k in ('test','external'):
        for r in samples[k]:
            assert all(np.isfinite(shape(frozen,r['pitches'],sum(r['gaps']),[10,1])))
    print(report['chosen'])
    save(OUT/'fit.json',report)


if __name__=='__main__':main()
