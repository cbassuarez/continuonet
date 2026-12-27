"""One reproducible score-only run. No imports from an experimental player."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path

import numpy as np

from policy import HERE, LABELS, CLOCK, contour, features, forward

ROOT = HERE.parents[2]
SOURCE = ROOT/'local/specials/cadence-data'
SPLIT = ROOT/'pretrain/specials/work-splits.json'
OUT = ROOT/'local/round022/cadence'
SEED = 22076
HIDDEN = 20
MINI = 384


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def save(path, data, compact=False):
    path.write_text(json.dumps(data, sort_keys=True, allow_nan=False, ensure_ascii=False,
                               indent=None if compact else 2, separators=(',', ':') if compact else None)+'\n')


class Dataset:
    def __init__(self, rows):
        works, source, target, down, mi, third = zip(*rows)
        self.raw = np.array(source, float)
        self.x = features(self.raw)
        self.y = np.asarray(target, int)
        self.down = np.asarray(down)
        self.mi = np.asarray(mi)
        self.third = np.asarray(third)
        self.names, self.ids, counts = np.unique(works, return_inverse=True, return_counts=True)
        self.corpora = np.array([w.split('/')[0] for w in works])
        self.losswt = 1/counts[self.ids]/len(self.names)
        self.trainwt = np.sqrt(self.losswt)
        self.trainwt /= self.trainwt.mean()
        self.summary = dict(observations=len(rows), works=len(self.names),
                            classes=np.bincount(self.y, minlength=3).tolist(),
                            descending=int(sum(self.down)), mi=int(sum(self.mi)), third=int(sum(self.third)))


def data(path, split=None):
    grouped, counts = defaultdict(list), Counter()
    for line in path.open():
        r = json.loads(line)
        w = r['work']
        fold = split[w] if split is not None else 'transfer'
        a, b = r['bass']
        down = b-a == -1 and r['bass_steps'] == -1
        for i, (x, y) in enumerate(r['upper']):
            counts['opportunities'] += 1
            if r['meter'] is None or r['beat'] is None:
                counts['unknown_meter_or_beat'] += 1
                continue
            if not r['continuous'][i] or x <= a or y <= b:
                counts['excluded'] += 1
                continue
            keys = r['path'][i]
            assert keys[0] == x and keys[-1] == y and len(keys) == len(r['offsets'][i])
            mi = down and (x-a)%12 == 9 and y-x == 2
            third = down and (x-a)%12 == 4 and y-x in (-1, -2)
            grouped[fold].append((w, [a,b,x,y,*r['dur'],r['meter'],r['beat']], contour(keys),
                                  down, mi, third))
    parts = {k: Dataset(rows) for k, rows in grouped.items()}
    for k, d in parts.items():
        for j, other in parts.items():
            assert k == j or set(d.names).isdisjoint(other.names)
    return parts, dict(file=path.name, sha256=digest(path), counts=dict(counts),
                       groups={k:d.summary for k,d in parts.items()})


def gradient(theta, x, y, weights):
    probs, h = forward(theta, x)
    j = np.arange(len(x))
    loss = -(np.log(probs[j, y]) @ weights) / len(x)
    probs[j, y] -= 1
    dz = probs * (weights[:,None]/len(x))
    da = (dz @ theta[2].T) * (1 - h*h)
    return loss, [x.T @ da, da.sum(axis=0), h.T @ dz, dz.sum(axis=0)]


def initial(width):
    rng = np.random.default_rng(SEED)
    return [rng.normal(size=(width, HIDDEN))/math.sqrt(width), np.zeros(HIDDEN),
            rng.normal(size=(HIDDEN, 3))/math.sqrt(HIDDEN), np.zeros(3)]


def gradient_check(dataset):
    theta = initial(dataset.x.shape[1])
    batch = dataset.x[:17], dataset.y[:17], dataset.trainwt[:17]
    _, grads = gradient(theta, *batch)
    checks = []
    for p, g in zip(theta, grads):
        for j in {0, p.size//2, p.size-1}:
            orig, step = p.flat[j], 1.e-5
            p.flat[j] = orig + step
            pos = gradient(theta, *batch)[0]
            p.flat[j] = orig - step
            neg = gradient(theta, *batch)[0]
            p.flat[j] = orig
            checks.append(abs(g.flat[j] - (pos-neg)/(2*step)))
    assert max(checks) < 1.e-7
    return {'entries': len(checks), 'max_abs_error': float(max(checks))}


def fit(d, name, epochs, lr, traces, parent=None, clock=False, shuffle=False):
    tr, dev = d['train'], d['dev']
    width = CLOCK if clock else tr.x.shape[1]
    theta = [p.copy() for p in parent] if parent else initial(width)
    m, v = ([np.zeros_like(p) for p in theta] for _ in range(2))
    rng = np.random.default_rng(SEED)
    target = np.random.default_rng(9911).permutation(tr.y) if shuffle else tr.y
    best, bestloss, step = None, math.inf, 0
    history = []
    def loss(group, targets):
        p = forward(theta, group.x[:, :width])[0]
        return float(-np.log(p[np.arange(len(targets)), targets]) @ group.losswt)
    for epoch in range(1, epochs+1):
        perm = rng.permutation(len(tr.y))
        for start in range(0, len(perm), MINI):
            idx = perm[start:start+MINI]
            _, grads = gradient(theta, tr.x[idx,:width], target[idx], tr.trainwt[idx])
            step += 1
            for p, g, mu, var in zip(theta, grads, m, v):
                mu[:] = .9*mu + .1*g
                var[:] = .999*var + .001*g*g
                p -= lr * (mu/(1-.9**step)/(np.sqrt(var/(1-.999**step))+1e-8) + .002*p)
        val = loss(dev, dev.y)
        history.append([epoch, loss(tr,target), val])
        if val < bestloss:
            bestloss, best_epoch = val, epoch
            best = [p.copy() for p in theta]
    traces[name] = dict(selected=best_epoch, train_dev=history, lr=lr)
    return best


def evaluate(d, models, constant, name, works):
    probs = {tag: forward(par, d.x[:, :len(par[0])])[0] for tag,par in models.items()}
    probs['prior'] = np.broadcast_to(constant, (len(d.y),3))
    y = d.y
    losses = np.column_stack([-np.log(p[np.arange(len(y)), y]) for p in probs.values()])
    brier = np.column_stack([(p[:,0]-(y == 0))**2 for p in probs.values()])
    table = {}
    def group(tag, mask):
        if not mask.any():
            return
        ids = d.ids[mask]
        counts = np.bincount(ids)
        n = int(np.count_nonzero(counts))
        by = np.column_stack([np.bincount(ids, weights=c)/np.maximum(counts, 1)
                             for c in losses[mask].T])
        active = by[counts > 0]
        weights = 1/counts[ids]/n
        metrics = dict(n=len(ids), works=n, classes=np.bincount(y[mask], minlength=3).tolist(),
            nats=dict(zip(probs, active.mean(axis=0).round(7).tolist())),
            brier_any=dict(zip(probs, (weights@brier[mask]).round(7).tolist())))
        cols = list(probs)
        for model in ('adapted', 'frozen'):
            delta = active[:,cols.index(model)]-active[:,cols.index('clock')]
            boot = np.random.default_rng(SEED).choice(delta,(2000, n)).mean(axis=1)
            metrics[model+'_vs_clock'] = dict(wins=int(sum(delta<0)), losses=int(sum(delta>0)),
                work_resample95=np.quantile(boot,[.025,.975]).round(7).tolist())
        table[tag] = metrics
        if tag == 'descending':
            works[name] = {str(d.names[i]):dict(n=int(counts[i]), nats=dict(zip(probs, by[i].round(7).tolist())))
                           for i in np.where(counts)[0]}
    group('all', np.ones(len(y),bool))
    group('descending', d.down)
    group('sixth_up_two', d.mi)
    group('third_falls_one_or_two', d.third)
    for corpus in np.unique(d.corpora):
        group('descending_'+str(corpus), d.down & (d.corpora == corpus))
    return table


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    folds = json.loads(SPLIT.read_text())
    inputs = {}
    report = dict(seed=SEED, split=digest(SPLIT), labels=LABELS, plan=digest(HERE/'PLAN.md'),
                  hidden=HIDDEN, batch=MINI, numpy=np.__version__, inputs=inputs, epochs={})
    pre, inputs['other'] = data(SOURCE/'other.jsonl', folds)
    fine, inputs['rows'] = data(SOURCE/'rows.jsonl', folds)
    report['gradient'] = gradient_check(pre['train'])
    trace = report['epochs']
    frozen = fit(pre, 'frozen', 12, .006, trace)
    adapted = fit(fine, 'adapted', 10, .0025, trace, frozen)
    scratch = fit(fine, 'scratch', 10, .006, trace)
    clock_base = fit(pre, 'clock_base', 12, .006, trace, clock=True)
    clock = fit(fine, 'clock', 10, .0025, trace, clock_base, clock=True)
    noise_base = fit(pre, 'noise_base', 12, .006, trace, shuffle=True)
    noise = fit(fine, 'shuffled', 10, .0025, trace, noise_base, shuffle=True)
    models = dict(adapted=adapted, frozen=frozen, scratch=scratch, clock=clock, shuffled=noise)
    prior = np.bincount(fine['train'].y, weights=fine['train'].losswt)
    bywork = {}
    dev = report['dev'] = evaluate(fine['dev'], models, prior, 'dev', bywork)
    chosen = min(('frozen','adapted'), key=dev['descending']['nats'].get)
    # Freeze selection before computing the held and external summaries.
    weights = dict(selected=chosen, labels=LABELS, prior=prior.tolist(), models={
        name:[v.round(10).tolist() for v in p] for name, p in models.items()
        if name in ('adapted','frozen','clock')})
    save(HERE/'weights.json',weights,True)
    identity = json.loads((HERE/'weights.json').read_text())
    for name, serialized in identity['models'].items():
        x = fine['test'].x[:, :len(serialized[0])]
        replay = [np.asarray(p) for p in serialized]
        np.testing.assert_allclose(forward(models[name], x)[0],forward(replay, x)[0],atol=1e-8)
        models[name] = replay
    held = report['test'] = evaluate(fine['test'],models,prior,'test',bywork)
    loss = held['descending']['nats']
    report['selection'] = dict(dev_selected=chosen,
        held_pass=all(loss[chosen] < loss[r] for r in ('prior','clock','shuffled')),
        adaptation_beats_frozen=loss['adapted'] < loss['frozen'],
        adaptation_beats_target_only=loss['adapted'] < loss['scratch'])
    del pre, fine
    for source in ('crim','peri','dowland'):
        transfer, inputs[source] = data(SOURCE/(source+'.jsonl'))
        report[source] = evaluate(transfer['transfer'], models, prior, source, bywork)
    report.update(weights=digest(HERE/'weights.json'),fit=digest(HERE/'fit.py'))
    save(HERE/'work-loss.json',bywork)
    save(HERE/'checks.json',report)
    print(report['selection'])
    print(json.dumps(held['descending'],indent=2))


if __name__ == '__main__':
    main()
