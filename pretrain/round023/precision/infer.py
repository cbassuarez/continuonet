"""Single-example inference for the quantized bass diagnostic. No NumPy required."""
from functools import lru_cache
from math import exp
import json
from pathlib import Path


@lru_cache(maxsize=1)
def parameters():
    return json.loads(Path(__file__).with_name('q8.json').read_bytes())


def probabilities(features):
    """Use bass23.features on the score and up to four completed bass releases."""
    model=parameters()
    raw=[1.]+[(v-m)/s for v,m,s in zip(features,model['center'],model['scale'],strict=True)]
    scale=max(map(abs,raw))/127
    x=[round(v/scale) for v in raw]
    logits=[]
    for q,factor in zip(model['weights'],model['scales'],strict=True):
        accumulator=sum(a*b for a,b in zip(x,q,strict=True))
        logits.append(accumulator*(scale*factor))
    masses=[exp(v-max(logits)) for v in logits]
    z=sum(masses)
    return [v/z for v in masses]
