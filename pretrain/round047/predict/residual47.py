"""Predict R047 harpsichord mix residual dB from five scheduled quantities."""
from pathlib import Path
from functools import lru_cache
import json,math
INPUTS=('returnMs','gapMs','m','aux','following')
FEATURES=('returnMs','gapMs','m','following','m-aux','abs(following-m)')


def features(returnMs,gapMs,m,aux,following):
    if not all(type(x) in (int,float) and math.isfinite(x) and x>=0 for x in (returnMs,gapMs)) or not returnMs:
        raise ValueError('Expected positive return and nonnegative gap in milliseconds')
    if not all(type(k) is int and 0<=k<=127 for k in (m,aux,following)) or m-aux not in (1,2):
        raise ValueError('Expected MIDI keys with a lower step')
    return (returnMs,gapMs,m,following,m-aux,abs(following-m))


@lru_cache(maxsize=1)
def load():return json.loads(Path(__file__).with_name('residual47.json').read_bytes())


def score(terms,model):
    z=[(x-c)/s for x,c,s in zip(terms,model['center'],model['scale'])]
    return model['intercept']+sum(a*b for a,b in zip(z,model['coef'],strict=True))


def predict(returnMs,gapMs,m,aux,following,*,arm='pitch'):
    """Numeric estimate for the specified renderer only. No decision threshold."""
    x=features(returnMs,gapMs,m,aux,following)
    return score(x,load()['models'][arm])


def inspect(record):
    """Read schedule fields only. Report marginal extrapolation before interpretation."""
    args=[record[k] for k in INPUTS]
    x=features(*args)
    doc=load()
    outside=[k for k,v,(lo,hi) in zip(FEATURES,x,doc['ranges'],strict=True) if not lo<=v<=hi]
    return dict(db={k:score(x,v) for k,v in doc['models'].items()},outside=outside)
