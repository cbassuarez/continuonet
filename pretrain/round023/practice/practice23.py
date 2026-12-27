"""Written opportunities only. The caller keeps the existing amount and light mask."""
from functools import lru_cache
import json
from math import isfinite, log2
from pathlib import Path

FEATURES = ('log_quarters', 'downbeat', 'pulse', 'marked', 'step', 'root_motion')


def meter_units(meter):
    if isinstance(meter, str) and '/' in meter:
        n, d = map(int, meter.split('/'))
        if min(n, d) <= 0:
            raise ValueError('Expected a positive meter')
        return n * 4.0 / d, 4.0 / d
    bar = float(meter)
    if not isfinite(bar) or bar <= 0:
        raise ValueError('Expected a positive bar duration')
    return bar, 1.


def features(duration, beat, meter, marked, motion):
    bar, unit = meter_units(meter)
    if not isfinite(duration) or duration <= 0 or not isfinite(beat):
        raise ValueError('Expected a positive written duration and finite beat')
    def multiple(q):
        return abs(beat / q - round(beat / q)) < 1e-7
    return (max(-3., min(3., log2(duration))), multiple(bar), multiple(unit),
            bool(marked), motion in (-2, -1, 1, 2), motion in (5, -7))


def describe(slots, meter):
    """Expand before calling. Split harmonies use their own written slot lengths."""
    for i, s in enumerate(slots):
        following = slots[i + 1] if i + 1 < len(slots) else None
        motion = following['b'] - s['b'] if following is not None else None
        beat = s['beat'] if 'beat' in s else s['t']
        marked = s.get('text', '_') not in ('_', '0', '')
        yield features(s['d'], beat, meter, marked, motion)


@lru_cache(maxsize=1)
def _coefficients():
    model = json.loads(Path(__file__).with_suffix('.json').read_text(encoding='utf8'))
    coeffs = tuple(model['weights'])
    if (tuple(model['features']) != FEATURES or len(coeffs) != len(FEATURES)
            or not all(map(isfinite, coeffs))):
        raise ValueError('Unexpected practice23 weights')
    return coeffs


def predict(slots, meter, bpm):
    """Return relative logits in slot order. No performed state or sampling.

    bpm is common to a phrase and cancels in the unbounded log-duration
    contrast. Clip extreme written values in score units before ranking.
    """
    w = _coefficients()
    return [sum(a * b for a, b in zip(w, x)) for x in describe(slots, meter)]
