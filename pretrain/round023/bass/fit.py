"""One frozen ACoRD gate study. No generated notes or package imports."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import json
import sys
import numpy as np
import bass23 as runtime

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / 'local/round023/bass'
sys.path.insert(0, str(ROOT / 'pretrain/microrhythm'))
import placement_performance as source

PINS = {
    'pretrain/round023/bass/PLAN.md': '37c05cb56b4efeff2056feb1fceb0c6378c7743ce5915becf990f25840072ab6',
    'local/work/acord.zip': '4cb6efca4bb28b596aa97934e41084909b1fd7bb43e2caa0c11f1e9e04dbfe8c',
    'local/work/aligned.json': 'ba605458b160fabceb1692aaa047043f9b1a34dab3abdd76b483834e6a6a3c7f',
    'pretrain/microrhythm/pair_scan.py': '565b2c989e3f1cc85263ce244ef017412c1da7f85f87ee974c649d3ca5f8b3b2',
    'player/align.py': 'cd5e7578e85f2f32db9ce0349c51e2f8225802116704a3ee65fee9932bd7ba20',
    'player/legacy/score.py': '31dc359e9392627590831679d3b958e5d1407ba4b353311b52a1d8633fdd2647',
    'player/corpus.py': '5b50d92d4b4f39f34fec3351490c07cb7409eff9e99eb52fceb85a04312799ec',
    'pretrain/microrhythm/placement_performance.py': 'caaf6890a3f14801bcec4b8684336a2a23d8c4db2af33e89ff4a2902b4bd93d8',
}
K = len(runtime.EDGES) - 1
ARMS = list(runtime.WIDTH)
HISTORY = ['recent', 'two', 'four']


def write(path, data):
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False, allow_nan=False,
                               default=lambda v: v.tolist()) + '\n')


def load():
    for key, expected in PINS.items():
        assert sha256((ROOT / key).read_bytes()).hexdigest() == expected, key
    takes = source.read(source.ALIGNED)
    raw = source.align.readzip(source.ZIP)[1]
    scores = source.scores(source.ZIP)
    bars, signatures = source.bar_map(source.ZIP), source.signatures()[0]
    rows = []
    audit = defaultdict(Counter)
    assert len(takes) == len(raw) == 175
    for take in takes:
        w, p, t = tag = (take['piece'], take['player'], take['take'])
        seq = scores[w]
        ids, times = source.verified(seq, take['groups'], raw[tag])
        spans = dict(source.spans(seq, times))
        tally = audit[w]
        tally.update(takes=1, terminal=1)
        previous = []
        for i, e in enumerate(seq[:-1]):
            if i not in spans:
                reason = ('missing' if times[i] is None or times[i+1] is None else 'rest'
                          if e['on'] + e['d'] != seq[i+1]['on'] else 'tempo')
                tally[reason] += 1
                previous.clear()
                continue
            a, b, q, d = spans[i]
            bass, start, dur = raw[tag][ids[i]]
            assert (bass, start) == (e['b'], a)
            interval = round(b * 1e6) - round(a * 1e6)
            release = round(dur * 1e6)
            assert interval > 0
            if release <= 0:
                tally['bad_duration'] += 1
                previous.clear()
                continue
            following = seq[i+1]['b']
            bar, beat, _ = source.metric(bars[w], q)
            n, den = signatures[w, bar]
            meter = f'{n}/{den}'
            x = runtime.features(d, beat, meter, bass, following, previous)
            gate = min(release, interval) / interval
            tally.update(used=1, overlap=int(release > interval), exactly=int(release == interval),
                         short=int(gate < .25), manual=int(take['source'] != 'auto'))
            rows.append(dict(work=w, player=p, take=t, pos=i, manual=take['source'] != 'auto',
                             written=d, beat=beat, meter=meter, bass=bass, motion=following-bass,
                             x=x, gate=gate, y=runtime.classify(gate), history=len(previous)))
            previous = (previous + [gate])[-4:]
    assert len(rows) == 16122
    return rows, dict(audit)


def shuffled(rows):
    """Derange entire histories among takes, matching score, player and available lags."""
    groups = defaultdict(list)
    for i, r in enumerate(rows):
        groups[r['work'], r['player'], r['pos'], r['history']].append(i)
    ids = np.arange(len(rows))
    rng = np.random.default_rng(23052)
    for key in sorted(groups):
        ix = groups[key]
        if len(ix) > 1 and key[-1]:
            perm = rng.permutation(ix)
            ids[perm] = np.roll(perm, 1)
    x = np.array([r['x'] for r in rows], float)
    assert np.array_equal(x[:, :7], x[ids, :7])
    return ids


def mass(rows, ix):
    keys = [(rows[i]['work'], rows[i]['player'], rows[i]['take']) for i in ix]
    counts = Counter(keys)
    takes = Counter((w, p) for w, p, t in counts)
    players = Counter(w for w, p in takes)
    weights = np.array([1 / (counts[w,p,t] * takes[w,p] * players[w] * len(players)) for w,p,t in keys])
    assert abs(weights.sum() - 1) < 1.e-10
    return weights


def probabilities(z):
    ex = np.exp(z - z.max(axis=1, keepdims=True))
    return ex / ex.sum(axis=1, keepdims=True)


def optimize(x, y, wt):
    """Full-batch inverse BFGS with Armijo search and a gradient convergence check."""
    target = np.eye(K)[y]
    penalty = np.full((x.shape[1], 1), .003)
    penalty[0] = .0001
    index = np.arange(len(y))
    def objective(v):
        b = v.reshape(x.shape[1], K)
        p = probabilities(x @ b)
        loss = -wt @ np.log(p[index, y]) + .5 * np.sum(penalty * b**2)
        gradient = x.T @ ((p - target) * wt[:, None]) + penalty * b
        return loss, gradient.ravel()
    init = np.zeros((x.shape[1], K))
    init[0] = np.log(np.maximum(wt @ target, 1e-8))
    init[0] -= init[0].mean()
    v = init.ravel()
    inv = np.eye(len(v)) * 5
    f, g = objective(v)
    for iteration in range(250):
        if np.max(abs(g)) < 2e-8:
            return v.reshape(x.shape[1], K), iteration
        step = -(inv @ g)
        for _ in range(30):
            value, grad = objective(v + step)
            if value <= f + .0001 * (step @ g):
                break
            step *= .5
        else:
            raise ArithmeticError('line search')
        delta = grad - g
        change = step @ delta
        if change > 1.e-18:
            d = inv @ delta
            inv += ((1 + delta @ d / change) * np.outer(step, step)
                    - np.outer(d, step) - np.outer(step, d)) / change
        v, f, g = v + step, value, grad
    raise ArithmeticError('gradient tolerance')


def fit(rows, x, y, perm, train):
    wt = mass(rows, train)
    center = wt @ x[train]
    scale = np.maximum(.2, np.sqrt(wt @ (x[train] - center)**2))
    z = np.column_stack((np.ones(len(x)), (x - center) / scale))
    coeff, iterations, predictions = {}, {}, {}
    for arm, n in runtime.WIDTH.items():
        inputs = z[perm] if arm == 'shuffled' else z
        b, iterations[arm] = optimize(inputs[train,:n+1], y[train], wt)
        full = np.zeros((K, z.shape[1]))
        full[:, :n+1] = b.T
        coeff[arm] = full
        # Shuffled training is evaluated against natural inputs, separately
        # from frozen natural weights evaluated against shuffled histories.
        predictions[arm] = probabilities(z @ full.T)
        if arm in HISTORY:
            predictions[arm + '_permuted'] = predictions[arm][perm]
    return dict(center=center, scale=scale, weights=coeff), predictions, iterations


def calibration(p, truth, wt, edges):
    bins = np.searchsorted(edges[1:-1], p, side='right')
    errors, rows = 0., []
    for j in range(len(edges) - 1):
        group = bins == j
        if group.any():
            w = wt[group] / wt[group].sum()
            predicted, observed = w @ p[group], w @ truth[group]
            errors += wt[group].sum() * abs(predicted - observed)
            rows.append([edges[j], edges[j+1], int(group.sum()), predicted, observed])
    return errors, rows


def evaluate(p, y, wt, details=False):
    forecast = p.cumsum(axis=1)[:, :-1]
    labels = y[:, None] <= np.arange(K-1)
    short = y == 0
    acc = p.argmax(axis=1) == y
    tail_ece, tail = calibration(p[:, 0], short, wt, [0,.01,.025,.05,.1,.2,.4,.7,1])
    top_ece, top = calibration(p.max(axis=1), acc, wt, np.arange(11)/10)
    out = dict(nll=-wt @ np.log(p[np.arange(len(y)), y]),
               rps=wt @ np.mean((forecast-labels)**2, axis=1), accuracy=wt @ acc,
               short_forecast=wt @ p[:,0], short_observed=wt @ short,
               short_brier=wt @ (short - p[:,0])**2, short_ece=tail_ece, top_ece=top_ece)
    if details:
        out.update(short_bins=tail, top_bins=top, distribution=wt @ p, observed=wt @ np.eye(K)[y])
    return out


def report(rows, y, predictions, ix, details=False):
    wt = mass(rows, ix)
    return dict(n=len(ix), scores={arm:evaluate(p[ix], y[ix], wt, details)
                                  for arm,p in predictions.items()})


def exposure(rows, train, weights):
    counts = defaultdict(Counter)
    ranges = {}
    groups = [rows[i] for i in train]
    for r in groups:
        keys = runtime.support_keys(r['written'], *r['x'][1:3], r['motion'])
        for k, v in keys.items():
            counts[k][v] += 1
    for name, key in [('duration','written'),('interval','motion'),('bass','bass')]:
        ranges[name] = [min(r[key] for r in groups), max(r[key] for r in groups)]
    centers = []
    for j in range(K):
        ys = [(w, r['gate']) for r,w in zip(groups, weights) if r['y'] == j]
        centers.append(sum(w*g for w,g in ys) / sum(w for w,g in ys))
    return dict(counts=counts, bounds=ranges, representatives=centers)


def select(results):
    gates = {}
    for j, arm in enumerate(ARMS):
        if arm in ('pooled','shuffled'):
            continue
        ref = 'pitch' if arm in HISTORY else 'pooled'
        rivals = ARMS[:j] + (['shuffled', arm + '_permuted'] if arm in HISTORY else [])
        checks = {}
        for w in (4, 5):
            scores = results[w]['all']['scores']
            players = results[w]['disjoint_players']
            wins = sum(int(p[arm] < p[ref]) for p in players.values())
            checks[w] = dict(lower_nll={a:bool(scores[arm]['nll'] < scores[a]['nll']) for a in rivals},
                             lower_rps=bool(scores[arm]['rps'] < scores['pooled']['rps']),
                             wins=wins, against=ref, majority=wins * 2 > len(players))
        passed = all(all(c['lower_nll'].values()) and c['lower_rps'] and c['majority']
                     for c in checks.values())
        gates[arm] = dict(passed=passed, checks=checks)
    choice = next((a for a in reversed(gates) if gates[a]['passed']), 'pooled')
    return choice, gates


def compact(results, choice):
    """Retain per-player losses and calibration for the selected arm."""
    metrics = ('nll', 'rps', 'short_forecast', 'short_observed',
               'short_brier', 'short_ece', 'top_ece')
    out = {}
    for w, panels in results.items():
        out[w] = {}
        for name, panel in panels.items():
            if name not in ('all', 'manual', 'full_matched', 'disjoint'):
                out[w][name] = panel
                continue
            keep = metrics if name == 'all' else ('nll',)
            reduced = {}
            for arm, scores in panel['scores'].items():
                if name == 'all' and arm == choice:
                    reduced[arm] = scores
                else:
                    reduced[arm] = {k: v for k, v in scores.items() if k in keep}
            out[w][name] = dict(n=panel['n'], scores=reduced)
    return out


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    rows, audit = load()
    perm = shuffled(rows)
    x = np.array([r['x'] for r in rows])
    y = np.array([r['y'] for r in rows])
    work = np.array([r['work'] for r in rows])
    player = np.array([r['player'] for r in rows])
    train = np.flatnonzero(work <= 3)
    assert np.array_equal(work[perm], work) and np.array_equal(player[perm], player)
    params, pred, iters = fit(rows,x,y,perm,train)
    disjoint = {k:np.full_like(v, np.nan) for k,v in pred.items()}
    all_iters = {'full':iters}
    for p in sorted(set(player)):
        index = player == p
        subset = np.flatnonzero((work <= 3) & ~index)
        _, fold, all_iters[str(p)] = fit(rows,x,y,perm,subset)
        for k, probs in fold.items():
            disjoint[k][index] = probs[index]
    results = {}
    for w in range(1,6):
        ix = np.flatnonzero(work == w)
        manual = np.array([i for i in ix if rows[i]['manual']])
        full = np.array([i for i in ix if rows[i]['history'] == 4 and perm[i] != i])
        people = {}
        for p in sorted(set(player)):
            group = ix[player[ix] == p]
            people[str(p)] = {k:v['nll'] for k,v in report(rows,y,disjoint,group)['scores'].items()}
        results[w] = dict(all=report(rows,y,pred,ix,True),manual=report(rows,y,pred,manual),
                          full_matched=report(rows,y,pred,full),disjoint=report(rows,y,disjoint,ix),
                          disjoint_players=people, changed_histories=int(np.sum(perm[ix] != ix)),
                          positions=len(set(rows[i]['pos'] for i in ix)))
    choice, gates = select(results)
    test = dict(version=23, pins=PINS, features=runtime.FEATURES, edges=runtime.EDGES, **params,
                **exposure(rows,train,mass(rows,train)), selected=choice,
                passed={a:g['passed'] for a,g in gates.items()}, promotion=False)
    write(HERE/'bass23.json',test)
    write(OUT/'diagnostics.json',dict(works=results, iterations=all_iters))
    summary = compact(results, choice)
    write(HERE/'study.json',dict(selected=choice,promotion=False,gates=gates,audit=audit,works=summary,
                                 model_sha256=sha256((HERE/'bass23.json').read_bytes()).hexdigest(),
                                 diagnostics_sha256=sha256((OUT/'diagnostics.json').read_bytes()).hexdigest()))
    print(choice,test['passed'],test['bounds'])
    for w in (4,5):
        print(w, {a:round(m['nll'],5) for a,m in results[w]['all']['scores'].items()})


if __name__ == '__main__':
    main()
