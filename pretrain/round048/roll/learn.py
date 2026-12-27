"""Fit and evaluate continuous timing on measured fresh upward attacks only."""
from pathlib import Path
from collections import Counter,defaultdict
import sys,math,json
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import roll48 as law
from inventory import D,PINS,events,save,sha
ARMS=('clock','grip','prior','full')
R025=(.125261,.5)
R022=(.160,.074/.160)

def prepare(data,strict):
    history=defaultdict(list)
    rows=[]
    for r in data:
        if r['kind']!='up' or r['early'] or strict and r['held']:continue
        mem=history[r['tag']]
        assert not mem or mem[-1][0]<=r['start'] and mem[-1][1]<r['position']
        past=[z[2] for z in mem]
        args=(sorted(r['keys']),r['bass'],r['duration'],r['pulse'],r['strong'],past)
        x=law.inputs(*args)
        y=(r['width'],r['ratio'])
        assert min(y[0]*y[1],y[0]*(1-y[1]))>=.008-1e-10
        mem.append((r['finish'],r['position'],y))
        rows.append(dict(r,args=args,x=x,y=y,n=len(past)))
    return rows


def weights(rows):
    counts=Counter(r['tag'] for r in rows)
    players=Counter(t[:2] for t in counts)
    works=Counter(t[0] for t in players)
    w=np.array([1/(len(works)*works[t[0]]*players[t[:2]]*counts[t]) for t in map(lambda r:r['tag'],rows)])
    assert abs(w.sum()-1)<1e-10
    return w


def quantile(y,w,p):
    order=np.argsort(y,kind='stable')
    return float(y[order][np.searchsorted(np.cumsum(w[order]),p*w.sum())])


def bins(y,w,k):
    order=np.argsort(y,kind='stable')
    end=np.cumsum(w[order])
    start=end-w[order]
    for lo,hi in zip(np.arange(k)/k,np.arange(1,k+1)/k):
        part=np.zeros_like(w)
        part[order]=np.maximum(0,np.minimum(end,hi*w.sum())-np.maximum(start,lo*w.sum()))
        assert abs(part.sum()-w.sum()/k)<1e-10
        yield part


def ridge(x,y,w):
    mu=w@x
    scale=np.sqrt(w@((x-mu)**2))
    scale[scale<1.e-9]=1
    z=(x-mu)/scale
    center=w@y
    coef=np.linalg.solve(z.T@(w[:,None]*z)+.2*np.eye(z.shape[1]),(z.T*w)@(y-center))
    assert np.max(abs(z.T@(w[:,None]*(center+z@coef-y))+.2*coef))<1.e-10
    return dict(center=mu.tolist(),scale=scale.tolist(),intercept=center.tolist(),coef=coef.T.tolist())


def fit(train):
    assert set(r['work'] for r in train)=={1,2,3}
    w=weights(train)
    y=np.array([r['y'] for r in train])
    median=[quantile(t,w,.5) for t in y.T]
    atoms=[]
    for part in bins(y[:,0],w,4):
        for mass in bins(y[:,1],part,3):
            atoms.append([mass.sum(),*(mass@y/mass.sum()).tolist()])
    models={name:ridge(np.array([r['x'][name] for r in train]),y,w) for name in ARMS}
    rng=np.random.default_rng(4801)
    shuffled=y.copy()
    for work in (1,2,3):
        ii=np.flatnonzero([r['work']==work for r in train])
        shuffled[ii]=y[rng.permutation(ii)]
    shuffle=ridge(np.array([r['x']['full'] for r in train]),shuffled,w)
    return dict(median=median,models=models,atoms=atoms),shuffle


def forecast(row,model,shuffle):
    vals=dict(editorial=R022,even=R025,median=model['median'])
    for arm in ARMS:vals[arm]=law.timing(row['x'][arm],model['models'][arm])
    vals['hidden']=law.timing(row['x']['grip']+[0.,0.],model['models']['full'])
    vals['shuffle']=law.timing(row['x']['full'],shuffle)
    return vals


def gaps(x):
    return np.stack((1000*x[...,0]*x[...,1],1000*x[...,0]*(1-x[...,1])),axis=-1)


def points(rows,values):
    w=weights(rows)
    y=np.array([r['y'] for r in rows])
    out={}
    for arm in values[0]:
        v=np.array([p[arm] for p in values])
        err=v-y
        g=abs(gaps(v)-gaps(y))
        out[arm]=dict(width_ms=w@abs(err[:,0])*1000,share=w@abs(err[:,1]),middle_ms=w@g[:,0],
                      gaps_ms=w@g.mean(1),bias_ms=w@err[:,0]*1000,
                      rmse_ms=np.sqrt(w@(err[:,0]**2))*1000)
    return out


def dist(y,w,values):
    mass=values[:,0]
    assert np.isclose(mass.sum(),1)
    u=values[:,1:]
    out={}
    for key,x,v in [('width_ms',y[:,0:1]*1000,u[:,0:1]*1000),('share',y[:,1:2],u[:,1:2]),('gaps_ms',gaps(y),gaps(u))]:
        def score(a):
            return np.linalg.norm(a[:,None,:]-v[None,:,:],axis=2)@mass
        out[key]=float(w@score(x)-.5*mass@score(v))
        if x.shape[1]==1:
            lo,hi=[quantile(v[:,0],mass,q) for q in (.1,.9)]
            out[key+'_interval']=dict(lo=lo,hi=hi,covered=w@((lo<=x[:,0])&(x[:,0]<=hi)))
    return out


def distributions(rows,model):
    atoms=np.array(model['atoms'])
    x=gaps(atoms[:,1:])
    # Destruction of dependence between neighboring gap durations.
    independent=np.array([[a*b,(g+h)/1000,g/(g+h)] for a,(g,_) in zip(atoms[:,0],x)
                          for b,(_,h) in zip(atoms[:,0],x)])
    y=np.array([r['y'] for r in rows])
    w=weights(rows)
    out={k:dist(y,w,np.array([[1.,*v]])) for k,v in [('even',R025),('editorial',R022),('median',model['median'])]}
    out.update(empirical=dist(y,w,atoms),independent=dist(y,w,independent))
    return out


def summarize(rows,preds):
    groups={}
    for kind,fn in [('first',lambda r:r['n']==0),('prior',lambda r:r['n']>=1),
                    ('prior3',lambda r:r['n']>=3),('manual',lambda r:r['alignment']!='auto')]:
        ids=[i for i,r in enumerate(rows) if fn(r)]
        if ids:
            subset=[rows[i] for i in ids]
            groups[kind]=dict(n=len(ids),players=len({r['player'] for r in subset}),
                      scores=points(subset,[preds[i] for i in ids]))
    return groups


def evaluate(data,strict):
    rows=prepare(data,strict)
    train=[r for r in rows if r['work']<=3]
    model,shuffle=fit(train)
    if strict:
        save('roll48.json',dict(model,license='CC BY-NC-SA 4.0, ACoRD, see README.md',n=len(train),format=1))
        law.fitted.cache_clear()
    musicians=sorted({r['player'] for r in rows})
    excluded={p:fit([r for r in train if r['player']!=p]) for p in musicians}
    report=dict(n_fit=len(train),players=len({r['player'] for r in train}),median=model['median'],
          train=points(train,[forecast(r,model,shuffle) for r in train]),works={})
    for work in [4,5]:
        test=[r for r in rows if r['work']==work]
        p=[forecast(r,model,shuffle) for r in test]
        q=[forecast(r,*excluded[r['player']]) for r in test]
        if strict:
            for r,pred in zip(test,p,strict=True):
                for k in ARMS:
                    result=law.predict(*r['args'],arm=k)
                    assert result and (result['width'],result['ratio'])==pred[k]
        checks={}
        for name,vals in [('shared',p),('unseen',q)]:
            checks[name]=points(test,vals)
            checks[name+'_groups']=summarize(test,vals)
        who={}
        for m in musicians:
            ids=[i for i,r in enumerate(test) if r['player']==m]
            if not ids:continue
            sample=[test[i] for i in ids]
            who[m]=dict(n=len(ids),takes=len({r['tag'] for r in sample}),
                shared=points(sample,[p[i] for i in ids]),unseen=points(sample,[q[i] for i in ids]),
                distribution=distributions(sample,model))
        report['works'][work]=dict(n=len(test),musicians=who,distribution=distributions(test,model),**checks)
        print('strict',strict,'work',work,'n',len(test))
        for k in checks['shared']:
            print(k,*[' '.join(f'{u[key]:.4f}' for key in ('width_ms','share','gaps_ms'))
                       for u in [checks[z][k] for z in ('shared','unseen')]])
        for k,metrics in report['works'][work]['distribution'].items():
            print('dist',k,*[round(metrics[v],4) for v in ('width_ms','share','gaps_ms')])
    return report


def main():
    data=events()
    result={k:evaluate(data,s) for k,s in [('strict',True),('all_post',False)]}
    metric_names=('width_ms','share','middle_ms','gaps_ms')
    runs=[w[mode] for w in result['strict']['works'].values() for mode in ('shared','unseen')]
    gates={m:all(s['full'][m]<min(s[k][m] for k in ('even','median','clock')) for s in runs)
              for m in metric_names}
    for k in ('even','independent'):
        gates['distribution_vs_'+k]=all(w['distribution']['empirical'][m]<w['distribution'][k][m]
            for m in ('width_ms','share','gaps_ms') for w in result['strict']['works'].values())
    print('gates',gates)
    save('results.json',dict(source=PINS,script={p:sha(D/p) for p in ('inventory.py','learn.py','PLAN.md','roll48.py','roll48.json')},
           gates=gates,**result))
if __name__=='__main__':main()
