"""R022 ceiling on written-motion transfer. No changes to notes, figures or seeds."""
from functools import lru_cache
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
LABELS = ('direct', 'through', 'turn')
MODES = ('first', 'rules', 'clock', 'learned')
CLOCK = 8


def contour(keys):
    """Classify a complete path, with an initial key and a planned landing."""
    if len(keys) < 2:
        raise ValueError('Missing endpoint')
    if len(keys) == 2:
        return 0
    steps = [v-u for u, v in zip(keys, keys[1:])]
    return 2 if min(steps) < 0 < max(steps) else 1


def features(rows):
    """[bass, arrival bass, source key, planned landing, lengths, meter, arrival beat]."""
    a, b, x, y, d, t, meter, beat = np.asarray(rows, float).T
    if not np.all(np.isfinite(rows)) or np.any(np.minimum(np.minimum(d, t), meter) <= 0):
        raise ValueError('Invalid metrical context')
    phase = 2*np.pi*beat/meter
    delta = y-x
    rel = lambda u: np.eye(12)[u.astype(int) % 12]
    return np.clip(np.column_stack((
        np.log2(d), np.log2(t), np.log2(meter/4), np.log2(d/t),
        beat == 0, np.sin(phase), np.cos(phase), np.abs(beat-np.round(beat)) < 1e-7,
        (x-65)/12, (x-a)/12, (b-a)/5, np.sign(b-a),
        delta/4, np.abs(delta)/4, delta == 0, np.sign(delta),
        np.abs(delta) <= 2, np.sign(b-a) == np.sign(delta),
        rel(x-a), rel(y-b),
    )), -4, 4)


def forward(theta, x):
    w, b, v, c = theta
    h = np.tanh(x @ w + b)
    logits = h @ v + c
    p = np.exp(logits - logits.max(axis=1, keepdims=True))
    return p / p.sum(axis=1, keepdims=True), h


@lru_cache(None)
def weights():
    return json.loads((HERE/'weights.json').read_text())


def unpack(name):
    return [np.asarray(value, float) for value in weights()['models'][name]]


def predict(rows, mode='learned'):
    if mode not in ('clock', 'learned'):
        raise ValueError('Choose clock or learned')
    x = features(rows)
    name = 'clock' if mode == 'clock' else weights()['selected']
    return forward(unpack(name), x[:, :CLOCK] if mode == 'clock' else x)[0]


def requests(landings):
    answer = {}
    for n, q in (landings or {}).items():
        if q not in ('V', 'v', 'pass') or not str(n).isdigit() or int(n) in answer:
            raise ValueError('Use V, v or pass at a distinct zero-based bass event')
        answer[int(n)] = q
    return answer


def target(key, a, b, terminal, forced=None):
    """One physical descending semitone, one downward letter, and a home fifth."""
    if forced == 'pass' or not (terminal or forced) or not isinstance(key, str):
        return None
    if not key.endswith('m') and not forced:
        return None
    home = ('C D EF G A B'.index(key[0]) + key.count('#') - key.count('b')) % 12
    root = (home + 7) % 12
    letters = 'CDEFGAB'
    if (a['b'] - b['b'] != 1 or b['b'] % 12 != root or
            (letters.index(a['bass'][0])-letters.index(b['bass'][0])) % 7 != 1 or
            b['part'] or b['role'] not in ('53', '_') or a['cycle'] != b['cycle']):
        return None
    degrees = {int(k): int(v) for k,v in a['degrees'].items()}
    quality = {int(k): int(v) for k,v in b['degrees'].items()}.get(3)
    if quality is None or degrees.get(6) != (root-2) % 12:
        return None
    degree = {3:'v',4:'V'}.get((quality-root)%12)
    if degree is None:
        return None
    if forced and forced != degree:
        raise ValueError(f"At event {b['event']} the player's third is {degree}, requested {forced}")
    if degrees.get(7) == root and degrees.get(3) == (root+5)%12:
        family = 'retained-seventh'
    elif a['role'] == '6':
        family = 'sixth'
    else:
        return None
    return dict(primary=key, home_pc=home, local_pc=root, degree=degree, family=family,
                event=b['event'], clause='terminal' if terminal else 'marked')


def opportunities(p, landings=None):
    slots = p['structure']
    marked = requests(landings)
    found = {}
    for i,(a,b) in enumerate(zip(slots, slots[1:])):
        row = target(p['key'],a,b,i+2 == len(slots),marked.get(b['event']))
        if row:
            found[i] = row
    missing = {n for n,q in marked.items() if q != 'pass'} - {r['event'] for r in found.values()}
    if missing:
        raise ValueError(f'Expected a falling semitone from 6 or 763 to a primary fifth at {sorted(missing)}')
    return found


def ranks(a, b, meter):
    return [[a['b'], b['b'], x, y, a['d'], b['d'], meter, b['beat']]
            for x, y in zip(a['voicing'], b['voicing'], strict=True)]


def protected(row, start, finish):
    """One held G in the 763 pairing. Keep the rising whole step clear in a sixth."""
    root = row['local_pc']
    if row['family'] == 'retained-seventh':
        return start == finish and start%12 == root
    return finish-start == 2 and finish%12 == root


def inspect(p, landings=None):
    """Look at committed contacts. This function does not modify a performance."""
    offered = opportunities(p, landings)
    report = []
    for i, row in offered.items():
        a,b = p['structure'][i:i+2]
        inputs = ranks(a,b,p['meter'])
        prob = predict(inputs)
        clock = predict(inputs, 'clock')
        start, join = round(a['t']*960), round(b['t']*960)
        end = round((b['t']+b['d'])*960)
        notes = [(round(n['on']*960), round(n['end']*960), n['m']) for n in p['actions']
                 if n['hand'] == 'R' and n['on'] < b['t']+b['d'] and n['end'] > a['t']]
        def coverage(m, t, u):
            return sum(max(0, min(z,u)-max(s,t)) for s,z,k in notes if k == m)
        root = row['local_pc']
        third = (root + (4 if row['degree']=='V' else 3))%12
        other = (root + (3 if row['degree']=='V' else 4))%12
        faults = []
        def check(ok, name):
            if not ok:
                faults.append(name)
        # The actual third needs time to sound. Check the first fifth of the arrival.
        entry = {k%12 for s,z,k in notes if s <= join+(end-join)//5 < z}
        check(third in entry and other not in entry, 'arrival third')
        check(any(n['bass'] and n['m']==b['b'] and round(n['on']*960)==join
                  for n in p['actions']), 'root in bass')
        gestures = p['voicelines'][i].get('voices',[])
        lines = []
        for j, (_, _, x,y,*_) in enumerate(inputs):
            # Use the rank assignments from projection only if supported by performed actions.
            keys = [m for m,t,u in (gestures[j] if j < len(gestures) else [])
                    if start < t < join and any(n==m and v==t for v,_,n in notes)]
            if keys and keys[0]==x:
                keys.pop(0)
            lines.append(dict(rank=j, start=x, finish=y,
                              fixed=protected(row,x,y), interior=len(keys),
                              shape=LABELS[contour([x,*keys,y])],
                              predicted=prob[j].round(6).tolist(), clock=clock[j].round(6).tolist()))
        if row['family']=='retained-seventh':
            check(any(k%12==root and s<join<z for s,z,k in notes), 'held seventh')
            for delta, move in ((5, -1 if row['degree']=='V' else -2), (10, -3)):
                check(any(x%12==(root+delta)%12 and y-x==move and
                          coverage(x,start,join) >= .20*(join-start) and
                          coverage(y,join,end) >= .20*(end-join)
                          for _,_,x,y,*_ in inputs), 'third line' if delta==5 else 'sixth line')
        else:
            check(not any(k%12==a['b']%12 and s<join and z>start for s,z,k in notes),
                  'doubled departing bass')
            check(any(k%12==(root-2)%12 and z==join and
                      any(t==join and n==k+2 for t,_,n in notes) for s,z,k in notes),
                  'direct rising whole step')
        report.append(dict(row, slot=i, join=join, start=start, faults=faults, lines=lines))
    return report


def select(candidates, mode='learned', landings=None):
    """Optional offline ranker. Whole takes can differ before their approaches."""
    if mode not in MODES or not candidates:
        raise ValueError('Supply verified candidates and choose a known arm')
    base = candidates[0]
    scores = []
    for p in candidates:
        if any(p[k]!=base[k] for k in ('expanded','key','meter','bpm','instrument','bass')):
            raise ValueError('Different scores or instruments')
        report = inspect(p, landings)
        rows = [line for r in report for line in r['lines'] if not line['fixed']]
        if mode in ('first', 'rules'):
            cost = 0 if mode=='first' else sum(r['interior'] > 0 for r in rows)
        else:
            column = 'clock' if mode == 'clock' else 'predicted'
            cost = float(-np.mean([np.log(max(1e-6,r[column][LABELS.index(r['shape'])]))
                                  for r in rows])) if rows else 0
        scores.append(dict(seed=p['seed'], eligible=bool(rows) and not any(r['faults'] for r in report),
                           cost=cost, approaches=report))
    idx = 0 if mode=='first' else min((i for i,r in enumerate(scores) if r['eligible']),
                                     key=lambda i:scores[i]['cost'], default=0)
    return candidates[idx], dict(index=idx, mode=mode, candidates=scores)
