from collections import Counter
from hashlib import sha256
import argparse
import json
from pathlib import Path
import numpy as np
import thirds
from fit_steps import HERE, DATA, save


def vector(r):
    return thirds.features(r['global_minor'], r['approach'], *r['dur'], r['meter'],
                           r['beat'], r['prev_figbass']=='6', r['following'])


def train(rows, count=14, shuffle=False):
    x = np.array([vector(r) for r in rows])
    x[:,count:] = 0
    y = np.array([r['third']=='m' for r in rows])
    if shuffle:
        np.random.default_rng(1987).shuffle(y)
    w = np.zeros(x.shape[1])
    l = np.eye(len(w))*4
    l[0,0] = .05
    for _ in range(25):
        p = 1/(1+np.exp(-x@w))
        delta = np.linalg.solve((x.T*(p*(1-p)))@x+l, x.T@(p-y)+l@w)
        w -= delta
        if np.max(np.abs(delta)) < 1e-7:
            break
    return w.tolist()


def test(rows, fits):
    def loss(rs):
        if not rs:
            return None
        probs = np.array([[thirds.probability(vector(r), t) for t in fits] for r in rs])
        y = np.array([r['third']=='m' for r in rs])[:,None]
        return (-np.log(np.where(y, probs, 1-probs)).mean(axis=0)).round(6).tolist()
    names = {r['work'] for r in rows}
    groups = [loss([r for r in rows if r['work']==w]) for w in sorted(names)]
    desc = [r for r in rows if r['approach']==-1]
    return dict(works=len(names), improved=sum(a[2] < a[1] for a in groups),
                nats=loss(rows), work_nats=np.mean(groups,axis=0).round(6).tolist(),
                semitone=Counter(r['third'] for r in desc), semitone_nats=loss(desc),
                all=Counter(r['third'] for r in rows))


def run(data, out):
    path = data/'thirds.jsonl'
    folds = json.loads((out/'work-splits.json').read_text())
    sets = {k:[] for k in ('train','dev','test')}
    for r in map(json.loads,path.open()):
        if r['evidence']=='confirmed' and not r['figbass'] and not r['crossing']:
            assert r['third'] in ('M','m') and r['primary_fifth']
            sets[folds[r['work']]].append(r)
    tr = sets['train']
    model = dict(coefficients=train(tr))
    save(out/'thirds.json', model)
    fits = [train(tr,1), train(tr,2), json.loads((out/'thirds.json').read_text())['coefficients'],
            train(tr,shuffle=True)]
    check = dict(sha256=sha256(path.read_bytes()).hexdigest(), order=['constant','home','context','shuffle'])
    for k, rows in sets.items():
        check[k] = test(rows, fits)
        print(k, check[k])
    save(out/'third-checks.json', check)


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--data', type=Path, default=DATA)
    cli.add_argument('--out', type=Path, required=True)
    args = cli.parse_args()
    run(args.data, args.out)
