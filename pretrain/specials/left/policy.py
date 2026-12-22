"""Written sign estimates. No generated notes, release times or playing advice here."""
from functools import lru_cache
import json
import math
from pathlib import Path

CLASSES = ("plain", "mordent", "trill", "grace", "other")
WEIGHTS = Path(__file__).with_name("weights.json")


def features(bass, duration, beat, meter, prev=None, nxt=None, prev_d=None, next_d=None):
    if (not (0 <= bass <= 127 and 0 <= beat < meter and duration > 0)
            or not all(math.isfinite(x) for x in (duration, beat, meter))
            or any(k is not None and not 0 <= k <= 127 for k in (prev, nxt))
            or any(d is not None and (not math.isfinite(d) or d <= 0) for d in (prev_d, next_d))):
        raise ValueError("Expected MIDI pitches, positive values and a zero-based bar offset")
    down = beat < 1e-7
    pulse = abs(beat-round(beat)) < 1e-7
    reg = max(-1.5, min(1.5, (bass-48)/12))
    value = max(-3, min(2, math.log2(duration)))
    x = dict(bias=1., register=reg, low=bass < 43, high=bass >= 55,
             value=value, short=duration < .5, sustained=duration >= 1, dotted=duration in (.375, .75, 1.5, 3),
             down=down, pulse=pulse, triple=meter in (3, 6), before_bar=abs(beat+duration-meter) < 1e-7)
    for side, k, d in (("before", prev, prev_d), ("after", nxt, next_d)):
        ratio = math.log2(duration/d) if k is not None and d is not None else 0.
        x[side+"_missing"] = k is None
        x[side+"_value"] = max(-2, min(2, ratio))
        x[side+"_same"] = ratio == 0 and k is not None
    a = bass-prev if prev is not None else None
    b = nxt-bass if nxt is not None else None
    for side, delta in (("in", a), ("out", b)):
        x[side+"_repeat"] = delta == 0
        x[side+"_leap"] = delta is not None and abs(delta) >= 5
        for s, n in ((1, "up"), (-1, "down")):
            signed = s*delta if delta is not None else None
            for group, intervals in (("half", (1,)), ("step", (1, 2)), ("third", (3, 4)), ("fourth", (5,))):
                x[side+"_"+n+"_"+group] = signed in intervals
    x.update(peak=a is not None and b is not None and a > 0 > b,
             dip=a is not None and b is not None and a < 0 < b,
             passing=a in (-2, -1, 1, 2) and b in (-2, -1, 1, 2) and a*b > 0,
             return_key=prev is not None and prev == nxt != bass)
    return x


@lru_cache(maxsize=3)
def load(path=WEIGHTS):
    model = json.loads(path.read_bytes())
    if model["classes"] != list(CLASSES):
        raise ValueError("Wrong sign inventory")
    return model


def predict(model, x):
    def softmax(weights):
        logits = [0.] + [sum(x[k]*w for k, w in row.items()) for row in weights]
        peak = max(logits)
        exp = [math.exp(v-peak) for v in logits]
        return [v/sum(exp) for v in exp]
    plain, marked = softmax(model["mark"])
    return dict(zip(CLASSES, [plain]+[marked*p for p in softmax(model["family"])], strict=True))


def score(bass, duration, beat, meter, prev=None, nxt=None, prev_d=None, next_d=None):
    """Return sign probabilities using MIDI pitches and written quarters only."""
    x = features(bass, duration, beat, meter, prev, nxt, prev_d, next_d)
    return predict(load(), x)


def clock_score(bass, duration, beat, meter, prev=None, nxt=None, prev_d=None, next_d=None):
    """Keyboard comparison fit. Its stored slopes ignore the two neighbors."""
    x = features(bass, duration, beat, meter, prev, nxt, prev_d, next_d)
    return predict(load(WEIGHTS.with_name("clock.json")), x)


def ensemble_score(bass, duration, beat, meter, prev=None, nxt=None, prev_d=None, next_d=None):
    """Separate Couperin ensemble bass comparison, without keyboard placement labels."""
    x = features(bass, duration, beat, meter, prev, nxt, prev_d, next_d)
    return predict(load(WEIGHTS.with_name("ensemble.json")), x)
