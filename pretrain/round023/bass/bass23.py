"""Score and committed-history bass release diagnostic. Standard library only."""
from bisect import bisect_right
from functools import lru_cache
import json
from math import exp, isfinite, log, log2
from pathlib import Path

EDGES = (0., .25, .5, .7, .8, .9, .975, 1.)
FEATURES = ('log_quarters', 'downbeat', 'pulse', 'motion', 'distance', 'repeat', 'leap') + tuple(
    f'{name}_{i}' for i in range(1, 5) for name in ('gate', 'short', 'present'))
WIDTH = dict(pooled=0, span=1, beat=3, pitch=7, recent=10, two=13, four=19, shuffled=19)


def _fraction(v):
    if not isfinite(v) or v < 0:
        raise ValueError('Expected a nonnegative finite fraction')
    return min(1., float(v))


def classify(gate):
    """Clamp overlap to full coverage. Internal edges belong to the upper bin."""
    return min(len(EDGES) - 2, bisect_right(EDGES, _fraction(gate)) - 1)


def phase(beat, meter):
    if isinstance(meter, str) and '/' in meter:
        n, d = map(int, meter.split('/'))
        if n <= 0 or d <= 0:
            raise ValueError('Expected a positive signature')
        bar, unit = 4. * n / d, 4. / d
    else:
        bar, unit = float(meter), 1.
    if not isfinite(beat) or not isfinite(bar) or bar <= 0:
        raise ValueError('Expected a finite offset and a positive bar duration')
    def on(x):
        return int(abs(beat / x - round(beat / x)) <= 1.e-7)
    return on(bar), on(unit)


def features(written, beat, meter, bass, next_bass, history=()):
    if not isfinite(written) or written <= 0:
        raise ValueError('Expected a positive written duration in quarters')
    if any(v is None or v != int(v) or not 0 <= v <= 127 for v in (bass, next_bass)):
        raise ValueError('Expected two contiguous written MIDI pitches')
    motion = int(next_bass - bass)
    down, pulse = phase(beat, meter)
    x = [max(-3., min(3., log2(written))), down, pulse,
         max(-1., min(1., motion / 12.)), min(1., abs(motion) / 12.),
         int(motion == 0), int(abs(motion) > 5)]
    for v in reversed(tuple(history)[-4:]):
        gate = _fraction(v)
        x.extend([gate - .5, int(gate < .25), 1])
    x.extend([0] * (len(FEATURES) - len(x)))
    return x


def support_keys(written, down, pulse, motion):
    d = format(float(written), '.12g')
    phase_key = f'{d}/{down}/{pulse}'
    return dict(duration=d, duration_phase=phase_key, interval=str(int(motion)),
                exact=f'{phase_key}/{int(motion)}')


@lru_cache(maxsize=1)
def model():
    package = json.loads(Path(__file__).with_suffix('.json').read_text(encoding='utf8'))
    if tuple(package['edges']) != EDGES or tuple(package['features']) != FEATURES:
        raise ValueError('Unexpected bass23 model format')
    return package


def predict(written, beat, meter, bass, next_bass, history=(), *, arm='selected'):
    """Supply completed prior fractions, oldest to newest, clearing at each gap.

    written is the complete current bass duration in quarters, even if its
    figures change. Use the first slot's beat. Skip unanchored terminal notes.
    """
    package = model()
    if arm == 'selected':
        arm = package['selected']
    if arm not in WIDTH:
        raise ValueError('Unknown bass23 predictor')
    raw = features(written, beat, meter, bass, next_bass, history)
    x = [1.] + [(v - m) / s for v, m, s in zip(raw, package['center'], package['scale'])]
    logits = [sum(y * w for y, w in zip(x, col, strict=True))
              for col in package['weights'][arm]]
    high = max(logits)
    mass = [exp(v - high) for v in logits]
    total = sum(mass)
    p = [v / total for v in mass]
    mean = sum(a * b for a, b in zip(p, package['representatives'], strict=True))
    cdf = 0.
    for j, value in enumerate(p):
        cdf += value
        if cdf >= .5:
            break
    motion = next_bass - bass
    keys = support_keys(written, raw[1], raw[2], motion)
    support = {k: package['counts'][k].get(key, 0) for k, key in keys.items()}
    support['history_length'] = sum(raw[9::3])
    for k, value in [('duration', written), ('interval', motion), ('bass', bass)]:
        lo, hi = package['bounds'][k]
        support[k + '_in_range'] = bool(lo <= value <= hi)
    return dict(arm=arm, probabilities=p, edges=list(EDGES), median_bin=j, mean=mean,
                support=support, passed=package['passed'].get(arm, False))


def evaluate(gate, prediction):
    k = classify(gate)
    p = prediction['probabilities']
    return dict(bin=k, prob=p[k], nll=-log(p[k]), cdf_lo=sum(p[:k]), cdf_hi=sum(p[:k+1]))
