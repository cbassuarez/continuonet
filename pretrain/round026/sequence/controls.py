"""Score rivals on exactly the same time positions as the fitted correction."""
import sys
from pathlib import Path
import json
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import run
from run import old,OUT,matrices,train,step,logistic,SEED
import track26


def partial(p,events,valid,h):
    g=logistic(events@p['G']-1)
    c=events@p['W']
    for j in range(len(c)):
        h=valid[j]*(h+g[j]*(np.tanh(c[j]+h@p['U'])-h))
    return (h@p['v']).ravel()


def challenge(p,r):
    rows=r['rows']
    t,i=r['idx']
    bias=r['b'][t,i]
    x,v=r['x'],r['valid']
    h=step(p,r)[2]
    head=np.arange(-4,0)[:,None]+t
    recent=x[head,i]
    valid=v[head,i]
    assert valid.all()
    prev=h[t-4,i]
    got=partial(p,recent,valid,prev)
    target=step(p,r,learn=False)[1][t,i]
    assert np.allclose(bias+got,target,atol=1.e-12,rtol=0)
    last=partial(p,recent,valid,np.zeros_like(prev))
    scores=dict(current=target,four=bias+last,summary=bias)
    for label,mask in [('score_clock',[0,1,1,1,1]),('activity',[1,0,0,0,0])]:
        scores[label]=step(p,dict(r,x=x*mask),learn=False)[1][t,i]
    # A reversed earlier prefix still precedes the actual most recent four.
    # Reverse only the contiguous spans surviving the last state reset.
    reversed_h=np.zeros_like(prev)
    for k,(j,n) in enumerate(zip(t-4,i,strict=True)):
        for event in range(j-1,-1,-1):
            if not v[event,n,0]:
                break
            z=x[event,n]
            a=logistic(z@p['G']-1.)
            u=reversed_h[k]
            reversed_h[k]+=a*(np.tanh(z@p['W']+u@p['U'])-u)
    scores['reverse']=bias+partial(p,recent,valid,reversed_h)
    by={(q['tag'],q['i']):k for k,q in enumerate(rows)}
    left,right=[],[]
    for k,q in enumerate(rows):
        work,artist,take=q['tag']
        other=next((by[((work,artist,u),q['i'])] for u in range(take+1,take+5)
             if ((work,artist,u),q['i']) in by),None)
        if other is None:
            other=next((by[((work,artist,u),q['i'])] for u in range(1,take)
                if ((work,artist,u),q['i']) in by),None)
        if other is not None:
            left.append(k)
            right.append(other)
    active=[rows[k] for k in left]
    paired=bias[left]+partial(p,recent[:,left],valid[:,left],prev[right])
    return dict(scores={k:run.fields(rows,logistic(z)) for k,z in scores.items()},n=len(left),
          correct=run.fields(active,logistic(target[left])),other=run.fields(active,logistic(paired)))


def folds(panels):
    rows=panels['train']['rows']
    out={}
    for name in sorted(set(r['player'] for r in rows)):
        train_rows=[r for r in rows if r['player']!=name]
        keep=np.array([r['player']!=name for r in rows])
        beta=old.logistic(old.values(train_rows,'x'),old.values(train_rows,'y'),300*old.weights(train_rows))
        changed={}
        for split,r in panels.items():
            rr=r['rows']
            b=np.zeros_like(r['b'])
            w=np.zeros_like(b)
            b[r['idx']]=old.values(rr,'x')@beta
            if split=='train':
                w[tuple(x[keep] for x in r['idx'])]=old.weights(train_rows)
            changed[split]=dict(r,b=b,w=w)
        p=train(changed,16,'full',0,fixed=15)[0]
        for label in ('dev','test'):
            r=changed[label]
            scores=step(p,r,learn=False)[1]
            mask=np.array([q['player']==name for q in r['rows']])
            if not mask.any():
                continue
            pull=tuple(z[mask] for z in r['idx'])
            data=[q for q in r['rows'] if q['player']==name]
            out.setdefault(label,[]).append(dict(base=run.fields(data,logistic(r['b'][pull])),
                                                   full=run.fields(data,logistic(scores[pull]))))
    return out


def portable(panels):
    bundle=dict(width=16)
    with np.load(OUT/'packed8.npz') as src:
        for k in ('W','U','v','G'):
            bundle[k]=dict(q=src[k].ravel().tolist(),scale=src[k+'_scale'].item())
    old.save(HERE/'weights.json',bundle)
    test=track26.Track()
    pars={k:np.asarray(v) for k,v in test.weights.items()}
    out={}
    for label,r in panels.items():
        oracle=step(pars,r,learn=False)[1]
        stream=r['b'].copy()
        for i in range(stream.shape[1]):
            test.reset()
            for t in range(stream.shape[0]):
                stream[t,i]+=test.prior()
                test.advance(r['x'][t,i].tolist() if r['valid'][t,i,0] else None)
        err=abs(oracle-stream).max()
        draw=np.random.default_rng(SEED).random(len(r['rows']))
        assert err<1.e-10 and np.array_equal(logistic(oracle[r['idx']])>draw,logistic(stream[r['idx']])>draw)
        out[label]=err
    return out


def main():
    panels=matrices()[1]
    with np.load(OUT/'full.npz') as f:
        p=dict(f)
    fixed=portable(panels)
    out=dict(portable=fixed,folds=folds(panels),tests={})
    for label in ('dev','test'):
        panel=out['tests'][label]=challenge(p,panels[label])
        print(label,{k:round(float(v['all']['loss']),6) for k,v in panel['scores'].items()},
            panel['n'],panel['correct']['all']['loss'],panel['other']['all']['loss'])
        gains=np.array([a['base']['all']['loss']-a['full']['all']['loss'] for a in out['folds'][label]])
        print(gains,gains.mean())
    old.save(HERE/'controls.json',out)


if __name__=='__main__':
    main()
