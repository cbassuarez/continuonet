"""Fresh written requests for paired bass and upper-third restrikes.

.venv/bin/python -IB dev/practice/paired_third_cases.py seal
.venv/bin/python -IB dev/practice/paired_third_cases.py check

All elapsed times here are nominal. The issued clock belongs to the trial.
No inference, measurements of performances or model loading are needed.
"""
import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / 'local/instrument_practice/paired_third'
SEEDS = range(74000, 74040)
LEVELS = (25, 50, 75, 100)

# Opening tonic, displaced tonic under vi6, IV below ii6, cadential V
# (also the bass of iii6), and closing tonic. Minor keys use natural III
# and VI, diminished ii and a raised leading tone only on the dominant.
KEYS = (
    ('C',   0, 'C3',  'C4',  'F3',  'G3:7',  'C3'),
    ('Gm',  7, 'G2',  'G3',  'C3',  'D3:#3', 'G3'),
    ('Bb', 10, 'Bb2', 'Bb3', 'Eb3', 'F3:7',  'Bb3'),
    ('Am',  9, 'A2',  'A3',  'D3',  'E3:#3', 'A3'),
    ('Eb',  3, 'Eb3', 'Eb2', 'Ab2', 'Bb2:7', 'Eb3'),
    ('G',   7, 'G2',  'G3',  'C3',  'D3:7',  'G3'),
    ('Em',  4, 'E3',  'E2',  'A2',  'B2:#3', 'E2'),
    ('A',   9, 'A3',  'A2',  'D3',  'E3:7',  'A3'),
    ('Cm',  0, 'C3',  'C4',  'F3',  'G3:n3', 'C3'),
    ('F',   5, 'F3',  'F2',  'Bb2', 'C3:7',  'F2'),
)

# One internal half-bar pulse in duple meter or a full bar in triple.
# Quarter-note tempi keep the interval between 1.75 and 3.2 seconds.
TEMPI = (
    ('4/4', ( 49,  57,  65,  52,  45,  61,  54,  63,  47,  59)),
    ('2/2', ( 59,  39,  48,  67,  53,  42,  64,  38,  56,  46)),
    ('3/4', (102,  73,  57,  94,  83,  62,  70,  88,  98,  78)),
    ('3/2', (131, 199, 166, 124, 205, 157, 180, 146, 113, 189)),
)


def exercises():
    variants = [('active', a) for a in LEVELS] + [('off', 0), ('sixth', 100), ('light', 100)]
    for seed in SEEDS:
        mode, k = divmod(seed - SEEDS.start, len(KEYS))
        key, root, tonic, octave, fourth, dominant, close = KEYS[k]
        minor = key.endswith('m')
        roles = dict(root=root, third=(root+(3 if minor else 4))%12, fifth=(root+7)%12)
        meter, speeds = TEMPI[mode]
        width = int(4*Fraction(meter))
        bars = 2 if meter.startswith('3/') else 1
        host = bars*width
        n = 1+(mode+k)%4
        explicit = (mode//2+k)%2 == 0
        dest = (2*mode+k)%3
        degree = (0, 5, 7)[dest]  # Semitones above tonic to the departure bass, mod 12.
        departure = (octave, fourth, dominant.split(':')[0])[dest]
        destination = (('VI6', 'ii°6', 'III6') if minor else ('vi6', 'ii6', 'iii6'))[dest]
        for group, level in variants:
            sixth = n//2 if group == 'sixth' else None
            notes = [tonic+(':6' if i == sixth else ':53' if explicit else '')+'*'+str(host)
                     for i in range(n)]
            notes += [f'{departure}:6*{width/2:g} {dominant}*{width/2:g}', f'{close}*{width}']
            cfg = dict(text=' | '.join(notes), meter=meter, key=key, style='air',
                       instrument='harpsichord', timing='micro', bpm=speeds[k], tries=1,
                       passes=1, seed=seed, silent=[], school='diruta', closing='key',
                       florid=level/100)
            if group == 'light':
                cfg['light'] = list(range(n))
            yield dict(name=f'{seed}-{group}-{level}', group=group, level=level, seed=seed,
                       cfg=cfg, roles=roles, stop=n, sixth=sixth, explicit=explicit,
                       destination=destination, bars=bars, host=host, degree=degree,
                       shape='isolated' if n == 1 else 'repeated')


def digest(rows):
    payload = json.dumps(rows, sort_keys=True, separators=(',', ':'), allow_nan=False)
    return sha256(payload.encode()).hexdigest()


def inputs(seal=False):
    """Return the same request schema as fade_transfer.inputs(), without importing a reader."""
    rows = list(exercises())
    assert len(rows) == len({r['name'] for r in rows}) == 280
    assert Counter(r['seed'] for r in rows) == {s: 7 for s in SEEDS}
    assert Counter(r['stop'] for r in rows) == {n: 70 for n in range(1, 5)}
    assert len({(r['cfg']['meter'], r['cfg']['key']) for r in rows}) == 40
    assert len({(r['cfg']['key'], r['stop']) for r in rows}) == 40
    assert len({(r['cfg']['key'], r['cfg']['text']) for r in rows if r['level']==25}) == 40
    assert sum(r['explicit'] for r in rows) == 140
    for r in rows:
        c = r['cfg']
        assert Fraction(7, 4) <= Fraction(30*r['host'], c['bpm']) <= Fraction(16, 5)
        assert c['meter'] != '4/4' or 45 <= c['bpm'] <= 65
        assert c.get('light') == (list(range(r['stop'])) if r['group']=='light' else None)
    data = dict(sha256=digest(rows), rows=rows)
    path = OUT/'requests.json'
    if seal:
        OUT.mkdir(exist_ok=True, parents=True)
        if not path.exists():
            with path.open('x') as f:
                f.write(json.dumps(data, separators=(',', ':'), allow_nan=False)+'\n')
    assert json.loads(path.read_bytes()) == data, 'Sealed requests changed'
    return rows


def check_spelling():
    # Import the notation parser only for the standalone spelling check. All pitches
    # are supplied, including those in the off and light controls.
    sys.path[:0] = [str(HERE), str(ROOT/'player')]
    import figures
    from resound_cases import validate
    for r in exercises():
        c = r['cfg']
        score = figures.read(c['text'], c['key'], float(4*Fraction(c['meter'])))
        validate(score, r)
        assert not score['inferred']
        dep, dom, last = score['slots'][-3:]
        root = r['roles']['root']
        minor = c['key'].endswith('m')
        diatonic = (0, 2, 3, 5, 7, 8, 10) if minor else (0, 2, 4, 5, 7, 9, 11)
        indices = {0: (5, 0, 2), 5: (1, 3, 5), 7: (2, 4, 6)}[r['degree']]
        assert dep.role == '6' and set(dep.pcs) == {(root+diatonic[i])%12 for i in indices}
        assert dep.beat == 0 and dep.d == dom.d == last.d/2
        assert dep.b != score['slots'][0].b and set(last.pcs) == set(r['roles'].values())
        if r['sixth'] is not None:
            altered = score['slots'][r['sixth']]
            assert set(altered.pcs) == {(root+diatonic[i])%12 for i in (0, 2, 5)}


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('seal', 'check'))
    check_spelling()
    rows = inputs(seal=parser.parse_args().action == 'seal')
    print('Rows', digest(rows), Counter(r['group'] for r in rows))
    print('File', sha256((OUT/'requests.json').read_bytes()).hexdigest())
    print('Departures by seed', Counter(r['destination'] for r in rows if r['level']==25))
