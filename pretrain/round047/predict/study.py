"""Fixed direct fits, with no access to any records outside acoustic/signals.json."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,sys
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import residual47 as api

def sha(path):return sha256(path.read_bytes()).hexdigest()
def save(name,x):(D/name).write_text(json.dumps(x,indent=1,allow_nan=False)+'\n')
source=D.parent/'acoustic/signals.json'
digest=sha(source)
assert digest=='b5294dbd914f461511fb3410f7b5807ad7ec98d254cb2ae4e7e766eaa253a6fd'
rows=json.loads(source.read_bytes())['rows']
shapes=sorted(set(tuple(r['shape']) for r in rows))
G=np.array([shapes.index(tuple(r['shape'])) for r in rows])
jobs=[(r['panel'],r['index']) for r in rows]
args=[tuple(r[k] for k in api.INPUTS) for r in rows]
X=np.array([api.features(*v) for v in args],float)
Y=np.array([r['attack']['vsNext'] for r in rows],float)
assert len(G)==len(set(r['id'] for r in rows))==66 and len(shapes)==10
assert np.isfinite(X).all() and np.isfinite(Y).all()
arms=dict(mean=0,timing=2,pitch=6,shuffled=6)

def weights(g):
    n=Counter(g)
    w=np.array([1/len(n)/n[t] for t in g])
    assert np.isclose(w.sum(),1)
    return w

def fit(X,y,g,d):
    X=X[:,:d]
    w=weights(g)
    mu=w@X
    scale=np.sqrt(w@((X-mu)**2))
    scale[scale<1.e-10]=1
    z=(X-mu)/scale
    b=w@y
    coef=np.linalg.solve((z.T*w)@z+.2*np.eye(d),(z.T*w)@(y-b)) if d else np.zeros(0)
    assert np.allclose(z.T@(w*(z@coef+b-y))+.2*coef,0)
    return dict(intercept=float(b),center=mu.tolist(),scale=scale.tolist(),coef=coef.tolist())

def metric(y,p,g):
    w=weights(g)
    err=p-y
    v=w@((p-w@p)**2)
    slope=(w@((p-w@p)*(y-w@y)))/v if v>1.e-12 else None
    return dict(mae=w@abs(err),rmse=np.sqrt(w@(err**2)),bias=w@err,observed=w@y,predicted=w@p,
                slope=slope,intercept=w@y-slope*(w@p) if slope is not None else None)

def study():
    pred={k:np.full(len(Y),np.nan) for k in arms}
    folds=[]
    indices=np.arange(len(Y))
    for h,shape in enumerate(shapes):
        test=indices[G==h]
        blocked={args[j] for j in test}
        train=np.array([i for i in indices if G[i]!=h and args[i] not in blocked])
        assert all(jobs[i] not in {jobs[t] for t in test} for i in train)
        assert len(set(G[train]))==9
        stats={}
        for k,d in arms.items():
            y=Y[train]
            if k=='shuffled':y=np.random.default_rng(4701+h).permutation(y)
            params=fit(X[train],y,G[train],d)
            p=np.array([api.score(x,params) for x in X])
            pred[k][test]=p[test]
            stats[k]=dict(held=metric(Y[test],p[test],G[test]),training=metric(y,p[train],G[train]))
        folds.append(dict(id=h,shape=shape,train=len(train),held=len(test),excluded=len(Y)-len(train)-len(test),stats=stats))
    summary={}
    for k,p in pred.items():
        assert np.isfinite(p).all()
        m=metric(Y,p,G)
        tr=float(np.mean([u['stats'][k]['training']['mae'] for u in folds]))
        assert np.isclose(m['mae'],np.mean([u['stats'][k]['held']['mae'] for u in folds]))
        summary[k]=dict(m,training=tr,gap=m['mae']-tr)
        print(k,*(round(summary[k][v],4) for v in ('training','mae','rmse','bias','slope','intercept','gap')))
    differences={}
    for key,base in [('pitch','mean'),('pitch','timing'),('timing','mean'),('pitch','shuffled')]:
        delta=[u['stats'][key]['held']['mae']-u['stats'][base]['held']['mae'] for u in folds]
        differences[key+'-'+base]=dict(wins=[i for i,x in enumerate(delta) if x<0],
                  losses=[i for i,x in enumerate(delta) if x>0],ties=delta.count(0),delta=delta)
        print(key,base,differences[key+'-'+base]['wins'])
    records=[dict(id=r['id'],shape=int(G[i]),target=Y[i],**{k:p[i] for k,p in pred.items()}) for i,r in enumerate(rows)]
    save('results.json',dict(digest=digest,plan=sha(D/'PLAN.md'),training=sha(Path(__file__)),
      api=sha(D/'residual47.py'),examples=len(rows),unique_inputs=len(set(args)),jobs=len(set(jobs)),
      target=[min(Y),max(Y)],summary=summary,differences=differences,folds=folds,held=records))
    # The scores above are frozen before exporting any whole-set model.
    models={k:fit(X,Y,G,d) for k,d in arms.items() if k!='shuffled'}
    save('residual47.json',dict(source=digest,metric='attack.vsNext',features=api.FEATURES,
          ranges=np.column_stack((X.min(0),X.max(0))).tolist(),models=models))
    for x,r,v in zip(X,rows,args):
        only=dict(zip(api.INPUTS,v))
        result=api.inspect(only)
        assert not result['outside'] and result==api.inspect(dict(only,attack={'vsNext':1.e10}))
        for k in models:assert abs(api.predict(*v,arm=k)-api.score(x,models[k]))<1.e-12 and api.predict(*v,arm=k)==result['db'][k]
    print('range',min(Y),max(Y),'export',sha(D/'residual47.json'))
    for u in folds:print(u['id'],u['held'],*[round(u['stats'][k]['held']['mae'],2) for k in arms])
if __name__=='__main__':study()
