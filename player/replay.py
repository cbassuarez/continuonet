"""Replay saved observations from exported MIDI, ignoring policy and gesture code.

Run python3.14 -B replay.py to check all demos and write results/replay.json.
The MIDI notes, including notes held across windows, supply all features.
Uses the shared feature definition and independently scores the saved centers.
"""
from collections import Counter
import json
from pathlib import Path
import sys

import numpy as np
import figcheck
from keyaudit import decode, require
import trajectories as tr

HERE = Path(__file__).resolve().parent
PPQ = 960
ATOL = 1e-7


def tick(q):
    return round(q * PPQ)


def hands(notes):
    """Clear releases before other keys go down at the same tick."""
    active = {}
    span = count = 0
    for a,b,m,track in sorted(notes):
        require(35 <= m <= 84, f'Pitch {m} out of range at {a}')
        active = {k:v for k,v in active.items() if v[0] > a}
        require(m not in active, f'Overlapping key {m} at {a}')
        active[m] = (b, track == 2)
        left = [k for k,(_,r) in active.items() if not r]
        right = [k for k,(_,r) in active.items() if r]
        require(not left or not right or max(left) < min(right),
                f'Hands crossed at {a}, left {left}, right {right}')
        for grip in (left, right):
            if grip:
                width = max(grip)-min(grip)
                require(width <= 12 and len(grip) <= 5, f'Invalid grip {grip} at {a}')
                span = max(span, width)
                count = max(count, len(grip))
    return dict(max_span=span, max_keys_per_hand=count)


def windows(notes, bass):
    right = [(a,b,m) for a,b,m,track in notes if track == 2]
    for base,t,d,flag in bass:
        a,b = tick(t),tick(t+d)
        length = b-a
        require(flag == 1 and length > 0, f'Invalid bass window at {a}')
        yield [[m-base, (on-a)/length, min(1., (off-a)/length), int(on<a)]
               for on,off,m in right if on<b and off>a]


def nearest(v, book):
    x = np.clip((np.asarray(v) - book['mu']) / book['sd'], -4., 4.)
    return int(np.argmin(np.square(np.asarray(book['center'])-x).sum(axis=1)))


def prompt(p, config):
    """Cross-check literal demo inputs, including specified repeats and ending."""
    text = config['text'].strip()
    repeat = text.startswith('|:') and text.endswith(':|')
    tokens = text.removeprefix('|:').removesuffix(':|').replace('|',' ').split()
    if tokens and tokens[0][0] not in 'ABCDEFG':
        bass = config.get('bass')
        if bass is None:
            require(p['bass_inferred'], 'Missing inferred bass flag')
            bass = [t.split(':')[0] for t in p['input'].replace('|',' ').split()]
        if isinstance(bass, str):
            bass = bass.replace('|',' ').split()
        tokens = [b+':'+f for b,f in zip(bass,tokens,strict=True)]
    passes = config.get('passes', 1)
    if passes == 1 and repeat:
        passes = 2
    expected = tokens * passes + (config.get('finish') or '').replace('|',' ').split()
    require(expected == p['expanded'].replace('|',' ').split(), 'Score differs from demo')
    require(p['key'] == config.get('key','C'), 'Key differs from demo')


def inspect(notes, p, book):
    stats = hands(notes)
    actions = []
    for n in p['actions']:
        require(n['hand'] in ('R','L') and (not n['bass'] or n['hand']=='L'), 'Unknown hand or bass in right hand')
        actions.append((tick(n['on']), tick(n['end']), n['m'], 0 if n['bass'] else 1 if n['hand']=='L' else 2))
    require(sorted(notes)==sorted(actions), 'MIDI pitches, hands or ticks differ from actions')
    parsed = list(figcheck.parse(p['expanded'],p['sig']))
    bass = p['bass']
    expected = [(m,tick(t),tick(t+d)) for _,m,t,d,_ in parsed]
    require([(m,tick(t),tick(t+d)) for m,t,d,_ in bass]==expected, 'Bass windows differ from score')
    require(sorted((a,m) for a,b,m,track in notes if track==0) == [(a,m) for m,a,b in expected],
            'Written bass differs from MIDI')
    score = [[m,a/PPQ,(b-a)/PPQ,int(track==0)] for a,b,m,track in notes]
    figures = figcheck.check(p['expanded'],p['sig'],score,min_overlap=.01)
    require(not figures['misses'], f"Missing figures {figures['misses'][:1]}")
    require(len(p['trajectory'])==len(bass), 'Observation count differs from bass')
    carried = fresh = changed = 0
    error = 0.
    for i,(w,q) in enumerate(zip(windows(notes,bass),p['trajectory'],strict=True)):
        v = np.asarray(tr.vector(w),dtype=float)
        saved = np.asarray(q['v'],dtype=float)
        require(saved.shape==v.shape and np.isfinite(saved).all(), f'Malformed vector at {i}')
        delta = abs(saved-v)
        k = int(delta.argmax())
        require(delta[k] <= ATOL, f'Window {i} {tr.FEATURES[k]}, MIDI {v[k]} versus saved {saved[k]}')
        error = max(error,float(delta[k]))
        observed = nearest(v,book)
        require(type(q['observed']) is int and q['observed']==observed,
                f"Window {i} MIDI class {observed} versus saved {q['observed']}")
        changed += int('action' in q and observed != q['action'])
        held = sum(h for m,t,u,h in w)
        carried += held
        fresh += len(w)-held
    require(fresh==sum(track==2 for a,b,m,track in notes), 'Right-hand attacks outside bass windows')
    return dict(stats, notes=len(notes), bass=len(bass), figures=figures['hits'], windows=len(bass),
                vectors_matched=len(bass), classes_matched=len(bass), fresh=fresh, carried=carried,
                observed_differs_from_action=changed, max_vector_error=error)


def audit(folder=HERE):
    folder = Path(folder)
    demos = json.loads((folder/'inputs'/'demos.json').read_text())
    book = json.loads((folder/'models'/'actions.json').read_text())
    require(book['names']==tr.FEATURES,'Feature order differs from model')
    names = sorted(set(demos)|{f.stem for f in (folder/'listening').glob('*.mid')})
    files,errors = {},{}
    totals = Counter()
    maxima = {}
    for name in names:
        try:
            p = json.loads((folder/'results'/(name+'.json')).read_text())
            if name in demos:
                prompt(p,demos[name])
            notes,_,ppq = decode((folder/'listening'/(name+'.mid')).read_bytes())
            require(ppq==PPQ, f'Expected {PPQ} PPQ, found {ppq}')
            files[name] = inspect(notes,p,book)
            for k,v in files[name].items():
                if k.startswith('max_'):
                    maxima[k] = max(maxima.get(k,0),v)
                else:
                    totals[k] += v
        except Exception as e:
            errors[name] = f'{type(e).__name__} {e}'
    summary = dict(totals, **maxima, files=len(names), passed=len(files), failed=len(errors))
    return dict(passed=bool(names) and not errors, summary=summary, ppq=PPQ, vector_atol=ATOL,
                scope='Totals cover passing files. Observations use channel 2 only. Literal figures allow 0.01 quarter overlap and octave displacement. Simultaneous reach is a screen, not a fingering proof. Replay checks saved observations, not how the next action used them.',
                files=files, errors=errors)


def selftest():
    # Round the endpoints independently. 0.333 quarter is 319.68 ticks.
    bass = [[48,0,.333,1],[48,.333,.333,1]]
    notes = [(0,200,48,0),(0,320,60,1),(100,320,64,2),(220,640,67,2),
             (320,530,48,0),(320,420,69,2)]
    a,b = windows(notes,bass)
    assert a == [[16,100/320,1.,0],[19,220/320,1.,0]]
    assert b == [[19,-100/319,1.,1],[21,0.,100/319,0]]
    assert hands(notes)['max_span']==12
    book = json.loads((HERE/'models'/'actions.json').read_text())
    p = dict(expanded='C3:53*.333 C3:65*.333', sig=0, bass=bass,
             actions=[dict(on=s/PPQ,end=e/PPQ,m=m,bass=int(t==0),hand='R' if t==2 else 'L')
                      for s,e,m,t in notes], trajectory=[])
    for w in (a,b):
        v = list(map(float,tr.vector(w)))
        p['trajectory'].append(dict(v=v, observed=nearest(v,book)))
    assert inspect(notes,p,book)['figures']==4
    # Perturb each claim separately, including the bass with its corresponding
    # saved action. That change must be detected against the written score.
    for reason in ('MIDI class', 'attacks', 'Missing figures', 'Written bass'):
        altered = json.loads(json.dumps(p))
        events = list(notes)
        if reason=='MIDI class':
            altered['trajectory'][0]['observed'] += 1
        elif reason=='attacks':
            altered['trajectory'][1]['v'][0] += 1
        elif reason=='Missing figures':
            altered['expanded'] = 'C3:53*.333 C3:45*.333'
        else:
            events[0] = (0,200,49,0)
            altered['actions'][0]['m'] = 49
        try:
            inspect(events,altered,book)
        except ValueError as error:
            assert reason in str(error), error
            continue
        raise AssertionError(f'Undetected change in {reason}')
    for invalid in [[(0,35,72,2),(10,37,59,2)],[(0,42,66,2),(20,27,67,1)],
                    [(0,41,85,2)],[(0,60,60+i,2) for i in range(6)]]:
        try:
            hands(invalid)
        except ValueError:
            continue
        raise AssertionError(invalid)
    print('Fractional boundary, carry, hand, range and four negative controls passed.')


if __name__=='__main__':
    if sys.argv[1:]==['--test']:
        selftest()
    else:
        result = audit()
        (HERE/'results'/'replay.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
        print(json.dumps(result['summary']))
        if result['errors']:
            print(json.dumps(result['errors'],indent=2))
        sys.exit(0 if result['passed'] else 1)
