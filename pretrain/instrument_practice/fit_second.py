"""Pairwise opportunity cost of an adjacent course. See SECOND.md."""
import json
import sys
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from random import Random
from itertools import product
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from hands import shapes,utility
from viol_gesture import play
from second_rank import CURRENT,NAMES,features,rank,model

SEED=739201
WEIGHTS=json.loads((HERE/'hands.json').read_text())['viol']['weights']


@lru_cache(None)
def centers(incoming,outgoing):
    result=[]
    for b in range(38,63):
        if not (38<=b-incoming<=69 and 38<=b+outgoing<=69):
            continue
        for step in (3,4,7,8,9):
            for shape in shapes('viol',b,(b+step,)):
                result.append((shape,shapes('viol',b-incoming,()),shapes('viol',b+outgoing,())))
    return result


def context(rng,contours):
    delta=rng.choice(contours)
    grip,left,right=rng.choice(centers(*delta))
    prev,nxt=rng.choice(left),rng.choice(right)
    prior=rng.choice((.30,.50,.75,1.,1.5))
    span=rng.choice((.45,.5,.625,.8,1.,1.5,2.,3.))
    end=rng.choice((.125,.25,.375,.5,.75,1.,1.5))
    connected=bool(rng.randrange(2))
    hand=play(prev,0.,prior,connected=connected)[2]
    strong=bool(rng.randrange(2))
    def measure(shape):
        _,a,state=play(shape,prior,span,hand,connected=connected,strong=strong)
        _,b,_=play(nxt,prior+span,end,state,connected=connected)
        return a['delay_s']*(1/span+.2)+b['delay_s']*(1/end+.2)
    loss=measure(grip)-measure(grip[:1])
    old=utility(WEIGHTS,prev,grip,prior)-utility(WEIGHTS,prev,grip[:1],prior)
    x=features(prev,grip,nxt,span,end,connected)
    return x,loss,old,span


def panel(n,groups,rng):
    rows=[]; ties=0
    for _ in range(n):
        a,b=context(rng,groups),context(rng,groups)
        diff=b[1]-a[1] # positive means taking the first is better
        if abs(diff)<1e-9:
            ties+=1
            continue
        rows.append((np.subtract(a[0],b[0]),diff,a[2]-b[2],a[3]-b[3]))
    return tuple(map(np.array,zip(*rows))),ties


def fit(x,y):
    w=np.zeros(x.shape[1])
    for _ in range(20):
        p=np.exp(-np.logaddexp(0,-x@w))
        grad=x.T@(p-y)/len(y)+.002*w
        h=(x.T*(p*(1-p)))@x/len(y)+.002*np.eye(len(w))
        w-=np.linalg.solve(h,grad)
    assert np.max(np.abs(grad))<1e-7 and np.isfinite(w).all()
    return w


def compare(d,s):
    match=np.where(abs(s)<1e-10,.5,(d*s>0).astype(float))
    return dict(agreement=float(match.mean()),regret=float((np.abs(d)*(1-match)).mean()),
                losses=int((match==0).sum()),ties=int((match==.5).sum()))


def main():
    rng=Random(SEED)
    pool=list(product(range(-9,10),repeat=2))
    rng.shuffle(pool)
    train,test=pool[72:],pool[:72]
    assert set(train).isdisjoint(test)
    (x,d,_,_),ties=panel(5000,train,rng)
    (z,u,incumbent,longer),held_ties=panel(1600,test,rng)
    # Very small fit exercises both the numpy and the pure Python scorer.
    check=fit(x[:40],d[:40]>0)
    assert abs(rank(check,z[0])-z[0]@check)<1e-10
    full=fit(x,d>0)
    incoming=fit(x[:,:len(CURRENT)],d>0)
    shuffled=list(d>0); rng.shuffle(shuffled)
    scores={'full':z@full, 'current':z[:,:len(CURRENT)]@incoming, 'utility':incumbent,
            'longer':longer,'shuffled':z@fit(x,np.asarray(shuffled)),'random':np.zeros(len(u))}
    results={k:compare(u,v) for k,v in scores.items()}
    retain=(results['full']['agreement']>.5 and
            all(results['full']['regret']<r['regret'] for k,r in results.items() if k!='full'))
    out=dict(names=NAMES,weights=full.tolist(),retained=retain)
    target=HERE/'second_weights.json'
    target.write_text(json.dumps(out,indent=2)+'\n')
    model.cache_clear()
    loaded=model() if retain else json.loads(target.read_text())['weights']
    assert np.max(abs(np.array([rank(loaded,row) for row in z])-scores['full']))<1e-10
    report=dict(seed=SEED,heldContours=test,trainContours=len(train),training=len(x),held=len(z),
                trainingTies=ties,heldTies=held_ties,performance=results,retained=retain,
                currentOnly=incoming.tolist(),
                sources={f:sha256((HERE/f).read_bytes()).hexdigest() for f in (
                    'hands.py','hands.json','viol_gesture.py','second_rank.py','fit_second.py',target.name)})
    (HERE/'second_fit.json').write_text(json.dumps(report,indent=2)+'\n')
    print(len(d),len(u),retain,results)


if __name__=='__main__':
    main()
