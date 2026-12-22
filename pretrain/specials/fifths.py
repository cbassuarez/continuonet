"""DCML editorial marks over degree five. The written third is never a target."""
from functools import lru_cache
from pathlib import Path
import math
import json


def features(approach, first, second, beat, meter, sixth):
    return [1., min(2., max(-3., math.log2(second))),
            min(2., max(-2., math.log2(second / first))), float(beat == 0),
            float(second >= meter/2), float(sixth), float(approach == 0),
            float(approach == -1), float(approach == 1), float(approach == -2),
            float(approach == 2), float(approach in (-7, 5)), float(approach in (-5, 7))]


@lru_cache(1)
def load():
    return json.loads(Path(__file__).with_name('fifths.json').read_text())


def predict(x, model=None):
    heads = model or load()
    z = [0., *(sum(a*b for a, b in zip(w, x, strict=True)) for w in heads['weights'])]
    p = [math.exp(v - max(z)) for v in z]
    return dict(zip(('other', 'HC', 'authentic'), [v/sum(p) for v in p], strict=True))
