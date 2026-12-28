"""Matched take differences in ACoRD. Read-only sources. See within_time_plan.md."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations
from math import log2
from pathlib import Path
from statistics import mean, median
import json
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ZIP = ROOT / 'local/work/acord.zip'
CACHE = ZIP.with_name('aligned.json')
REPORT = HERE / 'within_time.json'
SOURCES = {
    'local/work/acord.zip': '4cb6efca4bb28b596aa97934e41084909b1fd7bb43e2caa0c11f1e9e04dbfe8c',
    'local/work/aligned.json': 'ba605458b160fabceb1692aaa047043f9b1a34dab3abdd76b483834e6a6a3c7f',
    'pretrain/microrhythm/pair_scan.py': '565b2c989e3f1cc85263ce244ef017412c1da7f85f87ee974c649d3ca5f8b3b2',
    'player/align.py': 'cd5e7578e85f2f32db9ce0349c51e2f8225802116704a3ee65fee9932bd7ba20',
    'player/legacy/score.py': '31dc359e9392627590831679d3b958e5d1407ba4b353311b52a1d8633fdd2647',
}
CONTROLS = ('take', 'cold', 'activity')
MODELS = {
    'zero': (), 'controls': CONTROLS, 'clock': ('plan',),
    'projected': CONTROLS + ('plan',), 'displaced': CONTROLS + ('rotated',),
    'hindsight': CONTROLS + ('elapsed',),
}
RIDGE = .0001
TRAIN = (1, 2, 3)
CHECK = (4, 5)


def _outcomes(upper, bass, a, b):
    """Integer microseconds. Track contacts audible at the opening or arriving later."""
    strict = proportion = renewal = heard = False
    first, keys = {}, set()
    for m, t, u in upper:
        if t >= b:
            break
        if m < max(48, bass+7) or m % 12 == bass % 12 or u <= a:
            continue
        heard = True
        pc = m % 12
        if t >= a:
            fixed = t >= a+170000 and t < b-80000
            if pc not in first and first and min(first.values()) <= t-45000:
                strict |= fixed
                proportion |= b-a <= 5*(t-a) < 4*(b-a)
            renewal |= fixed and m in keys
        first.setdefault(pc, max(t, a))
        keys.add(m)
    return dict(movement=int(strict), relative=int(proportion), renewal=int(renewal),
                quiet=int(not heard))


def _predictors(q, history):
    """History elements are completed (anchor end, seconds/quarter, change) only."""
    past = history[-8:]
    pace = median(r[1] for r in past) if past else .75
    return dict(plan=log2(q * max(.16, min(2.5, pace))), cold=int(not past),
                activity=mean(r[2] for r in past) if past else 0.)


def _cells(seq, raw, ids, manual, take, counts):
    anchors = {j for j in ids if j is not None}
    notes = [(m, round(t*1e6), round((t+d)*1e6)) for j, (m, t, d) in enumerate(raw)
             if j not in anchors and d > 0]
    assert notes == sorted(notes, key=lambda r: r[1])
    completed = []
    counts['last'] += 1
    for i, (x, y) in enumerate(zip(seq, seq[1:])):
        counts['intervals'] += 1
        if x['on']+x['d'] != y['on']:
            counts['bass_rest'] += 1
            continue
        if ids[i] is None or ids[i+1] is None:
            counts['unverified'] += 1
            continue
        a, b = [round(raw[j][1]*1e6) for j in ids[i:i+2]]
        if b <= a:
            counts['nonpositive'] += 1
            continue
        previous = [r for r in completed if r[0] < a]
        visible = _predictors(x['d'], previous)
        ys = _outcomes(notes, x['b'], a, b)
        dt = (b-a)/1e6
        counts.update(verified=1, manual=int(manual), multi=int(x['multi']),
                      cold=visible['cold'], short=int(dt <= .25),
                      unusual_pace=int(not .16 <= dt/x['d'] <= 2.5), **ys)
        yield i, dict(**visible, **ys, elapsed=log2(dt), take=(take-1)/4,
                      multi=x['multi'], manual=manual, written=x['d'])
        completed.append((b, dt/x['d'], ys['movement']))


def _read():
    for src, expected in SOURCES.items():
        if sha256((ROOT/src).read_bytes()).hexdigest() != expected:
            raise ValueError(f'Unexpected source {src}')
    sys.path.insert(0, str(ROOT / 'pretrain/microrhythm'))
    from pair_scan import align, scores, verified
    music = scores(ZIP)
    _, midi, manual, _ = align.readzip(ZIP)
    takes = json.loads(CACHE.read_bytes())
    counts = defaultdict(Counter)
    groups = defaultdict(list)
    tags = set()
    for t in takes:
        tag = w, player, take = (t['piece'], t['player'], t['take'])
        assert tag not in tags
        tags.add(tag)
        raw = midi[tag]
        ids, _ = verified(music[w], t['groups'], raw)
        if tag in manual:
            assert manual[tag] == {(x['id'], j) for x, j in zip(music[w], ids) if j is not None}
        for index, entry in _cells(music[w], raw, ids, tag in manual, take, counts[w]):
            groups[w, player, index].append(entry)
    assert len(tags) == len(midi) == 175 and len(manual) == 35
    assert set(Counter(tag[:2] for tag in manual).values()) == {1}
    assert set(Counter(tag[:2] for tag in tags).values()) == {5}
    for c in counts.values():
        assert c['intervals'] == sum(c[k] for k in ('verified', 'bass_rest', 'unverified', 'nonpositive'))
    return groups, counts


def _pairs(groups, counts):
    out = []
    for (w, player, pos), group in sorted(groups.items()):
        assert len({(r['multi'], r['written']) for r in group}) == 1
        group.sort(key=lambda r: r['take'])
        if len(group) < 2:
            counts[w]['unpaired'] += 1
            continue
        for i, row in enumerate(group):
            row['rotated'] = group[i-1]['plan']
        for a, b in combinations(group, 2):
            diff = {k: b[k]-a[k] for k in
                    (*CONTROLS, 'plan', 'rotated', 'elapsed', 'movement', 'relative', 'renewal')}
            out.append(dict(work=w, player=player, pos=pos, manual=a['manual'] or b['manual'],
                            multi=a['multi'], both_zero=not (a['movement'] or b['movement']), **diff))
    return out


def _weights(rows):
    n_players, n_positions = defaultdict(set), defaultdict(set)
    n_pairs = Counter()
    for r in rows:
        w, p, i = r['work'], r['player'], r['pos']
        n_players[w].add(p)
        n_positions[w, p].add(i)
        n_pairs[w, p, i] += 1
    def weight(w, p, i):
        return 1/(len(n_players)*len(n_players[w])*len(n_positions[w, p])*n_pairs[w, p, i])
    mass = np.array([weight(r['work'], r['player'], r['pos']) for r in rows])
    assert abs(mass.sum()-1) < 1e-10
    return mass


def _fit(rows, target, names):
    assert {r['work'] for r in rows} == set(TRAIN)
    mass = _weights(rows)
    y = np.array([r[target] for r in rows])
    models = {}
    for name in names:
        features = MODELS[name]
        if not features:
            models[name] = {}
            continue
        assert target != 'elapsed' or 'elapsed' not in features
        x = np.array([[r[k] for k in features] for r in rows])
        beta = np.linalg.solve((x.T*mass)@x + RIDGE*np.eye(x.shape[1]), x.T@(mass*y))
        models[name] = dict(zip(features, beta.round(12).tolist()))
    return models


def _evaluate(rows, target, models):
    weights = _weights(rows)
    y = np.array([r[target] for r in rows])
    errors = {}
    for name, model in models.items():
        predicted = np.array([sum(r[k]*v for k, v in model.items()) for r in rows])
        errors[name] = (predicted-y)**2
    def loss_by_player(p):
        select = np.array([r['player']==p for r in rows])
        return {n: float(np.average(loss[select], weights=weights[select])) for n, loss in errors.items()}
    by_player = [loss_by_player(p) for p in sorted({r['player'] for r in rows})]
    def contrast(clock):
        keep = [r for r in rows if r[clock] != 0]
        mass = _weights(keep)
        signed = np.array([r[target]*(1 if r[clock]>0 else -1) for r in keep])
        # Independent nested average, retaining zero differences. Players
        # repeat throughout these works, so the pair count is not sample size.
        levels = defaultdict(lambda: defaultdict(list))
        for row, difference in zip(keep, signed.tolist()):
            levels[row['player']][row['pos']].append(difference)
        effects = [mean(mean(v) for v in levels[p].values()) for p in sorted(levels)]
        assert abs(mean(effects) - mass @ signed) < 1e-10
        return dict(pairs=len(keep), signed=float(mass @ signed),
                    player_effects=effects, positive_players=sum(x > 0 for x in effects),
                    median_abs_log2=median(abs(r[clock]) for r in keep))
    return dict(pairs=len(rows), ties=int((y==0).sum()), positions=len({r['pos'] for r in rows}),
                player_positions=len({(r['player'], r['pos']) for r in rows}),
                losses={name: float(weights @ loss) for name, loss in errors.items()},
                player_gain=[d['controls']-d['projected'] for d in by_player],
                wins=sum(d['controls']>d['projected'] for d in by_player),
                plan=contrast('plan'), elapsed=contrast('elapsed') if target != 'elapsed' else None)


def _study(pairs, target):
    names = [k for k in MODELS if k != 'hindsight' or target != 'elapsed']
    models = _fit([r for r in pairs if r['work'] in TRAIN], target, names)
    scores = {str(w): _evaluate([r for r in pairs if r['work']==w], target, models)
              for w in (*TRAIN, *CHECK)}
    return dict(weights=models, scores=scores)


def _checks():
    def outcome(notes):
        return _outcomes(notes, 50, 0, 1000000)['movement']
    held = (65, -200000, 120000)
    new = (67, 400000, 700000)
    assert not outcome([]) and not outcome([new]) and outcome([held, new])
    assert not outcome([held, (77, 400000, 700000)])  # octave
    assert not outcome([held, (62, 400000, 700000)])  # bass duplication
    assert not outcome([held, (67, 920000, 950000)])
    assert not outcome([(65, 380000, 410000), new])  # a single late grip
    # Alter the end of this interval and all later activity, then the adjacent
    # interval ending at this onset. All projected inputs must stay unchanged.
    seq = [dict(on=i, b=43, d=1, multi=0) for i in range(5)]
    def sample(offset, stop, extra):
        notes = [(43, t, .4) for t in (0., 1., offset, stop, stop+1)]
        notes.insert(3, (58, offset+extra, .1))
        r = dict(_cells(seq, notes, [0, 1, 2, 4, 5], False, 3, Counter()))[2]
        return tuple(r[k] for k in MODELS['projected'])
    assert sample(2., 3., .4) == sample(2.1, 4., .9)


def main():
    _checks()
    groups, counts = _read()
    pairs = _pairs(groups, counts)
    for r in pairs:
        counts[r['work']]['both_zero_pairs'] += r['both_zero']
    results = {name: _study(pairs, name) for name in ('movement', 'elapsed', 'relative', 'renewal')}
    for condition, select in [('single', lambda r: not r['multi']), ('manual', lambda r: r['manual'])]:
        results[condition] = _study([r for r in pairs if select(r)], 'movement')
    main_fit = results['movement']
    held = [main_fit['scores'][str(w)] for w in CHECK]
    gate = dict(
        coefficient=main_fit['weights']['projected']['plan']>0,
        beats_rivals=all(d['losses']['projected'] < d['losses'][r] for d in held
                         for r in ('controls', 'displaced', 'zero')),
        players=all(d['wins'] >= 5 for d in held),
        other_windows=all(results[s]['weights']['projected']['plan'] > 0 and
                          results[s]['scores'][str(w)]['plan']['signed'] > 0
                          for s in ('single', 'relative') for w in CHECK),
        predicts_time=all(d['projected'] < d['controls'] for w in CHECK
                          for d in [results['elapsed']['scores'][str(w)]['losses']]),
    )
    report = dict(sources=SOURCES, code=sha256(Path(__file__).read_bytes()).hexdigest(),
                  plan=sha256((HERE/'within_time_plan.md').read_bytes()).hexdigest(),
                  train=TRAIN, diagnostic=CHECK, coverage=counts, results=results,
                  ridge=RIDGE, gate=gate, decision='diagnostic only' if all(gate.values()) else 'hold')
    raw = json.dumps(report, sort_keys=True, indent=2)+'\n'
    REPORT.write_text(raw)
    assert json.loads(REPORT.read_bytes()) == json.loads(raw)
    print(dict(gate=gate, decision=report['decision']))
    for k, r in results.items():
        print(k, r['weights']['projected']['plan'])
        for w in CHECK:
            d = r['scores'][str(w)]
            print(w, d['pairs'], d['wins'], round(d['plan']['signed'], 5),
                  {j: round(v, 7) for j, v in d['losses'].items()})


if __name__ == '__main__':
    main()
