"""One release and recontact of the upper course inside a supported double stop.

The conditional fit ranks possible positions inside one written window. The
offer rate, choice of window and length of time off the string are separate
performance decisions. All times are absolute seconds within this reading.
"""
from functools import lru_cache
import json
from math import exp
from pathlib import Path
from random import Random

from inside_phase import NAMES, score

# Local length in sixteenths. The entire bar is too long for the 6/8 fit.
LENGTH = {'4/4': 8, '2/2': 8, '3/4': 12, '6/4': 12, '6/8': 6, '12/8': 6}
CONTACT = .200
REST = .205
MAX_REST = .360
EPS = 1e-9  # Absolute-time arithmetic must survive a continuation clock reset.


@lru_cache(None)
def model():
    data = json.loads(Path(__file__).with_name('inside_weights.json').read_text())
    if tuple(data['names']) != NAMES or len(data['weights']) != len(NAMES):
        raise ValueError('Unexpected timing coefficients')
    support = {(r['meter'], r['start'], r['length']) for r in data['windows']
               if r['occupied'] and r['returns']}
    return data['weights'], support


def offer(quarters, seconds, amount, style):
    if quarters < 3 or seconds+EPS < 2.4 or not 0 < amount <= 1:
        return 0.
    written = min(1., quarters/6.)
    elapsed = min(1., seconds/5.)
    return amount * written * elapsed * (.25 if style == 'sicilienne' else 1.)


def windows(slot, meter):
    """Yield only complete local windows at observed phases of the measure."""
    length = LENGTH.get(meter)
    if not length:
        return
    units = slot.d * 4
    beat = slot.beat * 4
    if abs(units-round(units)) > 1e-6 or abs(beat-round(beat)) > 1e-6:
        return
    n, d = map(int, meter.split('/'))
    width = n * 16 // d
    _, support = model()
    for at in range(-round(beat) % length, round(units)-length+1, length):
        phase = (round(beat)+at) % width
        if (meter, phase, length) in support:
            yield at, phase, length


def candidates(group, info, slot, meter, start, span, source):
    # Begin with a real double stop. Only its upper course can go away.
    low, high = info['contacts']
    if low['course'] != high['course']+1:
        return
    unit = span/(slot.d*4)
    # The next onset belongs to the score. Moving the bow away from the
    # upper course is a physical gesture, not another scored attack. Avoid
    # losing all slow notes when a sixteenth exceeds a useful release.
    gap = min(MAX_REST, max(REST, unit))
    weights, _ = model()
    for at, phase, length in windows(slot, meter):
        choices = []
        for offset in range(1, length):
            distance = at+offset
            # Keep the final quarter for the existing ornament and departure.
            if distance > slot.d*4-4:
                continue
            back = start + distance*unit
            leave = back - gap
            # Establish the double stop before thinning it. A lift in the
            # attack transient can sound like a second attempt at the note.
            if leave+EPS < info['strokes'][0]['on']+.20*span:
                continue
            for j, (key, on, off, tag) in enumerate(group):
                if ((tag >> 1) & 7) != high['course'] or tag & 64 or key%12 not in slot.pcs:
                    continue
                if on+CONTACT > leave+EPS or back+CONTACT > off+EPS:
                    continue
                # Both courses have to be under the bow on the same stroke
                # before and after the gap, including a shorter stopped bass.
                if not any(((flag>>1)&7) == low['course'] and (flag&1)==(tag&1)
                           and a+CONTACT <= leave+EPS and b+EPS >= back+CONTACT
                           for _, a, b, flag in group):
                    continue
                if not any(s['on']+CONTACT <= leave+EPS and back+CONTACT <= s['off']+EPS
                           and (s['direction'] < 0) == bool(tag&1) for s in info['strokes']):
                    continue
                # An ornamental neighbour or a pitch released by this time
                # cannot license returning to a different interval.
                if not any(m%12 == key%12 and a <= back+EPS and b+EPS >= back+.030
                           for m, a, b, _ in source):
                    continue
                z = score(weights, length, phase, meter, offset)
                choices.append((1/(1+exp(-z)), j, offset, leave, back))
                break
        if choices:
            yield at, phase, length, choices


def refine(group, info, after, *, slot, meter, start, span, source, amount, style, seed, event):
    plain = group, info, after
    if (len(info['contacts']) != 2 or info['slur'] or slot.part or meter not in LENGTH
            or slot.text not in ('_', '53', '6', '63')):
        return plain
    chance = offer(slot.d, span, amount, style)
    rng = Random(f'inside/{seed}/{event}')
    if rng.random() >= chance:
        return plain
    cells = list(candidates(group, info, slot, meter, start, span, source))
    if not cells:
        return plain
    at, phase, length, choices = rng.choice(cells)
    mass = [x[0] for x in choices]
    w, j, offset, leave, back = rng.choices(choices, weights=mass)[0]
    key, on, off, tag = group[j]
    # Split only an existing contact, keeping its original start and release,
    # adjacent course, dynamic layer, bow travel and outgoing hand.
    changed = group[:j]+[[key,on,leave,tag],[key,back,off,tag|64]]+group[j+1:]
    receipt = dict(leave=leave, back=back, key=key, offer=chance, at=at,
                   phase=phase, length=length, offset=offset, choices=len(mass),
                   probability=w/sum(mass))
    return changed, dict(info, interior=receipt), after
