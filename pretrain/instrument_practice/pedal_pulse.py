"""Estimate upper pitch-class entries over pedals. No audio or score export."""
from collections import Counter, defaultdict
from fractions import Fraction as F
from functools import lru_cache
from hashlib import sha256
from math import ceil, exp, log
from pathlib import Path
from random import Random
from statistics import mean
import json
import sys

HERE = Path(__file__).resolve().parent
REPORT = HERE / 'pedal_pulse.json'
SEED = 71737
RATES = ('intercept', 'opening', 'triple', 'compound', 'left')
BASS = ('repeated', 'renewal')
HISTORY = ('ever', 'previous')
ALL = RATES + BASS + HISTORY
MODELS = {
    'constant': RATES[:1], 'exposure': RATES[:1], 'clock': RATES,
    'written': RATES + BASS, 'no_left': RATES[:-1] + BASS + HISTORY,
    'no_bass': RATES + HISTORY, 'history': RATES[:1] + HISTORY,
    'shuffled': ALL, 'full': ALL
}


def _schedule(duration, attacks, meter):
    duration = F(str(duration))
    attacks = tuple(F(str(x)) for x in attacks)
    if duration < 4 or not attacks or attacks[0] != 0 or attacks[-1] >= duration:
        raise ValueError('Use a known pedal of at least four quarters and relative attacks from 0')
    if any(b <= a for a, b in zip(attacks, attacks[1:])):
        raise ValueError('Supply strictly increasing bass attack offsets')
    n, d = map(int, meter.split('/'))
    compound = d >= 8 and n >= 6 and n % 3 == 0
    return [(log(min(1, duration-i)), {
        'intercept': 1, 'opening': int(i == 0), 'triple': int(n == 3 or (compound and n == 9)),
        'compound': int(compound), 'left': log(1+min(8, duration-i)),
        'repeated': int(len(attacks) > 1),
        'renewal': int(any(i <= a < i+1 for a in attacks[1:]))
    }) for i in range(ceil(duration))]


def _design(slot, state):
    return dict(slot[1], ever=int(state[0]), previous=int(state[1]))


def _chance(slot, state, model):
    features = _design(slot, state)
    z = slot[0] if model['exposure'] else 0.0
    z += sum(v * features[k] for k, v in model['weights'].items())
    return 1/(1+exp(-z))


@lru_cache(maxsize=1)
def _read_model():
    return json.loads(REPORT.read_text())['models']['full']


def probability(duration, attacks, meter, history, model=None):
    """Probability in the next quarter, given only committed previous windows.

    Pass quarter durations, bass attack offsets including zero, e.g. '4/4',
    and one Boolean per complete window so far. None means the pedal ended.
    Experimental only. Never override written obligations or physical checks.
    """
    slots = _schedule(duration, attacks, meter)
    if len(history) > len(slots) or any(type(v) is not bool for v in history):
        raise ValueError('Use Booleans for completed windows')
    if len(history) == len(slots):
        return None
    state = (any(history), bool(history and history[-1]))
    return _chance(slots[len(history)], state, model or _read_model())


def _forecast(slots, model):
    mass = {(False, False): 1.}
    pulses = []
    for slot in slots:
        new = defaultdict(float)
        for state, weight in mass.items():
            p = _chance(slot, state, model)
            new[True, True] += weight * p
            new[state[0], False] += weight * (1-p)
        mass = new
        assert abs(sum(mass.values()) - 1) < 1e-10
        pulses.append(mass[True, True])
    return {'static': mass[False, False], 'expected': sum(pulses), 'pulses': pulses}


def forecast(duration, attacks, meter, model=None):
    """Unconditioned probabilities, marginalizing past model choices exactly."""
    return _forecast(_schedule(duration, attacks, meter), model or _read_model())


def _labels(m, t, u, events):
    # Snapshot at each fresh upper arrival. A release cannot create a hit.
    def pc(p):
        return (p-m) % 12

    def snapshot(x):
        return {pc(p) for p, a, b, _ in events if a <= x < b and p > m and pc(p)}

    by_time = defaultdict(set)
    for p, a, _, fresh in events:
        if fresh and p > m and pc(p) and t < a < u:
            by_time[a].add(pc(p))
    ys = [False] * ceil(u-t)
    last = snapshot(t)
    for a, pitches in sorted(by_time.items()):
        if pitches - last:
            ys[int(a-t)] = True
        last = snapshot(a)
    return ys


def _episodes(rows, clock):
    for name, m, t, u, attacks, _, events in rows:
        offsets = tuple(a-t for a in attacks)
        slots = _schedule(u-t, offsets, clock(name, t))
        labels = _labels(m, t, u, events)
        assert len(slots) == len(labels)
        yield name, slots, labels


def _observations(episodes):
    for name, slots, ys in episodes:
        state = (False, False)
        for slot, hit in zip(slots, ys, strict=True):
            yield name, slot, state, hit
            state = state[0] or hit, hit


def _fit(episodes):
    import numpy as np
    observations = list(_observations(episodes))
    titles = Counter(n for n, *_ in observations)
    composers = Counter(n[0] for n in titles)
    assert set(composers) == {'K', 'c'}
    mass = np.array([len(observations)/(2*composers[n[0]]*titles[n]) for n, *_ in observations])
    assert abs(sum(mass)-len(mass)) < 1e-6
    y = np.array([int(hit) for *_, hit in observations])
    rng = Random(SEED)
    histories = defaultdict(list)
    for name, _, state, _ in observations:
        histories[name].append(state)
    for states in histories.values():
        rng.shuffle(states)
    results = {}
    for variant, features in MODELS.items():
        design = [_design(slot, histories[n].pop() if variant == 'shuffled' else s)
                  for n, slot, s, _ in observations]
        x = np.array([[r[k] for k in features] for r in design], dtype=float)
        offset = np.array([slot[0] for _, slot, *_ in observations]) if variant != 'constant' else 0.
        penalty = np.diag([0.] + [2.]*(len(features)-1))
        beta = np.zeros(len(features))
        for _ in range(20):
            p = 1/(1 + np.exp(-(offset + x @ beta)))
            gradient = x.T @ (mass*(p-y)) + penalty @ beta
            hessian = x.T @ ((mass*p*(1-p))[:, None] * x) + penalty
            beta -= np.linalg.solve(hessian, gradient)
        assert max(abs(gradient)) < 1e-6
        results[variant] = {'weights': dict(zip(features, beta.round(12).tolist())),
                            'exposure': variant != 'constant'}
    return results


def _summarize(episodes):
    rows = list(_observations(episodes))
    def frequency(pick):
        hits = [y for _, slot, state, y in rows if pick(slot[1], state)]
        return {'hits': sum(hits), 'windows': len(hits)}
    return {
        'titles': len({n for n, *_ in episodes}), 'episodes': len(episodes),
        'static': sum(not any(y) for _, _, y in episodes),
        'all': frequency(lambda x, s: True),
        'opening': frequency(lambda x, s: x['opening']),
        'repeated': frequency(lambda x, s: x['repeated']),
        'held': frequency(lambda x, s: not x['repeated']),
        'already_moving': frequency(lambda x, s: s[0]),
        'still_quiet': frequency(lambda x, s: not s[0] and not x['opening']),
    }


def _evaluate(episodes, model):
    rows = defaultdict(lambda: defaultdict(list))
    for n, slot, state, y in _observations(episodes):
        p = _chance(slot, state, model)
        rows[n]['log_loss'].append(-log(p if y else 1-p))
        rows[n]['brier'].append((p-y)**2)
    for n, slots, ys in episodes:
        predicted = _forecast(slots, model)
        rows[n]['static_brier'].append((predicted['static']-(not any(ys)))**2)
        rows[n]['count_error'].append(abs(predicted['expected']-sum(ys)))
        rows[n]['predicted'].append(predicted['expected'])
        rows[n]['observed'].append(sum(ys))
    titles = {n: {k: mean(v) for k, v in d.items()} for n, d in rows.items()}
    aggregate = {k: mean(d[k] for d in titles.values()) for k in next(iter(titles.values()))}
    return dict(mean=aggregate, titles=titles)


def _checks():
    notes = [(53, 0, 1, True), (65, 1, 2, True), (55, 2, 3, True),
             (55, 3, 4, False), (62, 3, 4, True), (59, 4, 5, True)]
    assert _labels(50, 0, 4, notes) == [False, False, True, False]
    assert _labels(50, 0, 4, [(57, F(1, 4), 4, True)]) == [True, False, False, False]
    assert _labels(50, 0, 4, []) == [False]*4
    silent = _schedule(F(9, 2), [0, 2], '6/8')
    assert len(silent) == 5 and silent[2][1]['renewal'] and silent[4][0] == log(.5)
    assert _forecast(silent, {'weights': {}, 'exposure': False})['static'] == 1/32


def main():
    sys.path.insert(0, str(HERE))
    import pedal_data as co
    import pedal_extra as sc
    _checks()
    concerts = list(_episodes((r for r in co.couperin() if r[0].startswith('c')), co.meter))
    sonatas = list(_episodes(sc.extra(), sc.meter))
    assert len(concerts) == 28 and len(sonatas) == 13
    models = _fit(concerts + sonatas)
    held = list(_episodes(co.couperin(True), co.meter))
    assert len(held) == 37 and not ({r[0] for r in held} & {r[0] for r in concerts + sonatas})
    scores = {k: _evaluate(held, v) for k, v in models.items()}
    full, written = scores['full'], scores['written']
    wins = [n for n, r in full['titles'].items()
            if r['log_loss'] < written['titles'][n]['log_loss']]
    summary = {k: _summarize(v) for k, v in
               [('concerts', concerts), ('sonatas', sonatas), ('diagnostic', held)]}
    gate = {
        'beats_all_rivals': all(full['mean']['log_loss'] < r['mean']['log_loss']
                                for k, r in scores.items() if k != 'full'),
        'majority': 2*len(wins) > len(full['titles']),
        'static': full['mean']['static_brier'] < written['mean']['static_brier'],
        'both_outcomes': 0 < summary['diagnostic']['static'] < len(held),
    }
    cases = {'five_wholes': (20, [0, 4, 8, 12, 16], '4/4'),
             'single_whole': (4, [0], '4/4'), 'sustained': (20, [0], '4/4')}
    probes = {key: {k: forecast(*args, models[k]) for k in ('full', 'written', 'constant')}
              for key, args in cases.items()}
    sources = {path.name: sha256(path.read_bytes()).hexdigest() for path in
               (Path(__file__), Path(co.__file__), Path(sc.__file__), sc.SPLITS)}
    report = dict(seed=SEED, steps=20, ridge=2, sources=sources, archives=co.ARCHIVES | {
        'scarlatti_sonatas': sc.ARCHIVE_HASH}, summary=summary, models=models,
        diagnostic=scores, wins=wins, gate=gate, probes=probes,
        decision='review only' if all(gate.values()) else 'hold')
    REPORT.write_text(json.dumps(report, sort_keys=True, indent=2)+'\n')
    assert report == json.loads(REPORT.read_bytes())
    _read_model.cache_clear()
    for key, args in cases.items():
        expected = probes[key]['full']
        assert forecast(*args) == expected
        p = 1.
        for i in range(args[0]):
            p *= 1-probability(*args, [False]*i)
        assert abs(p-expected['static']) < 1e-10
        assert probability(*args, [False]*args[0]) is None
    print(summary)
    for k, v in scores.items():
        print(k, {j: round(value, 5) for j, value in v['mean'].items()})
    print(report['decision'], gate, wins)


if __name__ == '__main__':
    main()
