"""R022 inter-grip inference. NumPy + packaged weights only. Time arguments use integer µs."""
from bisect import bisect_right
from functools import lru_cache
from pathlib import Path
import json
import math
import numpy as np

CLASSES = ('near', 'thin', 'breath', 'full')
OBSERVE = 120_000
EARLY = 75_000
MIN_GAP, MAX_GAP = 45_000, 250_000
TRAVEL = 5
SCORE = ('bass', 'change', 'leap', 'same', 'halfstep', 'from_duration', 'to_duration',
         'from_accent', 'to_accent', 'shared_pcs', 'to_pcs', 'seconds_per_quarter',
         'time_available')
GRIP = ('midpoint', 'extreme', 'low', 'width', 'size', 'relative', 'number_retained',
        'nearest_tone', 'spread_x_shared')
FEEDBACK = ('known', 'shift', 'distance', 'silence', 'handsize', 'width', 'accent', *CLASSES)
FEATURES = {
    'score': SCORE,
    'current': SCORE + GRIP,
    'recent': SCORE + GRIP + tuple(f'{x}@-{delay}' for delay in (1, 2) for x in FEEDBACK),
}
FEATURES['long'] = FEATURES['recent']
ARMS = ('score', 'current', 'recent', 'long', 'back8', 'permuted')


def midpoint(grip):
    return (grip[0] + grip[-1]) * .5


def posture(bass, at, contacts):
    if at is None:
        return ()
    cut = at + OBSERVE
    keys = tuple(sorted(m for m, a, b in contacts if a <= cut < b and m > bass))
    if not keys or len(keys) > 5 or len(set(keys)) != len(keys) or keys[-1] - keys[0] > 16:
        return ()
    return keys


def classify(before, after, gap_us):
    """Given two nonempty postures, classify one visible action. Long rests are outside support."""
    if not before or not after or gap_us > MAX_GAP:
        return None
    if abs(midpoint(after) - midpoint(before)) < TRAVEL:
        return 'near'
    if gap_us >= MIN_GAP:
        return 'breath'
    return 'thin' if len(after) < 3 else 'full'


def observe(left, right, a, b, contacts):
    """Assess completed joins only. contacts = non-bass (MIDI, on_us, off_us) triples."""
    if a is None or b is None:
        return None, 'missing_anchor'
    if not 240_000 <= b - a <= 4_000_000:
        return None, 'time'
    if not left['connected']:
        return None, 'score_break'
    before, after = posture(left['b'], a, contacts), posture(right['b'], b, contacts)
    if not before or not after:
        return None, 'ambiguous_grip'
    start = min((x for m, x, y in contacts if b - EARLY <= x <= b + OBSERVE
                 and m > right['b']), default=None)
    gap = 0
    if start is not None:
        # Old keys that still sound at the first new entrance rule out a complete breath.
        off = max(y for m, x, y in contacts if x < start and m > left['b'])
        gap = max(0, start - off)
    choice = classify(before, after, gap)
    if choice is None:
        return None, 'rest'
    shift = midpoint(after) - midpoint(before)
    return dict(choice=choice, before=before, after=after, distance=abs(shift), shift=shift,
                gap_ms=gap / 1000, accent=bool(right['accent'])), None


def feedback(row):
    if row is None:
        return [0.] * len(FEEDBACK)
    after = row['after']
    return [1., row['shift']/6, row['distance']/6, row['gap_ms']/100, len(after)/3,
            (after[-1]-after[0])/8, float(row['accent']),
            *[float(row['choice'] == kind) for kind in CLASSES]]


def local(left, right, before, pace):
    """Fixed written context and physically available contacts. No target clock or attack."""
    delta = right['b'] - left['b']
    pcs = set(right['pcs'])
    shared = len(set(left['pcs']) & pcs)
    score = [left['b'], delta, abs(delta), delta == 0, abs(delta) == 1,
             math.log2(left['d']), math.log2(right['d']), left['accent'], right['accent'],
             shared, len(pcs), pace, pace*left['d']]
    width = before[-1] - before[0]
    middle = midpoint(before)
    closest = min(abs((key - pitch + 6) % 12 - 6) for key in before for pitch in pcs)
    return score + [middle, abs(middle-69), before[0], width, len(before), middle-right['b'],
                    sum(k % 12 in pcs for k in before), closest, width*shared]


def sequence(score, anchors, contacts, *, stop_before=None):
    """Form causal decision rows. stop_before=i yields the proposal for i without seeing i's outcome."""
    previous, paces = [], []
    for i in range(1, len(score)):
        a = anchors[i-1]
        left, right = score[i-1:i+1]
        if i > 1 and a is not None and anchors[i-2] is not None and score[i-2]['connected']:
            elapsed = (a - anchors[i-2]) / 1e6
            if .24 <= elapsed <= 4:
                paces.append(elapsed / score[i-2]['d'])
        # Last two realized intervals only. Initial estimate of 80 quarter notes per minute.
        pace = sum(paces[-2:])/min(2, len(paces)) if paces else .75
        before = posture(left['b'], a, contacts)
        x = None
        if before and left['connected']:
            x = local(left, right, before, pace)
            for delay in (1, 2):
                x.extend(previous[-delay] if len(previous) >= delay else feedback(None))
        older = previous[-3] if len(previous) >= 3 else feedback(None)
        if i == stop_before:
            yield i, x, older, None, 'open'
            return
        actual, why = observe(left, right, a, anchors[i], contacts)
        previous.append(feedback(actual))
        yield i, x, older, actual, why


def from_player(p, *, stop_before=None):
    """R021 tick quantization. Use only the written part of structure and the observed past."""
    bass = p['bass']
    limit = len(bass) if stop_before is None else stop_before + 1
    if not 2 <= limit <= len(bass):
        if stop_before is not None:
            raise IndexError(stop_before)
        return
    structure = {f['event']: f for f in p['structure'] if f['part'] == 0}
    score = []
    for i, (m, t, d, *_) in enumerate(bass[:limit]):
        f = structure[i]
        if int(f['b']) != m or not f['pcs']:
            raise ValueError('Malformed bass structure')
        connected = i+1 == limit or abs(t + d - bass[i+1][1]) < 1.e-6
        score.append(dict(b=m, d=d, accent=abs(f['beat']) < 1.e-6,
                          pcs=f['pcs'], connected=connected))
    points = [round(n[1]*960) for n in bass[:limit if stop_before is None else stop_before]]
    mpb = [q['mpb'] for q in p['trajectory'][:len(points)]]
    if len(mpb) != len(points):
        raise ValueError('Missing executed tempo')
    # Numerators are microseconds * ticks-per-quarter.
    elapsed = [0]
    for j in range(1, len(points)):
        elapsed.append(elapsed[-1] + (points[j] - points[j-1]) * mpb[j-1])

    def clock(q):
        tick = round(q*960)
        k = max(0, bisect_right(points, tick) - 1)
        return round((elapsed[k] + (tick - points[k]) * mpb[k])/960)

    anchors = [round(n/960) for n in elapsed]
    contacts = []
    for n in p['actions']:
        if n['hand'] != 'R' or n['bass']:
            continue
        a = clock(n['on'])
        if stop_before is not None and a > anchors[-1] + OBSERVE:
            continue
        b = clock(n['end'])
        if b > a:
            contacts.append((int(n['m']), a, b))
    yield from sequence(score, anchors, contacts, stop_before=stop_before)


def forward(weights, x, older, hidden):
    """A single recurrent step, including elapsed positions with no scoreable target."""
    if 'E' in weights:
        retain = 1./(1. + np.exp(-weights['decay']))
        hidden = retain * hidden + (1.-retain) * np.tanh(np.asarray(older) @ weights['E'])
    if x is None:
        return None, hidden
    features = np.asarray(x[:len(weights['mean'])], float)
    z = np.clip((features-weights['mean']) / weights['scale'], -4, 4)
    logits = z @ weights['W'] + weights['b']
    if 'E' in weights:
        logits += hidden @ weights['V']
    scores = np.exp(logits - logits.max())
    return dict(zip(CLASSES, (scores / scores.sum()).tolist())), hidden


@lru_cache(maxsize=16)
def load(model='long', quantized=True):
    """Read inference tensors only. Calibrations and nonlinearities run in floating point."""
    if model not in ARMS:
        raise ValueError(model)
    path = Path(__file__).resolve().parent / 'weights' / (model + ('.int8.npz' if quantized else '.npz'))
    with np.load(path, allow_pickle=False) as data:
        if data['classes'].tolist() != list(CLASSES):
            raise ValueError('Class order changed')
        w = {k: data[k].astype(float) for k in data.files if k not in ('classes','features') and not k.startswith('q_')}
        for k in data.files:
            if k.startswith('q_'):
                w[k[2:]] *= data[k]
        if data['features'].tolist() != list(FEATURES[model if model in FEATURES else 'long']):
            raise ValueError('Feature order changed')
    for a in w.values():
        a.setflags(write=False)
    return w


def replay(p, model, quantized, *, stop_before=None, mask=()):
    weights = load(model, quantized)
    h = 0.
    for i, x, older, actual, _ in from_player(p, stop_before=stop_before):
        if i - 3 in mask:
            older = feedback(None)
        probs, h = forward(weights, x, older, h)
        if i == stop_before:
            yield probs
        elif actual is not None:
            yield dict(i=i, probs=probs, p=probs[actual['choice']], **actual)


def trace(p, model='long', quantized=True, *, mask=()):
    """One diagnostic per supported join. Mask hides only older history, indexed by target event."""
    return list(replay(p, model, quantized, mask=mask))


def predict(p, i, model='long', quantized=True, *, mask=()):
    """Return P(strategy) before seeing event i or None if the outgoing hand is unavailable."""
    return list(replay(p, model, quantized, stop_before=i, mask=mask))[-1]
