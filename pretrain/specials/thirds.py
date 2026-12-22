"""Estimate an encoded major/minor choice, never infer function from a missing third."""
from functools import lru_cache
from pathlib import Path
import json
import math


def features(minor, approach, first, second, meter, beat, sixth, following):
    return [1., float(minor), float(approach==-1), float(approach==-2),
            float(approach in (-7,5)), float(approach in (1,2)), float(sixth),
            float(beat==0), min(2., max(-2., math.log2(second/first))),
            min(2., second*2/meter), float(following in (-7,5)), float(following is None),
            float(following in (-2,-1)), float(following in (1,2))]


@lru_cache(1)
def load():
    return json.loads(Path(__file__).with_name('thirds.json').read_text())


def probability(x, weights=None):
    if weights is None:
        weights = load()['coefficients']
    return 1 / (1+math.exp(-sum(k*v for k,v in zip(x, weights, strict=True))))
