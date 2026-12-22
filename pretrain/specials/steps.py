"""Written intervals in one part across a bass movement. Inference needs only JSON."""
from functools import lru_cache
from pathlib import Path
import json
import math

HERE = Path(__file__).resolve().parent
INTERVALS = (-7, -5, -2, -1, 1, 2, 5, 7)
ORDER = ('direction', 'interval', 'rhythm', 'register')


def label(delta):
    return min(6, max(-6, delta)) + 6


def contexts(lo, hi, pitch, first, second):
    step = hi - lo
    # All four levels use just the proposed starting pitch and the written bass.
    a = str(step)
    b = f'{a}/{(pitch - lo) % 12}'
    rhythm = (first >= 1) + (first >= 2) + (first >= 4)
    arrival = int(second > first * 1.25) - int(second < first * .8)
    c = f'{b}/{rhythm},{arrival}'
    return a, b, c, f'{c}/{min(2, (pitch - lo) // 12)}'


@lru_cache(1)
def weights():
    return json.loads((HERE / 'steps.json').read_text())


def distribution(keys, model, level=None):
    level = level or model['selected']
    for key in reversed(keys[:ORDER.index(level) + 1]):
        if key in model['table']:
            return model['table'][key]
    raise ValueError('Unsupported bass movement')


def cost(a, b, u, v, level):
    """Bounded information beyond an ordinary move of the same bass size."""
    if level == 'rules' or b.b - a.b not in INTERVALS:
        return 0.
    model = weights()
    extra = 0.
    for x, y in dict.fromkeys(zip(u, v)):
        keys = contexts(a.b, b.b, x, a.d, b.d)
        z = label(y - x)
        prior = distribution(keys, model, 'direction')[z]
        post = distribution(keys, model, level if level != 'learned' else None)[z]
        extra += min(2., max(-2., math.log(prior / post)))
    return .54 * extra
