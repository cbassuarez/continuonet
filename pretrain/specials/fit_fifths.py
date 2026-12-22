from pathlib import Path
from collections import Counter, defaultdict
from hashlib import sha256
import argparse
import math
import json
import numpy as np
import fifths
from fit_steps import HERE, DATA, SEED, save


def read(path):
    return [r for r in map(json.loads, path.open()) if r['primary_fifth'] and not r['figbass']]


def vector(r):
    return fifths.features(r['approach'], *r['dur'], r['beat'], r['meter'], r['prev_figbass']=='6')


def target(r):
    return {'HC':1, 'PAC':2, 'IAC':2}.get(r['cadence'], 0)


def fit(rows, clock=False, noise=False):
    x = np.array([vector(r) for r in rows])
    if clock:
        x[:,5:] = 0.
    y = np.eye(3)[[target(r) for r in rows], 1:]
    if noise:
        np.random.default_rng(3462).shuffle(y)
    # Multinomial logistic fit with one reference class. Fixed regularization.
    w = np.zeros((2, x.shape[1]))
    ridge = np.full_like(w, 2.)
    ridge[:,0] = .05
    for _ in range(30):
        z = np.column_stack((np.zeros(len(x)), x @ w.T))
        e = np.exp(z-z.max(axis=1, keepdims=True))
        p = (e/e.sum(axis=1, keepdims=True))[:,1:]
        d = (p-y).T @ x + w*ridge
        h = np.block([[x.T @ (x * (p[:,i]*((i==j)-p[:,j]))[:,None])
                      for j in range(2)] for i in range(2)])
        step = np.linalg.solve(h + np.diag(ridge.ravel()), d.ravel()).reshape(w.shape)
        w -= step
        if np.max(np.abs(step)) < 1.e-7:
            break
    return dict(weights=w.tolist())


def test(rows, models):
    by = defaultdict(list)
    for r in rows:
        by[r['work']].append([-math.log(list(fifths.predict(vector(r), m).values())[target(r)]) for m in models])
    return dict(n=len(rows), works=len(by), labels=Counter(r['cadence'] or 'unmarked' for r in rows),
                minor=Counter(r['cadence'] or 'unmarked' for r in rows if r['quality']=='m'),
                improved=sum(bool(np.mean(xs, axis=0)[0] > np.mean(xs, axis=0)[1]) for xs in by.values()),
                nats=np.mean([x for xs in by.values() for x in xs], axis=0).round(6).tolist(),
                work_nats=np.mean([np.mean(xs, axis=0) for xs in by.values()], axis=0).round(6).tolist())


def run(data, out):
    folds = json.loads((out/'work-splits.json').read_text())
    paths = [data/'tonal.jsonl', data/'tonal-dev.jsonl']
    rows = read(paths[0])
    report = dict(sources={p.name:sha256(p.read_bytes()).hexdigest() for p in paths},
                  order=['clock', 'approach', 'shuffled'], folds={})
    names = sorted({r['work'] for r in rows if r['corpus']=='scarlatti'},
                   key=lambda w: sha256((SEED + w).encode()).digest())
    for i, name in enumerate(names):
        folds[name] = 'test' if i < 3 else 'dev' if i < 6 else 'train'
    folds.update({'peri/Euridice':'train', 'couperin/art_de_toucher':'dev'})
    sets = defaultdict(list)
    for r in rows:
        report['folds'][r['work']] = folds[r['work']]
        sets[folds[r['work']]].append(r)
    sets['external'] = read(paths[1])
    assert not {r['work'] for r in sets['external']} & report['folds'].keys()
    train = sets['train']
    model = fit(train)
    save(out/'fifths.json', model)
    models = [fit(train, clock=True), json.loads((out/'fifths.json').read_text()), fit(train, noise=True)]
    for split, rs in sets.items():
        report[split] = test(rs, models)
        print(split, report[split])
    model['use_for_weighting'] = all(report[k]['nats'][1] < min(report[k]['nats'][::2])
                                     for k in ('test', 'external'))
    save(out/'fifths.json', model)
    save(out/'fifth-checks.json', report)


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--data', type=Path, default=DATA)
    cli.add_argument('--out', type=Path, required=True)
    args = cli.parse_args()
    run(args.data, args.out)
