"""An opt-in study. Keep the player and its relative paths in a dedicated child."""
from pathlib import Path
import argparse
import json
import os
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def perform(text, *, steps='learned', left='off', landings=None, mr06=False, **config):
    """Generate one complete study performance without modifying caller imports or cwd."""
    packet = dict(config=dict(config, text=text), steps=steps, left=left, landings=landings or {})
    args = [sys.executable, '-B', str(Path(__file__).resolve()), '--worker']
    if mr06:
        args.append('--mr06')
    proc = subprocess.run(args, input=json.dumps(packet), capture_output=True, text=True)
    if proc.returncode:
        raise ValueError(proc.stderr[-1500:])
    return json.loads(proc.stdout)


def prepare(mr06=False):
    if not __debug__:
        raise RuntimeError('The player needs validation enabled')
    if mr06:
        sys.path.insert(0, str(ROOT/'local/pretrain/round-014/player/mr06'))
        import perform as mr
        return mr
    sys.path.insert(0, str(ROOT/'player'))
    os.chdir(ROOT/'player')


def audit(p):
    import assess10, keyaudit, substitution15, figcheck, sonority9
    data = assess10.encode(p)
    ns, tm, q = decoded = keyaudit.decode(data)
    assert q == 960
    assert sorted((round(n['on']*q), round(n['end']*q), n['m'],
                  0 if n['bass'] else 1 if n['hand']=='L' else 2) for n in p['actions']) == ns
    assert [(a,m) for a,b,m,h in ns if h==0] == [(round(t*q),m) for m,t,d,_ in p['bass']]
    assert substitution15.verify(*decoded, p['fingering']['assignments'])
    check = figcheck.check(p['expanded'], p['sig'], p['events'], .01)
    assert not check['misses'] and check['bass']['pitches_and_onsets_match']
    result = assess10.validate(data, p)
    assert not any(result[k] for k in ('hard', 'missing', 'weak', 'cadential_gaps', 'under_145ms', 'reset_under_48ms')), result
    assert not sonority9.analyze(data,p)['alerts']
    # Inspect the two sides of the *actual* cut. A guide alone is no evidence.
    for row in p['cadential'].get('tonus', []):
        a, b = [p['structure'][row[k]] for k in ('approach', 'arrival')]
        x, y = round(a['t']*q), round(b['t']*q)
        start = {m for t,u,m,h in ns if h==2 and t < y <= u}
        landed = {m for t,u,m,h in ns if h and t <= y < u}
        assert b['b'] % 12 == row['local_pc'] == (row['home_pc'] + 7) % 12
        end = round((b['t'] + b['d'])*q)
        assert any(h == 2 and t < end and u > y and (m-b['b']) % 12 == row['third']
                   for t,u,m,h in ns), ('silent local third', row)
        if row['family'] == 'retained-seventh':
            g, c, f = a['voicing']
            root, third, fifth = b['voicing']
            assert (g-a['b'])%12 == 11 and (c-g, f-g) == (5,10)
            assert root == g and (third-g, fifth-g) == (row['third'],7)
            assert any(t < y < u and h==2 and m==g for t,u,m,h in ns)
            assert all(any(t < y == u and h==2 and m==k for t,u,m,h in ns) for k in (c,f))
            assert all(any(t == y and h==2 and m==k for t,u,m,h in ns) for k in (third,fifth))
            assert {g,c,f} <= start and {g,third,fifth} <= landed
            row['connected'] = [[g,g],[c,third],[f,fifth]]
        if row['family'] == 'mi':
            pairs = [[m,m+2] for t,u,m,h in ns if h==2 and u==y and (m+2)%12==b['b']%12
                     and any(t2==y and n==m+2 and h2 for t2,u2,n,h2 in ns)]
            assert pairs, ('missing direct whole step', row)
            row['connected'] = pairs
            if a['b']%12 not in a['must']:
                assert not any(h==2 and t<y and u>x and (m-a['b'])%12==0 for t,u,m,h in ns), ('doubled approach', row)
    return dict(result)


def play_one(packet, mr=None):
    import assess10, play, tonus, bass_turn, keyaudit
    from hashlib import sha256
    opts = packet['config'].copy()
    style = opts.pop('style', 'unspecified')
    landings = {int(k): v for k,v in packet.get('landings', {}).items()}
    arm = packet.get('steps','learned')
    if opts.get('right', 'ornaments') != 'ornaments' or not opts.get('guarded', True):
        raise ValueError('The study uses the guarded, fixed-plan player')
    with tonus.install(arm, landings):
        if mr:
            base = mr.respond(dict(config=opts, style=style, placement='auto', study=packet.get('study','')))
        else:
            base = play.perform(**opts)
    current = bass_turn.propose(base, packet.get('left', 'off'))
    raw = assess10.encode(current)
    if 'bass_turn' in current:
        old, old_tm, _ = keyaudit.decode(assess10.encode(base))
        new, tm, _ = keyaudit.decode(raw)
        assert old_tm == tm
        assert [n for n in old if n[3]==2] == [n for n in new if n[3]==2]
        assert [(a,m) for a,b,m,h in old if h==0] == [(a,m) for a,b,m,h in new if h==0]
    current['specials'] = dict(steps=arm, midi=sha256(raw).hexdigest(), checks=audit(current))
    return current


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mr06', action='store_true')
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--midi', type=Path)
    parser.add_argument('--performance', type=Path)
    args = parser.parse_args()
    mid = args.midi.resolve() if args.midi else None
    detail = args.performance.resolve() if args.performance else None
    packet = json.load(sys.stdin)
    mr = prepare(args.mr06)
    p = play_one(packet, mr)
    import assess10
    if mid:
        with mid.open('xb') as fd:
            fd.write(assess10.encode(p))
    if detail:
        with detail.open('x') as fd:
            json.dump(p, fd, default=lambda obj:obj.tolist(), allow_nan=False)
    json.dump(p if args.worker else p['specials'], sys.stdout, default=lambda obj:obj.tolist(), allow_nan=False)


if __name__ == '__main__':
    main()
