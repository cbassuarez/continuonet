"""Frozen ranking study. Run with .venv/bin/python -B pretrain/round023/practice/fit.py"""
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import numpy as np
import practice23 as model

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LOCAL = ROOT / 'local'
DATA = LOCAL / 'rhythm/micro-05'
OUT = LOCAL / 'round023/practice'
PLAN = '3bc6029924995f24297a9481f8a6d5705f1489c5aae37373b1308d016373b294'
CELLS = 'f1c8b110225027a091f315f7f8b1d6b69f0de8f2bb3b4a79abab0c502368da03'
SPLITS = {1: 'train', 2: 'train', 3: 'train', 4: 'dev', 5: 'test'}
ARMS = {'lottery': (), 'time': (0,), 'phase': (1, 2), 'joint': (0, 1, 2),
        'context': tuple(range(6)), 'shuffled': tuple(range(6))}
AMOUNTS = (.25, .50, .75)
SEEDS = range(23000, 23256)


def digest(path):
    with path.open('rb') as f:
        h = sha256()
        for data in iter(lambda: f.read(1 << 20), b''):
            h.update(data)
        return h.hexdigest()


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=1,
                               default=lambda v: v.tolist()) + '\n')


def load():
    source = DATA / 'performance/cells.jsonl'
    log = json.loads((source.parent / 'audit.json').read_text())
    assert digest(source) == log['cells_sha256'] == CELLS
    for path, expected in log['sha256'].items():
        assert digest(ROOT / path) == expected, path
    takes = defaultdict(list)
    excluded = Counter()
    for r in map(json.loads, source.open()):
        assert r['split'] == SPLITS[r['work']]
        if r['multi']:
            excluded[r['work']] += 1
            continue
        x = model.features(r['written'], r['quarter_offset'], r['meter'], r['marked'], r['bass_motion'])
        assert tuple(x[1:3]) == (r['downbeat'], r['pulse'])
        r['x'] = x
        takes[r['work'], r['player'], r['take']].append(r)
    assert len(takes) == 175 and sum(excluded.values()) == 1370
    for rows in takes.values():
        rows.sort(key=lambda r: r['position'])
        assert len(set(r['position'] for r in rows)) == len(rows)
    return takes, dict(excluded), log['sha256']


def data(rows, target):
    x = np.array([r['x'] for r in rows], dtype=float)
    y = np.array([r[target] for r in rows], dtype=bool)
    return x, y


def differences(x, y):
    return (x[y, None, :] - x[~y][None, :, :]).reshape(-1, x.shape[1])


def balanced(groups):
    """Mass by work, player within work, then contributing take within player."""
    takes = Counter((w, p) for w, p, t in groups)
    players = Counter(w for w, p in takes)
    return {key: 1 / (len(players) * players[key[0]] * takes[key[:2]]) for key in groups}


def train(takes, drop=None):
    rng = np.random.default_rng(23051)
    pairs, permuted = {}, {}
    for key, rows in sorted(takes.items()):
        w, player, take = key
        if SPLITS[w] != 'train':
            continue
        x, y = data(rows, 'mobile')
        alt = rng.permutation(y)
        if player == drop or not y.any() or y.all():
            continue
        pairs[key] = differences(x, y)
        permuted[key] = differences(x, alt)
    weights = balanced(pairs)
    wt = np.concatenate([np.full(len(d), weights[k] / len(d)) for k, d in pairs.items()])
    assert abs(wt.sum() - 1) < 1e-10
    result = {}
    for name, cols in ARMS.items():
        v = np.zeros(len(model.FEATURES))
        if cols:
            source = permuted if name == 'shuffled' else pairs
            a = np.concatenate(list(source.values()))[:, cols]
            b = np.zeros(a.shape[1])
            for _ in range(20):
                p = 1 / (1 + np.exp(a @ b))
                g = .1 * b - a.T @ (wt * p)
                h = .1 * np.eye(len(b)) + (a.T * (wt * p * (1 - p))) @ a
                b -= np.linalg.solve(h, g)
            assert np.max(abs(g)) < 1e-10
            v[list(cols)] = b
        result[name] = v
    return result


@lru_cache(maxsize=160)
def draws(n):
    u = np.stack([np.random.default_rng([s, 5]).random(n) for s in SEEDS])
    q = np.log1p(-u) - np.log(np.maximum(u, np.nextafter(0., 1.)))
    sizes = np.array([(u < a).sum(axis=1) for a in AMOUNTS])
    return q, sizes


def recall(scores, y):
    q, sizes = draws(len(y))
    order = np.argsort(-(q + scores), axis=1, kind='stable')
    totals = np.concatenate([np.zeros((len(SEEDS), 1)), np.cumsum(y[order], axis=1)], axis=1)
    successes = totals[np.arange(len(SEEDS)), sizes]
    return np.mean(successes / y.sum(), axis=1)


def score(x, y, params, budget):
    diff = differences(x, y)
    out = {}
    for name, v in params.items():
        z = diff @ v
        row = [np.logaddexp(0, -z).mean(), (np.sign(z).mean() + 1) / 2]
        if budget:
            r = recall(x @ v, y)
            row.extend([r.mean(), *r])
        out[name] = row
    return out


def summarize(bytake):
    if not bytake:
        return {}
    mass = balanced(bytake)
    keys = ['loss', 'auc', 'recall', 'r25', 'r50', 'r75']
    return {name: dict(zip(keys, sum(np.array(bytake[k][name]) * w for k, w in mass.items())))
            for name in ARMS}


def evaluate(takes, params, target='mobile', subset='all', budget=False, cross=False):
    detail = {}
    counts = Counter()
    players = defaultdict(Counter)
    for key, rows in sorted(takes.items()):
        w, player, t = key
        if subset == 'host':
            rows = [r for r in rows if r['hosts']]
        if subset == 'manual':
            rows = [r for r in rows if r['source'] != 'auto']
        if not rows:
            continue
        x, y = data(rows, target)
        n = int(y.sum())
        used = int(0 < n < len(y))
        addition = dict(takes=1, spans=len(y), positive=n, ranked_takes=used, pairs=n * (len(y) - n))
        counts.update(addition)
        players[player].update(addition)
        if used:
            detail[key] = score(x, y, params[player] if cross else params, budget)
    stats = summarize(detail)
    people = {p: dict(counts=dict(c), scores=summarize({k: v for k, v in detail.items() if k[1] == p}))
              for p, c in players.items()}
    return dict(counts=dict(counts), scores=stats, people=people)


def budgets(takes):
    audit = []
    for key, rows in sorted(takes.items()):
        _, y = data(rows, 'mobile')
        _, sizes = draws(len(rows))
        audit.append(dict(work=key[0], player=key[1], take=key[2], size=len(rows), positives=int(y.sum()),
                          kept_per_amount_seed=sizes))
    return audit


def choose(bywork):
    gates = {}
    for name in ('context', 'joint', 'time', 'phase'):
        rivals = ['lottery', 'shuffled']
        if name in ('context', 'joint'):
            rivals += ['time', 'phase']
        if name == 'context':
            rivals += ['joint']
        checks = {}
        for w in (4, 5):
            main = bywork[w]['mobile']['scores']
            strict = bywork[w]['compact']['scores']
            people = [p['scores'] for p in bywork[w]['without_player']['people'].values() if p['scores']]
            wins = sum(int(p[name]['loss'] < p['lottery']['loss']) for p in people)
            checks[w] = dict(pair={k: bool(main[name]['loss'] < main[k]['loss']) for k in rivals},
                            recall=bool(main[name]['recall'] > main['lottery']['recall']),
                            compact=bool(strict[name]['loss'] < strict['lottery']['loss']),
                            wins=wins, people=len(people), majority=wins * 2 > len(people))
        ok = all(all(c['pair'].values()) and c['recall'] and c['compact'] and c['majority']
                 for c in checks.values())
        gates[name] = dict(passed=ok, checks=checks)
    simple = sorted(('time', 'phase'), key=lambda k: bywork[4]['mobile']['scores'][k]['loss'])
    choice = next((k for k in ('context', 'joint', *simple) if gates[k]['passed']), 'lottery')
    return choice, gates


def main():
    assert digest(HERE / 'PLAN.md') == PLAN
    OUT.mkdir(exist_ok=True, parents=True)
    takes, excluded, hashes = load()
    weights = train(takes)
    players = sorted({k[1] for k in takes})
    without = {p: train(takes, p) for p in players}
    bywork = {}
    for w in SPLITS:
        group = {k: v for k, v in takes.items() if k[0] == w}
        bywork[w] = dict(mobile=evaluate(group, weights, budget=True),
                         compact=evaluate(group, weights, target='compact'),
                         host=evaluate(group, weights, subset='host'),
                         manual=evaluate(group, weights, subset='manual'),
                         without_player=evaluate(group, without, cross=True))
    choice, gates = choose(bywork)
    freeze = dict(component='practice23', plan=PLAN, cells=CELLS,
                  features=model.FEATURES, selected=choice, weights=weights[choice])
    save(HERE / 'practice23.json', freeze)
    save(OUT / 'kept.json', dict(seeds=[SEEDS.start, SEEDS.stop - 1], amounts=AMOUNTS, rows=budgets(takes)))
    save(OUT / 'detail.json', dict(works=bywork, without_player_weights=without))
    summary = {w: {k: {i: v for i, v in row.items() if i != 'people'} for k, row in results.items()}
               for w, results in bywork.items()}
    for w, results in bywork.items():
        summary[w]['without_player']['players'] = {
            p: {name: row['loss'] for name, row in stats['scores'].items()}
            for p, stats in results['without_player']['people'].items()}
    save(HERE / 'study.json', dict(**freeze, arms=weights, gates=gates, splits=SPLITS, excluded=excluded,
                                  works=summary, sources=hashes,
                                  scripts={i: digest(HERE / i) for i in ('fit.py', 'practice23.py')},
                                  details={i: digest(OUT / i) for i in ('kept.json', 'detail.json')}))
    print('selected', choice)
    for w in (4, 5):
        for name, row in bywork[w]['mobile']['scores'].items():
            print(w, name, [round(float(v), 4) for v in row.values()])


if __name__ == '__main__':
    main()
