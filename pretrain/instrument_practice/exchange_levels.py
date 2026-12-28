"""Room energy from the mounted harpsichord. All internal times in ms."""
from bisect import bisect_left
from functools import lru_cache
import json
from math import exp
from pathlib import Path

REFERENCE = (375, 750, 1500, 3000, 5000)
TAIL = 700
STEP = 25


@lru_cache(maxsize=1)
def calibration():
    return json.loads(Path(__file__).with_suffix('.json').read_bytes())


def sample(seq, x):
    # Stored in centidecibels. Clamp to first or last full observation.
    x = min(len(seq)-1, max(0., x / STEP))
    i = int(x)
    return (seq[i] + (x-i)*(seq[min(i+1,len(seq)-1)]-seq[i])) / 100


def held(key, ms):
    return sample(key['down'], ms-50)


def release(key, ms, dt, lo, hi):
    """Reference interpolations and dimensionless residual predictors.

    The sustain curvature measures how much louder or softer the key is at
    the proposed lift than predicted by its two calibrated neighbours.
    Room and key-off sound can outlast it. Fade its influence with time.
    """
    w = (ms-lo)/(hi-lo)
    left = sample(key[str(lo)],dt)
    right = sample(key[str(hi)],dt)
    baseline = left + w*(right-left)
    down = held(key,ms)
    bend = (down - (1-w)*held(key,lo) - w*held(key,hi))/10
    level = (down+50)/20
    width = (right-left)/20
    tail = (baseline-down)/20
    early, slow = exp(-dt/120), exp(-dt/400)
    features = (1., early, slow, level, width, tail, bend, bend*early, bend*slow,
                bend*level, bend*tail, level*early, width*early, tail*early)
    return baseline, (1-w)*10**(left/10)+w*10**(right/10), features


def predict(key, ms, dt, beta):
    ms = min(REFERENCE[-1], max(REFERENCE[0], ms))
    j = bisect_left(REFERENCE, ms)
    if ms == REFERENCE[j]:
        return sample(key[str(int(ms))],dt)
    lo, hi = REFERENCE[j-1:j+1]
    linear, _, features = release(key, ms, dt, lo, hi)
    if beta:
        # Approach each exact calibration continuously.
        confidence = min(1., 4*min(ms-lo,hi-ms)/(hi-lo))
        linear += confidence*sum(x*y for x,y in zip(beta,features,strict=True))
    return max(-80., min(0.,linear))


def power(m, age, duration):
    if age < 0 or age > duration + .700 or age > 5.700:
        return 0.
    model = calibration()
    key = model['keys'][str(m)]
    level = (held(key,age*1000) if age < duration else
             predict(key,duration*1000,(age-duration)*1000,model['beta']))
    return 10**(level/10)
