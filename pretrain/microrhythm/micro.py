"""MR01 timing inference. No data or training workspace required."""
import json
import math
from pathlib import Path

import numpy as np


def read(path=None):
    path = Path(path) if path else Path(__file__).with_name('timing.json')
    data = json.loads(path.read_text())
    if data['version'] != 'MR01':
        raise ValueError('Expected MR01 timing parameters')
    return data


def smaller_features(keys, position):
    a,b = np.diff(keys[:3])
    return np.array([1., position == 0, position % 1 == 0,
                     np.sign(a), abs(a) == 1, a*b > 0, abs(b) > 2])


def split(model, width, position, bpm, keys, *, unequal=True):
    """Fraction of the pair before attack two. Width in quarter notes."""
    if width == .5:
        raw = .5 + float(smaller_features(keys, position) @ model['small'])
        return float(np.clip(raw, .5 if unequal else .33, .71))
    if width != 1:
        raise ValueError('Expected two croches or two semiquavers')
    g = model['gavotte']
    ratio = np.interp(bpm/2, [40,60,80], g['tempo']) + g['beat'][round(position) % 4]
    return float(ratio/(1+ratio))


def pivot(keys):
    """Index of first changed neighbor. Reject scalewise motion and double taps."""
    if len(keys)<3 or keys[0] != keys[2] or any(abs(b-a) not in (1,2)
                                               for a,b in zip(keys,keys[1:])):
        return -1
    moves = [j for j in range(2,len(keys)) if keys[j-2] != keys[j]]
    if not moves:
        return None
    if len(moves)==1 and moves[0]+1 < len(keys):
        j = moves[0]
        if (keys[j]-keys[j-1])*(keys[j-2]-keys[j-1]) < 0:
            return j
    return -1


def design(keys, mode='full'):
    n = len(keys)-1
    x = np.arange(n)
    t = x/(n-1)
    if mode == 'ramp':
        return (t-.5)[:,None]
    up = int(keys[1]>keys[0])
    base = np.column_stack([x==0, x==1, x==2, x==n-1, x==n-2, t,
                            t*(1-t)*4, x%2, (x%2)*t])
    X = np.column_stack([base, base*math.log(n/4), base*up, base*(n%2)])
    if mode == 'full':
        k = pivot(keys)
        delta = x - (k-1) if k is not None else np.full(n,-100)
        X = np.column_stack([X, base*(k is not None), delta>=0,
                             *(delta==h for h in range(-2,4)),
                             (delta>=0)*(delta%2), np.diff(keys)>0, np.abs(np.diff(keys))==1])
    return X-X.mean(0)


def logshape(gaps):
    z = np.log(gaps)
    return z-z.mean()


def shape(model, keys, rng=None):
    """Return relative log gaps. The mean predictor has no sampling noise."""
    k = pivot(keys)
    if k == -1:
        raise ValueError('Expected a return or a neighboring-key figure')
    n = len(keys)-1
    if n == 2:
        z = model['return'][int(keys[1]>keys[0])]
        return np.array([z, -z])
    y = design(keys) @ model['curve']
    if rng is not None:
        # A single training residual per phrase, with source-balanced pools.
        # Do not stretch a four-attack return into a long shake.
        pool = model['shapes'].get(f'{n}-{int(k is not None)}')
        if pool:
            v = pool[int(rng.integers(len(pool)))]
            y += .65*np.clip(v,-.85,.85)
    return y-y.mean()


def redistribute(model, keys, old, rng, high=.217):
    """Fit one planned span without moving either endpoint or relaxing the action."""
    total = sum(old)
    n = len(old)
    if (pivot(keys)==-1 or len(keys)!=n+1 or min(old)<.083 or
        total<=.084*n or total>=high*n or (n==2 and 'return' not in model)):
        return list(old)
    curve = np.exp(shape(model, keys, rng))
    lo,hi = 0., high/curve.min()
    for _ in range(40):
        m = (lo+hi)/2
        vals = np.clip(m*curve, .084, high)
        if vals.sum()<total:
            lo = m
        else:
            hi = m
    if (vals <= .084001).sum() > n/2:
        return list(old)
    assert abs(sum(vals)-total)<1e-8
    return vals.tolist()
