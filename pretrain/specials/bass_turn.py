"""One requested short pincé, or silence. Offline, after the ordinary two-hand reading."""
from functools import lru_cache
from pathlib import Path
from copy import deepcopy
import json

import assess10
import figures
import keyaudit
import poly10
import sonority9
import substitution15
from instrument import render
from left import policy

Q = 960
POLICIES = {'keyboard': policy.score, 'clock': policy.clock_score, 'ensemble': policy.ensemble_score}


@lru_cache(1)
def rhythm():
    row = json.loads(Path(__file__).with_name('returns.json').read_text())['lower']
    first, second, gap1, gap2 = row['timing_ms']
    # The two fingers may not overlap. Preserve enough reset before the return.
    return max(84., first), max(76., second), max(12., gap1), max(12., gap2)


def opportunity(piece, index, slot, policy_fn):
    bass = piece['bass']
    m, t, duration, _ = bass[index]
    before, after = bass[index-1], bass[index+1]
    out = dict(event=index, pitch=m, at=t)
    if m < 48 or not .5 <= duration <= 1.5:
        return out, 'register or written duration'
    if any(abs(n[0]-m) <= 1 for n in (before, after)):
        return out, 'repeated pitch or semitone'
    if any(index in (piece['structure'][c['approach']]['event'], piece['structure'][c['arrival']]['event'])
           for c in piece['cadential']['cadences']):
        return out, 'cadence'
    if slot.role not in ('_', '53', '6') or slot.d != duration:
        return out, 'divided or dissonant figure'
    lower = poly10.scale(slot, m, 1).get(-1)
    if lower is None or lower in (before[0], after[0]) or lower < 47:
        return out, 'unclear auxiliary'
    lo = round(t*Q)
    mpb = piece['trajectory'][index]['mpb']
    ticks = lambda ms: round(ms * 1000 * Q / mpb)
    first, second, gap1, gap2 = rhythm()
    turn = lo + ticks(first)
    back = lo + ticks(first+second)
    notes = [n for n in piece['actions'] if n['event']==index and n['bass']]
    if len(notes)!=1:
        return out, 'missing principal'
    principal, = notes
    end = round(principal['end']*Q)
    if end-back < max(ticks(310), round(.55*(end-lo))):
        return out, 'insufficient return'
    for n in piece['actions']:
        if n is principal:
            continue
        a, b = round(n['on']*Q), round(n['end']*Q)
        if b <= lo or a >= end:
            continue
        if n['hand']=='L':
            return out, 'occupied left hand'
        if a < back+ticks(65) and (n['m']-m < 9 or a >= lo+ticks(58)):
            return out, 'crowding or competing onset'
        if a < back and b > turn and (n['m']-lower)%12 in (1, 11):
            return out, 'chromatic collision'
    probs = policy_fn(m, duration, slot.beat, piece['meter'], before[0], after[0], before[2], after[2])
    out.update(aux=lower, prob=probs, notes=[[lo, turn-ticks(gap1), m],
                                            [turn, back-ticks(gap2), lower], [back, end, m]])
    return out, None


def propose(piece, arm):
    if arm == 'off':
        return piece
    if arm not in POLICIES:
        raise ValueError('Unknown bass policy')
    audit = dict(policy=arm, selected=None, decisions=[])
    if piece['instrument'] == 'harpsichord':
        slots = figures.read(piece['expanded'], piece['sig'], piece['meter'])['slots']
        for s in slots:
            if s.part or s.event in (0, len(piece['bass'])-1):
                continue
            row, reason = opportunity(piece, s.event, s, POLICIES[arm])
            audit['decisions'].append(dict(row, reason=reason))
    choices = [r for r in audit['decisions'] if r['reason'] is None]
    for row in sorted(choices, key=lambda r: -r['prob']['mordent']):
        trial = deepcopy(piece)
        n = next(n for n in trial['actions'] if n['event']==row['event'] and n['bass'])
        n['end'] = row['notes'][0][1]/Q
        for (x, y, key), label in zip(row['notes'][1:], ('lower-pince', 'principal-return')):
            trial['actions'].append(dict(n, on=x/Q, end=y/Q, m=key, bass=0, kind=label))
        trial['actions'].sort(key=lambda n:(n['on'], n['end'], n['m']))
        trial['events'] = [[q['m'],q['on'],q['end']-q['on'],q['bass']] for q in trial['actions']]
        raw = assess10.encode(trial)
        block = keyaudit.decode(raw)
        if not keyaudit.scan(*block)['passed'] or sonority9.analyze(raw, trial)['alerts']:
            row['reason'] = 'mechanical or harmonic veto'
            continue
        solution = substitution15.solve(*block)
        if not solution['passed'] or not substitution15.verify(*block, solution['assignments']):
            row['reason'] = 'continuous fingering veto'
            continue
        trial['fingering']['assignments'] = solution['assignments']
        trial['temperament'] = render.tuning(q['m'] for q in trial['actions'])
        audit['selected'] = row['event']
        return dict(trial, bass_turn=audit)
    return dict(piece, bass_turn=audit)
