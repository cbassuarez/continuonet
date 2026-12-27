"""Fixed paired arithmetic comparison using ACoRD bass23. No player changes."""
from hashlib import sha256
from pathlib import Path
import json
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'bass')]
import fit as base
import bass23
import infer

STEPS=240
ARMS=('bfgs','float','gradient8','both8')


def signed(x,axis=0):
    peak=np.max(np.abs(x),axis=axis,keepdims=True)
    scale=np.where(peak==0,1.,peak/127)
    q=np.rint(x/scale)
    assert np.max(np.abs(q))<=127
    return q.astype(np.int8),scale


def product(a,b):
    assert a.dtype==b.dtype==np.int8
    assert a.shape[1]*127**2<=np.iinfo(np.int32).max
    # Widen *before* the dot. NumPy int8 matmul would wrap the sum.
    return np.ascontiguousarray(a,dtype=np.int32) @ np.ascontiguousarray(b,dtype=np.int32)


def integer_error(qx,sx,e):
    qe,se=signed(e)
    return product(qx.T,qe)*(sx.T*se)


def loss(x,y,wt,ridge,w):
    p=base.probabilities(x@w)
    return -wt@np.log(p[np.arange(len(x)),y])+.5*np.sum(w**2*ridge)


def verify(x,y,wt,ridge):
    rng=np.random.default_rng(23054)
    subset=rng.choice(len(x),size=73,replace=False)
    a=x[subset]
    t=y[subset]
    v=wt[subset]/wt[subset].sum()
    w=rng.normal(size=(x.shape[1],base.K))*.1
    e=(base.probabilities(a@w)-np.eye(base.K)[t])*v[:,None]
    g=a.T@e+ridge*w
    delta=np.zeros_like(w)
    central=np.empty_like(w)
    for row in np.ndindex(w.shape):
        delta[row]=1.e-5
        central[row]=(loss(a,t,v,ridge,w+delta)-loss(a,t,v,ridge,w-delta))/(2.e-5)
        delta[row]=0.
    err=float(np.max(abs(g-central)))
    assert err < 1e-8
    q,s=signed(a)
    b,sb=signed(e)
    assert np.array_equal(product(q.T,b),q.T.astype(object)@b.astype(object))
    assert np.all(integer_error(q,s,np.zeros_like(e))==0)
    return dict(finite_difference_max=err,integer_sums=int(w.size),
                accumulator_bound=int(len(x)*127**2),zero_preserved=True)


def train(x,y,wt,ridge,eight):
    labels=np.eye(base.K)[y]
    w=np.zeros((x.shape[1],base.K))
    w[0]=np.log(np.maximum(wt@labels,1e-8))
    w[0]-=w[0].mean()
    q,s=signed(x)
    m=np.zeros_like(w)
    u=np.zeros_like(w)
    checks={}
    for i in range(1,STEPS+1):
        error=(base.probabilities(x@w)-labels)*wt[:,None]
        g=integer_error(q,s,error) if eight else x.T@error
        if eight and i in (1,STEPS):
            ref=x.T@error
            diff=np.linalg.norm(g-ref)
            assert diff>0
            checks[i]=dict(l2_error=diff,relative_error=diff/np.linalg.norm(ref))
        g+=ridge*w
        m=.9*m+.1*g
        u=.999*u+.001*g*g
        w-=.04*(m/(1-.9**i))/(np.sqrt(u/(1-.999**i))+1.e-8)
    return w,checks


def compare(rows,x,y,train_idx,archive=False):
    weights=base.mass(rows,train_idx)
    center=weights@x[train_idx]
    scale=np.maximum(.2,np.sqrt(weights@(x[train_idx]-center)**2))
    z=np.column_stack((np.ones(len(x)),(x-center)/scale))
    a,t=z[train_idx],y[train_idx]
    ridge=np.full((a.shape[1],1),.003)
    ridge[0]=.0001
    bfgs,_=base.optimize(a,t,weights)
    fp,_=train(a,t,weights,ridge,False)
    q8,err=train(a,t,weights,ridge,True)
    qw,sw=signed(q8)
    qz,sz=signed(z,axis=1)
    outputs={'bfgs':z@bfgs,'float':z@fp,'gradient8':z@q8,'both8':product(qz,qw)*(sz*sw)}
    scores={k:base.probabilities(v) for k,v in outputs.items()}
    checks={}
    if archive:
        checks.update(verify(a,t,weights,ridge),gradients=err)
        original=bass23.model()
        assert np.max(np.abs(bfgs.T-original['weights']['four']))<1e-7
        data=dict(center=center,scale=scale,weights=qw.T,scales=sw.ravel(),features=bass23.FEATURES,
                  edges=bass23.EDGES,status='arithmetic check')
        base.write(HERE/'q8.json',data)
        infer.parameters.cache_clear()
        replay=np.asarray([infer.probabilities(r['x']) for r in rows])
        delta=np.max(np.abs(replay-scores['both8']))
        assert delta<1e-12,delta
        checks.update(replay=len(rows),max_difference=delta)
    return scores,checks


def evaluate(rows,y,scores,idx):
    weights=base.mass(rows,idx)
    baseline=scores['float'][idx].argmax(axis=1)
    results={}
    for name in ARMS:
        p=scores[name][idx]
        info=base.evaluate(p,y[idx],weights)
        results[name]=dict(**info,changed=int(np.sum(p.argmax(axis=1)!=baseline)))
    for name in ('gradient8','both8'):
        info=results[name]
        info['passed']=all(info['nll']<=results[k]['nll']+.001 and
            abs(info['short_forecast']-results[k]['short_forecast'])<=.001 for k in ('float','bfgs'))
    return results


def main():
    rows,_=base.load()
    x=np.array([r['x'] for r in rows])
    y=np.array([r['y'] for r in rows])
    work=np.array([r['work'] for r in rows])
    players=np.array([r['player'] for r in rows])
    pool=work<=3
    pred,checks=compare(rows,x,y,np.flatnonzero(pool),True)
    disjoint={k:np.full_like(v,np.nan) for k,v in pred.items()}
    for who in sorted(set(players)):
        test=players==who
        forecast,_=compare(rows,x,y,np.flatnonzero(pool & ~test))
        for name in ARMS:
            disjoint[name][test]=forecast[name][test]
    reports={}
    for w in (4,5):
        ids=np.flatnonzero(work==w)
        separate={}
        for who in sorted(set(players)):
            ix=np.flatnonzero((work==w)&(players==who))
            r=evaluate(rows,y,disjoint,ix)
            separate[str(who)]={k:dict(nll=v['nll'],short=v['short_forecast'],passed=v.get('passed'))
                                for k,v in r.items()}
        reports[w]=dict(n=len(ids),all=evaluate(rows,y,pred,ids),
                        disjoint=evaluate(rows,y,disjoint,ids),players=separate)
        print(w,{k:(round(r['nll'],7),r.get('passed')) for k,r in reports[w]['all'].items()})
    passed={name:all(r['all'][name]['passed'] for r in reports.values())
            for name in ('gradient8','both8')}
    output=dict(steps=STEPS,training=int(sum(pool)),checks=checks,works=reports,passed=passed,
                weights=sha256((HERE/'q8.json').read_bytes()).hexdigest())
    base.write(HERE/'checks.json',output)
    print(passed)


if __name__=='__main__':
    main()
