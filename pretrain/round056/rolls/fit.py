"""Exit model, fixed comparisons only. No gameplay export."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,os
for key in ('OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
import numpy as np
D=Path(__file__).resolve().parent
DATA=D.parents[2]/'local/round056/rolls/counts.json'
PIN='5cce2a746b083b32f30f6f7c8845edb0cdbf02a4060f8e839c103d7442729ed5'
NAMES=['downbeat','last','short_meter','missing_floor','step','leap','fresh_floor',
       'age2','age3','wave','triad','middle','rising','wide']
SPEC={'nuisance':list(range(7)),'age':list(range(9)),
      'contour':list(range(7))+list(range(9,14)),'full':list(range(14))}
def read():
    raw=DATA.read_bytes()
    assert sha256(raw).hexdigest()==PIN
    data=json.loads(raw)
    assert len(data['groups'])==114 and not data['errors']
    rows=[]
    for k,counts in data['groups'].items():
        for token,n in counts.items():
            flags,y,h=token.split('|')
            assert len(flags)==len(NAMES) and y in ('broken','compact','other')
            rows.extend([(k,[int(f) for f in flags],y,int(h))]*n)
    g,x,y,h=map(np.array,zip(*rows))
    assert len(g)==sum(row.get('broken_broken',0)+row.get('broken_compact',0)+row.get('broken_other',0)
                       for row in data['report'].values())
    return data,g,x.astype(float),y,h

def weights(g,training=False):
    counts=Counter(g)
    # Same total mass across works. The total effective count cannot exceed
    # twenty times their number or the number of actual observations.
    mass=min(20.,len(g)/len(counts)) if training else 1/len(counts)
    return np.array([mass/counts[k] for k in g])
def logistic(z):return 1/(1+np.exp(-z))
def design(x,cols):return np.column_stack([np.ones(len(x)),x[:,cols]])
def model(g,x,y,cols):
    assert all(k.startswith('fit|') for k in g)
    X=design(x,cols)
    w=weights(g,True)
    penalty=np.diag([0.]+[2.]*len(cols))
    beta=np.zeros(X.shape[1])
    for _ in range(50):
        p=logistic(X@beta)
        score=X.T@(w*(p-y))+penalty@beta
        if max(abs(score))<1e-9:break
        H=((w*p*(1-p))*X.T)@X+penalty
        beta-=np.linalg.solve(H,score)
    else:raise ValueError('did not converge')
    return beta

def shuffle(g,x,rng):
    out=x.copy()
    for k in np.unique(g):
        idx=np.flatnonzero(g==k)
        out[idx,7:]=x[rng.permutation(idx),7:]
    return out

def predict(gt,xt,yt,x):
    assert all(k.startswith('fit|') for k in gt)
    w=weights(gt,True)
    prior=(1+w@yt)/(2+w.sum())
    z={'pooled':np.full((1,len(x)),prior)}
    pars={'pooled':round(float(prior),7)}
    for name,cols in SPEC.items():
        beta=model(gt,xt,yt,cols)
        z[name]=logistic(design(x,cols)@beta)[None,:]
        pars[name]=dict(zip(['intercept']+[NAMES[i] for i in cols],beta.round(7).tolist()))
    rng=np.random.default_rng(56054)
    cols=SPEC['full']
    z['shuffle']=np.array([logistic(design(x,cols)@model(gt,shuffle(gt,xt,rng),yt,cols)) for _ in range(32)])
    return z,pars

def inventory(g,y):
    groups=set(g)
    yes=set(g[y==1])
    no=set(g[y==0])
    return dict(cells=len(g),continuations=int(y.sum()),groups=len(groups),both=len(yes&no),
                with_continue=len(yes),with_exit=len(no),composers=Counter(k.split('|')[1] for k in groups),
                raw_rate=round(float(y.mean()),6) if len(g) else None,
                balanced_rate=round(float(weights(g)@y),6) if len(g) else None)

def item_loss(y,p):
    return -np.log(np.where(y,p,1-p))
def performance(g,y,pred,mask,detail=False):
    g,y=g[mask],y[mask]
    report=inventory(g,y)
    if not len(g):return report
    w=weights(g)
    nms=list(pred)
    losses={}
    for name,raw in pred.items():
        p=raw[:,mask]
        ll=item_loss(y,p)
        losses[name]=ll.mean(0)
        report.setdefault('metrics',{})[name]=dict(log=round(float((ll@w).mean()),6),
              brier=round(float((((p-y)**2)@w).mean()),6),forecast=round(float((p@w).mean()),6))
    groups=sorted(set(g))
    both=sorted(set(g[y==1])&set(g[y==0]))
    for name,baseline in [('full','nuisance'),('age','nuisance'),('contour','nuisance'),('full','age'),('full','shuffle')]:
        diff=losses[baseline]-losses[name]
        gains={k:float(diff[g==k].mean()) for k in groups}
        report.setdefault('wins',{})[name+'_'+baseline]=dict(all=sum(v>0 for v in gains.values()),
                 mixed=sum(gains[k]>0 for k in both))
    if detail:
        report['per_group']={k:dict(n=int((g==k).sum()),continuations=int(y[g==k].sum()),
            log={n:round(float(losses[n][g==k].mean()),6) for n in nms}) for k in groups}
        calibration=[]
        p=pred['full'][0,mask]
        for b in range(5):
            ix=(p*5).astype(int)==b
            if not any(ix):continue
            mass=w[ix].sum()
            calibration.append(dict(bin=b,n=int(ix.sum()),groups=len(set(g[ix])),
               forecast=round(float(w[ix]@p[ix]/mass),6),seen=round(float(w[ix]@y[ix]/mass),6)))
        report['full_bins']=calibration
    return report

def main():
    data,g,x,label,h=read()
    y=(label=='broken').astype(float)
    splits={s:np.array([k.startswith(s+'|') for k in g]) for s in ('fit','test','external')}
    train=splits['fit']
    scores,params=predict(g[train],x[train],y[train],x)
    report=dict(counts_sha256=PIN,pins={f:sha256((D/f).read_bytes()).hexdigest() for f in ('PLAN.md','extract.py','fit.py')},
                sources=data['pins'],fitted=params)
    for split,m in splits.items():
        pop=[k for k in data['report'] if k.startswith(split+'|')]
        counts=sum((Counter(data['report'][k]) for k in pop),Counter())
        out=report[split]=dict(allocated=len(pop),counts=counts,inventory=inventory(g[m],y[m]))
        floor=(x[:,4]+x[:,5])>0
        for name,mask in [('all',m),('after_two',m & (x[:,7]==1)),('floor_change',m & floor),
                         ('broken_compact',m & (label!='other')),('changed_grip',m & (h==1))]:
            out[name]=inventory(g[mask],y[mask]) if split=='fit' or name=='changed_grip' else performance(g,y,scores,mask,name=='all')
        if split=='fit':continue
        mixed=[k for k in pop if len(set(y[g==k]))==2]
        out['mixed']=performance(g,y,scores,m & np.isin(g,mixed))
        for name in ('all','mixed','after_two','floor_change','broken_compact'):
            v=out[name]
            print(split,name,v['cells'],v['groups'],v['both'],{k:r['log'] for k,r in v.get('metrics',{}).items()})
    def eligible(part):
        v=part['broken_compact']
        if v['both']<3:return False
        z=v['metrics']
        return (all(z['full'][k]<z[b][k] for k in ('log','brier') for b in ('pooled','nuisance'))
                and z['full']['log']<z['shuffle']['log']
                and all(v['wins']['full_'+b]['mixed']>v['both']/2 for b in ('nuisance','shuffle')))
    report['compact_evidence']=all(eligible(report[k]) for k in ('test','external'))
    (D/'results.json').write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')
if __name__=='__main__':main()
