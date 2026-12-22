"""Matched-seed performance test. Uses the same frozen player for each arm."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
import argparse
import json
import traceback
from perform_study import HERE, ROOT, prepare, play_one

A = 'B3:53*2 B2:53 | A2:6*2 A3:6 | G3:5*2 G2:6 | F#2:#3*3 | D3:5*2 D#3:6 | E3:53*2 F#3:#3*2 G3:6*2 | F#3:#3*3'
DANCE = 'G2:53*1.5 B2:6*1.5 | C3:53*1.5 D3:53*1.5 | E3:6*1.5 C3:53*1.5 | D3:53*3 | G2:53*3'
OTHER = 'D3:53 F3:6 G3:53 | A3:#3*2 D3:53 | Bb2:6*1.5 A2:#3*1.5 | D3:53*3'


def cases():
    for seed in (813, 814, 815, 816):
        yield f'dance-{seed}', dict(text=DANCE, key='G', meter=3, seed=seed, bpm=75)
    yield '312', dict(text=A+' | '+A, key='Bm', meter='3/4', seed=122207, bpm=68,
                      title='Schulenberg 3.12', style='sarabande')
    for r in json.loads((HERE/'examples.json').read_text())['cases']:
        if r.get('probe'):
            spec = r['probe'].copy()
            spec.pop('arrival_q')
            yield r['id'], dict(bpm=70, seed=813, **spec)
    for seed in (813, 814, 815, 816):
        yield f'return-{seed}', dict(text=OTHER, key='Dm', meter=3, bpm=74, seed=seed, passes=2)
    for name, key, text in [
        ('plain', 'C', 'C3:53*2 F2:53*2 | C3:53*4'),
        ('chromatic', 'Gm', 'G2:53*2 | D3:53 D#3:6 | E3:6*2 F3:6*2'),
        ('passing', 'Cm', 'C3:53*2 Bb2:6 Ab2:53 | G2:b3 F2:53 Eb2:6 F2:53'),
        ('tonus', 'Cm', 'C3:53*2 Ab2:763*2 | G2:85n3*2 C3:53*2'),
        ('suspension', 'Cm', 'C3:53*2 Ab2:7-6*2 | G2:85n3*4'),
        ('padovano-37', 'Am', 'A2:53*2 G3:53*2 | F3:6*2 E3:85n3*4'),
        ('padovano-203', 'Am', 'A2:53*2 G3:53*2 | F3:6*2 E3:85#3*4'),
        ('phinot-35', 'Dm', 'G3:53*2 Bb3:6*2 | A3:85#3*4'),
        ('phinot-115', 'Dm', 'G3:53*2 Bb3:6*2 | A3:85n3*4'),
        ('schutz-76', 'Gm', 'G2:53*2 Eb3:6 | D3:85n3 F3:53*2'),
        ('short-turn', 'C', 'C3:53*2 E3:6 D3:53 | G2:53*2 C3:53*2'),
        ('safe-low', 'C', 'C2:53*2 E2:6 D2:53 | G2:53*2 C2:53*2')]:
        yield name, dict(text=text, key=key, meter=4, seed=813, bpm=70)


ARMS = {'base':('off','off'), 'rules':('rules','off'), 'interval':('interval','off'),
        'steps':('learned','off'), 'clock':('off','clock'), 'keyboard':('off','keyboard')}


def record(directory, config, mr, arm, name):
    import assess10, keyaudit
    step, left = ARMS[arm]
    packet = dict(config=config, steps=step, left=left, study='312' if name=='312' else '')
    row = dict(name=name, arm=arm, passed=False)
    try:
        p = play_one(packet, mr)
        raw = assess10.encode(p)
        ns, tm, _ = keyaudit.decode(raw)
        target = directory/name
        target.mkdir(exist_ok=True)
        (target/(arm+'.mid')).write_bytes(raw)
        (target/(arm+'.json')).write_text(json.dumps(p, default=lambda obj:obj.tolist(), allow_nan=False))
        row.update(passed=True, midi=sha256(raw).hexdigest(),
                   bass=[(t,m) for t,u,m,h in ns if h==0],
                   right=sha256(str([n for n in ns if n[3]==2]).encode()).hexdigest(),
                   clock=sha256(str(tm).encode()).hexdigest(),
                   choices=p['cadential'].get('tonus',[]),
                   turn=p.get('bass_turn',{}).get('selected'))
    except (AssertionError, ValueError, IndexError, KeyError, RuntimeError, TypeError) as e:
        row['error'] = f'{type(e).__name__} {str(e)[:450]}'
        (directory/(name+'-'+arm+'.log')).write_text(traceback.format_exc())
    return row


def run(out, mr):
    out.mkdir(exist_ok=False, parents=True)
    bank = dict(cases())
    (out/'bank.json').write_text(json.dumps(bank, indent=1)+'\n')
    rows = {}
    for name, config in bank.items():
        r = {k:record(out, config, mr, k, name) for k in ARMS}
        rows[name] = r
        print(name, ''.join('+' if v['passed'] else '-' for v in r.values()),
              r['keyboard'].get('turn'), flush=True)
    (out/'outcomes.json').write_text(json.dumps(rows, indent=1)+'\n')
    report = {}
    for arm in ARMS:
        passed = [name for name, r in rows.items() if r[arm]['passed']]
        both = [name for name in passed if rows[name]['base']['passed']]
        changes = [name for name in both if rows[name][arm]['midi']!=rows[name]['base']['midi']]
        for n in both:
            assert rows[n][arm]['bass']==rows[n]['base']['bass']
            if arm in ('keyboard','clock'):
                assert all(rows[n][arm][k]==rows[n]['base'][k] for k in ('right','clock'))
        report[arm] = dict(passed=len(passed), both=len(both), changed=changes,
                           failures=[n for n in rows if n not in passed],
                           lost=[n for n in rows if n not in passed and rows[n]['base']['passed']],
                           gained=[n for n in passed if n not in both])
    for other in ('rules', 'interval'):
        report['steps']['different_from_'+other] = [n for n,r in rows.items() if
           r['steps']['passed'] and r[other]['passed'] and r['steps']['midi']!=r[other]['midi']]
    report['keyboard']['different_from_clock'] = [n for n,r in rows.items() if
           r['keyboard']['passed'] and r['clock']['passed'] and r['keyboard']['midi']!=r['clock']['midi']]
    report['cases'] = len(bank)
    (out/'summary.json').write_text(json.dumps(report, indent=1)+'\n')


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--mr06', action='store_true')
    cli.add_argument('--out', required=True, type=Path)
    args = cli.parse_args()
    run(args.out.resolve(), prepare(args.mr06))
