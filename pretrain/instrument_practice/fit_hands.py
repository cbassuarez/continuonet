"""Distill an editorial movement cost on successive playable grips. See HANDS.md."""
from functools import lru_cache
from itertools import product
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from hands import (TUNINGS, FEATURES, describe, fingering, frame, fret_mm,
                   hand_release, options, shapes)

HELD = {2,7,10}
FIRST = {
    'viol': [.6815461660870165, -4.097122566099433, -1.0356619614075067,
             .21071486321488078, -1.4288411853332645, 4.3040413087446225,
             1.9359149898744836, 0., 0., 0., -.6877344609290857],
}


def first_features(prev,shape,seconds):
    # Evaluate the old ranking on exactly the new admissible candidate sets.
    frets = [f for c,f in shape if f]
    shift = abs(frame(prev)-frame(shape)) if prev and frets else 0
    cross = abs(prev[0][0]-shape[0][0]) if prev else 0
    common = len(set(prev)&set(shape))
    span = max(frets)-min(frets) if frets else 0
    holes = max(c for c,f in shape)-min(c for c,f in shape)+1-len(shape)
    return [int(shape[0][1]==0),sum(frets)/4,shift,cross,span,len(shape)-1,len(frets),
            int(shape[0][0]>6),common,holes,(shift+.4*cross)/max(.15,seconds)]


def effort(kind,prev,shape,seconds):
    # Independent nonlinear proxy. A reduced chord and an open bass are both legal.
    touch = {(c,f,i) for (c,f),i in zip(shape,fingering(shape))}
    retained = touch.intersection((c,f,i) for (c,f),i in zip(prev,fingering(prev)))
    high = [f for c,f in shape if f]
    x = [fret_mm(kind,f) for f in high]
    stretch = max(x)-min(x) if x else 0.
    hand = .058*sum(f*f for f in high)+.12*len(high)+.00015*stretch**2
    transfer = hand_release(kind,prev,shape)
    cross = abs(prev[0][0]-shape[0][0])
    move = .22*cross+.07*max(0,cross-1)**2
    move += .16*(shape[0][0]==6 or shape[-1][0]==1)
    occupied = (transfer+.016*cross)/seconds
    return (hand+move+14*transfer+2.5*occupied+2*occupied**2
            -1.5*(len(shape)-1)
            -sum(.65 if f else .28 for c,f,i in retained) - .65*(shape[0][1]==0))


@lru_cache(None)
def priors(kind,bass):
    # Keep single-note alternatives. Add two real grips independently of the target.
    found = list(shapes(kind,bass,()))
    for intervals in ((4,7),(3,8)):
        chords = [s for s in options(kind,bass,{(bass+i)%12 for i in intervals}) if len(s)>1]
        if chords:
            grip = min(chords,key=lambda s:(-len(s),sum(f*f for c,f in s)))
            if grip not in found:
                found.append(grip)
    return tuple(found)


def tasks(kind):
    for bass in range(min(TUNINGS[kind]),max(TUNINGS[kind])+8):
        held = bass%12 in HELD
        for intervals in ((),(4,),(4,7),(3,8),(3,7,10)):
            chords = tuple(options(kind,bass,{(bass+i)%12 for i in intervals}))
            if len(chords)<2:
                continue
            for step in (-7,-2,0,2,5):
                if not held and (bass+step)%12 in HELD:
                    continue
                for prev,seconds in product(priors(kind,bass+step),(.24,.8,2.)):
                    yield bass,prev,chords,seconds


def studies(kind):
    for bass,prev,chords,seconds in tasks(kind):
        cost = np.array([effort(kind,prev,c,seconds) for c in chords])
        x = np.array([describe(prev,c,seconds,kind) for c in chords])
        yield bass,prev,chords,seconds,x,cost


def train(data,shuffle=False):
    rng = np.random.default_rng(42017)
    pairs,weights = [],[]
    for bass,prev,chords,seconds,x,cost in data:
        if bass%12 in HELD:
            continue
        if shuffle:
            cost = rng.permutation(cost)
        diff = x[cost.argmin()]-x[cost>cost.min()+.01]
        if len(diff):
            pairs.extend(diff)
            weights.extend([1/len(diff)]*len(diff))
    X = np.array(pairs)
    mass = np.array(weights)
    support = np.count_nonzero(X,axis=0)
    assert support.min()>0, dict(zip(FEATURES,support))
    w = np.zeros(X.shape[1])
    for _ in range(24):
        p = 1/(1+np.exp(np.clip(X@w,-40,40)))
        h = (X.T*(p*(1-p)*mass))@X + np.eye(len(w))*.4
        w += np.linalg.solve(h,X.T@(p*mass)-.4*w)
    return w,len(X),support.tolist()


def score(data,kind,w,name):
    by_bass = {p:[] for p in sorted(HELD)}
    for bass,prev,chords,seconds,x,cost in data:
        if bass%12 not in HELD:
            continue
        if name in ('first','low_fret'):
            value = np.array([first_features(prev,c,seconds) for c in chords])@(FIRST[kind] if w is None else w)
        elif name=='static':
            value = np.array([describe((),c,seconds,kind) for c in chords])@w
        else:
            value = x@w
        by_bass[bass%12].append(cost[value.argmax()]-cost.min())
    all_rows = [v for values in by_bass.values() for v in values]
    return dict(exact=round(float(np.mean(np.array(all_rows)<1.e-7)),4),
                regret=round(float(np.mean(all_rows)),4),
                regret_by_bass={str(p):round(float(np.mean(v)),4) for p,v in by_bass.items()})


def fit(kind):
    data = list(studies(kind))
    w,pairs,support = train(data)
    shuffled = train(data,shuffle=True)[0]
    controls = dict(fitted=w,first=None,low_fret=[0,-1,0,0,0,1,0,0,0,0,0],
                    static=w,shuffled=shuffled)
    checks = {name:score(data,kind,v,name) for name,v in controls.items()}
    overlap = sum(b%12 not in HELD and len(prev)>1 and
                  any(len(c)>1 and set(c)&set(prev) for c in chords)
                  for b,prev,chords,t,x,cost in data)
    held = sum(b%12 in HELD for b,*_ in data)
    return dict(weights=w.tolist(),comparisons=pairs,training=len(data)-held,
                overlapping_chords=overlap,varying_comparisons=support,held=held,checks=checks)


if __name__=='__main__':
    result = dict(features=FEATURES,held_roots=sorted(HELD),supervision='synthetic physical cost')
    for kind in TUNINGS:
        row = result[kind] = fit(kind)
        print(kind,row,flush=True)
        check = row['checks']
        assert all(check['fitted']['regret']<check[key]['regret'] for key in ('static','first'))
    (HERE/'hands.json').write_text(json.dumps(result,indent=2)+'\n')
