"""A measured four-attack figure. Choose rotations by preceding hand and written cell."""
import json
from pathlib import Path
from functools import lru_cache
import numpy as np

@lru_cache(1)
def law():
    return json.loads(Path(__file__).with_name('rhythm54.json').read_bytes())

def cycle(keys,previous,seed,j):
    model=law()
    prior=previous['ranks'][-4:] if previous else ''
    last=previous['pitches'][-1] if previous else None
    # The retained contour is exposed to a different chord and must still
    # allow the last finger time to return. Do not restart at the low key.
    shapes=['0121','1012','1210','2101']
    weights=[model['contour'][k] for k in shapes]
    norm=sum(weights)
    copy=model['copy'] if prior in shapes else 0.
    probs=[(1-copy)*w/norm+copy*(s==prior) for s,w in zip(shapes,weights)]
    actual=[p if keys[int(k[0])]!=last else 0. for p,k in zip(probs,shapes)]
    need=sum(actual)
    draw=float(np.random.default_rng([seed,j,54119]).random())
    mass=draw*need
    for k,p in zip(shapes,actual):
        mass-=p
        if mass<0:
            return tuple(keys[int(r)] for r in k),dict(shape=k,previous=prior,draw=draw,
                    conditional=[v/need for v in actual],support=shapes)
    raise ValueError('Unsupported rolling contour')
