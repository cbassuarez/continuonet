"""Written and planned time in separate coordinates. No knowledge of the played release."""
import math


def pulse(meter):
    if '/' not in str(meter):
        return 1.0
    n, d = map(int, meter.split('/'))
    return (12 if n >= 6 and n % 3 == 0 else 4) / d


def features(d, seconds, beat, meter):
    # A change from 120 to 240 ms buys more scope than a change from 2 to 4 s.
    return [1., float(beat == 0), float(abs(beat / pulse(meter) - round(beat / pulse(meter))) < 1e-6),
            max(-3., min(3., math.log2(d))), math.log2(min(2., seconds) + .15)]


def logits(weights, slots, meter, bpm):
    return [sum(w*x for w, x in zip(weights, features(s['d'], s['d']*60/bpm, s['beat'], meter), strict=True))
            for s in slots]
