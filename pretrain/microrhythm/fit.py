"""MR01. From the checkout root run .venv/bin/python -B pretrain/microrhythm/fit.py."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

import numpy as np
import micro
from build import reference, COMMIT

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = ROOT/'local/micro-data'
OUT = ROOT/'local/rhythm/micro-01'
PLAYER = reference()
sys.path.insert(0, str(PLAYER))
import gait12
import pulse20

SEED = 122201


def load(name):
    return [json.loads(s) for s in (DATA/f'{name}.jsonl').read_text().splitlines()]


def save(name, data):
    (OUT/name).write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+'\n')


def rmse(scores):
    return {key:float(np.sqrt(np.mean(x))) for key,x in scores.items()}


def mean(xs):
    return float(np.mean(xs))


def gavotte(rows):
    # Equal shares by player. Shrink each marginal effect by one neutral profile.
    t, b = rows[:,:3].mean(0), rows[:,3:].mean(0)
    shrink = len(rows)/(len(rows)+1.)
    return dict(tempo=(t.mean()+shrink*(t-t.mean())).tolist(),
                beat=(shrink*(b-np.average(b, weights=[34,34,30,36]))).tolist())


def croches(report):
    cells = np.loadtxt(HERE/'moelants.csv', delimiter=',', skiprows=1)
    rows = cells[:,1:]
    folds = {}
    rnd = np.random.default_rng(SEED)
    for i, target in enumerate(rows):
        other = np.delete(rows,i,axis=0)
        model = gavotte(other)
        perm = gavotte(np.array([np.r_[rnd.permutation(t[:3]),rnd.permutation(t[3:])] for t in other]))
        center = mean(model['tempo'])
        def predict(g):
            return np.r_[g['tempo'], mean(g['tempo'])+np.array(g['beat'])]
        controls = dict(even=np.ones(7), mean=center, tempo_only=np.r_[model['tempo'],[center]*4],
                        R008=np.r_[gait12.MOELANTS['ratio'],gait12.MOELANTS['quarter_position']],
                        shuffled=predict(perm), fitted=predict(model))
        folds[int(cells[i,0])] = {k:mean((target-v)**2) for k,v in controls.items()}
    report['croches'] = dict(unit='mean IOI ratio, seven marginal cells per player',
        rmse=rmse({k:[f[k] for f in folds.values()] for k in controls}),
        per_player_rmse={p:rmse(f) for p,f in folds.items()})
    return gavotte(rows)


def group_metrics(items):
    per = defaultdict(lambda:defaultdict(list))
    for player,errors in items:
        for k,sq in errors.items():
            per[player][k].append(sq)
    if not per:
        return dict(n=0)
    by = {player:rmse(d) for player,d in per.items()}
    return dict(n=len(items), players=len(per), by_player=by,
                rmse=rmse({k:[p[k]**2 for p in by.values()] for k in next(iter(by.values()))}))


def ridge(X,y,lam):
    return np.linalg.solve(X.T@X+lam*np.eye(X.shape[1]),X.T@y)


def small(report):
    rows = [r for r in load('pairs') if r['binary'] and r['width']==.5 and r['stream']=='upper']
    src = [r for r in rows if r['split']=='train']
    def feat(r):
        return micro.smaller_features(r['keys'],r['position'])
    X = np.stack([feat(r) for r in src])
    y = np.array([r['fraction']-.5 for r in src])
    counts = Counter(r['player'] for r in src)
    w = np.sqrt([len(src)/len(counts)/counts[r['player']] for r in src])
    def fit(x,z):
        return ridge(x*w[:,None],z*w,8)
    idx = [0,3,4,5,6]
    b = fit(X,y)
    mask = fit(X[:,idx],y)
    shuffled = fit(X,np.random.default_rng(SEED).permutation(y))
    def compare(test):
        items = []
        for r in test:
            x = feat(r)
            pos = r['position']
            bpm = 60/r.get('pulse',.7)
            old = gait12._prior(pos,.5,bpm,r['meter'],pos==0,0,0)
            raw = .5+x@b
            forecasts = dict(even=.5, constant=.5+np.average(y,weights=w*w),
                             R008=old, unmetered=.5+x[idx]@mask, shuffled=.5+x@shuffled,
                             signed=raw, constrained=micro.split({'small':b},.5,pos,bpm,r['keys']))
            items.append((r['player'], {k:(v-r['fraction'])**2 for k,v in forecasts.items()}))
        return group_metrics(items)
    french = [r for r in load('french') if r['width']==.5]
    assert all(r['split']=='external' for r in french)
    report['diminution'] = dict(unit='first-gap fraction', train=len(src), players=len(counts),
        train_works=Counter(r['work'] for r in src), train_positions=len({(r['work'],r['score_on']) for r in src}),
        dev=compare([r for r in rows if r['split']=='dev']),
        test=compare([r for r in rows if r['split']=='test']),
        external=compare(french),
        by_prelude={k:compare([r for r in french if r['work']==k]) for k in sorted({r['work'] for r in french})})
    return b.tolist()


def train_curve(rows,mode,shuffle=False):
    X, y = [], []
    rnd = np.random.default_rng(SEED)
    counts = Counter(r['player'] for r in rows)
    for r in rows:
        z = micro.logshape(r['gaps'])
        weight = np.sqrt(len(rows)/len(counts)/counts[r['player']]/len(z))
        X.append(micro.design(r['keys'],mode)*weight)
        y.append((rnd.permutation(z) if shuffle else z)*weight)
    return ridge(np.vstack(X),np.concatenate(y),4)


def bank(rows,b):
    # Two residual trajectories at most per player and geometry. No raw keys.
    pools = defaultdict(lambda:defaultdict(list))
    for r in rows:
        z = micro.logshape(r['gaps']) - micro.design(r['keys']) @ b
        pools[f"{len(z)}-{int(r['pivot'] is not None)}"][r['player']].append(z)
    rng = np.random.default_rng(SEED)
    return {k:[pool[i].round(5).tolist() for pool in groups.values()
               for i in rng.choice(len(pool),2,replace=len(pool)<2)] for k,groups in pools.items()}


def empirical(rows):
    def describe(part):
        gaps = [r['gaps'] for r in part]
        if not part:
            return dict(n=0)
        return dict(n=len(part), players=len({r['player'] for r in part}),
            first_middle_last_ms=np.round(np.median([[g[0],np.median(g[1:-1]),g[-1]]
                                                      for g in gaps],0)*1000,2).tolist(),
            has_increase_and_decrease=sum(any(np.diff(g) > .01501) and any(np.diff(g) < -.01501)
                                            for g in gaps),
            first_over_1_5x_median_body=sum(g[0]>1.5*float(np.median(g[1:])) for g in gaps),
            faster_ending=sum(g[-1]<g[0]-.01501 for g in gaps),
            slower_ending=sum(g[-1]>g[0]+.01501 for g in gaps),
            under_84ms=sum(min(g)<.084 for g in gaps))
    return dict(all=describe(rows), long=describe([r for r in rows if len(r['keys'])>=8]),
        by_kind={k:describe([r for r in rows if r['kind']==k]) for k in sorted({r['kind'] for r in rows})},
        by_player={p:describe([r for r in rows if r['player']==p]) for p in sorted({r['player'] for r in rows})})


def ornaments(report):
    rows = [r for r in load('scan') if r['tier']=='core']
    train = [r for r in rows if r['split']=='train']
    assert all(micro.pivot(r['keys']) == r['pivot'] for r in rows)
    assert not {r['player'] for r in train} & {r['player'] for r in rows if r['split'] in ('test','dev')}
    assert len({(tuple(r['keys']),tuple(r['gaps'])) for r in rows})==len(rows)
    coef = train_curve(train,'full')
    model = dict(curve=coef.tolist(),shapes=bank(train,coef))
    no_pivot = train_curve(train,'position')
    ramp = train_curve(train,'ramp')
    shuffled = train_curve(train,'full',True)
    rng = np.random.default_rng(SEED)
    groups = defaultdict(list)
    traces = defaultdict(pulse20.Trace)
    for r in rows:
        part = r['split']
        if part=='train':
            continue
        trace = traces[r['track']]
        keys, gaps = r['keys'],r['gaps']
        real = micro.logshape(gaps)
        def current(observed):
            prefix = []
            for j in range(len(gaps)):
                prefix.append(trace.next(*keys[:2],gaps[:j] if observed else prefix))
            return micro.logshape(prefix)
        guesses = dict(even=np.zeros(len(gaps)), ramp=micro.design(keys,'ramp')@ramp,
            position=micro.design(keys,'position')@no_pivot, shuffled=micro.design(keys)@shuffled,
            prefix_observed=current(True), prefix_recursive=current(False),
            proposed=micro.shape(model,keys), drawn=micro.shape(model,keys,rng))
        trace.add(gaps)
        errors = {k:mean((v-real)**2) for k,v in guesses.items()}
        for label in (part, part+'_'+r['kind'], part+('_long' if len(keys)>=8 else '_shorter')):
            groups[label].append((r['player'],errors))
    report['ornament'] = dict(unit='root mean squared centered log gap',train=len(train),
        descriptive=empirical(rows), comparisons={k:group_metrics(items) for k,items in groups.items()})
    return model


def returns(report):
    rows = [r for r in load('short') if len(r['keys'])==3]
    tr = [r for r in rows if r['split']=='train']
    def up(r):
        return int(r['keys'][1]>r['keys'][0])
    def center(sub):
        counts = Counter(r['player'] for r in sub)
        if not sub:
            return 0.
        return float(np.average([micro.logshape(r['gaps'])[0] for r in sub],
                     weights=[1/counts[r['player']] for r in sub]))
    shared = center(tr)
    b = []
    for i in [0,1]:
        sub = [r for r in tr if up(r)==i]
        b.append((len(sub)*center(sub)+8*shared)/(len(sub)+8))
    report['return'] = dict(train=len(tr),players=len({r['player'] for r in tr}),
        directions=Counter(up(r) for r in tr))
    for part in ['dev','test']:
        report['return'][part] = group_metrics([(r['player'],{k:(z-micro.logshape(r['gaps'])[0])**2
            for k,z in dict(even=0., shared=shared, proposed=b[up(r)]).items()})
            for r in rows if r['split']==part])
    return b


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    os.chdir(PLAYER)
    report = dict(seed=SEED, reference=COMMIT, python=sys.version.split()[0], numpy=np.__version__)
    model = dict(version='MR01', gavotte=croches(report), small=small(report), **ornaments(report))
    model['return'] = returns(report)
    save('timing.json',model)
    recovered = micro.read(OUT/'timing.json')
    assert recovered == model
    files = [HERE/'moelants.csv', OUT/'PLAN.md', OUT/'timing.json', PLAYER/'checkpoint.json',
             PLAYER/'models/pulse20.json',PLAYER/'models/gait12.json', *sorted(HERE.glob('*.py')),
             *(DATA/f'{k}.jsonl' for k in ['short','pairs','scan','french'])]
    report['hashes'] = {str(f.relative_to(ROOT)):sha256(f.read_bytes()).hexdigest() for f in files}
    save('results.json', report)
    for key in ['croches','diminution','return','ornament']:
        a = report[key]
        if key=='ornament':
            a = a['comparisons']
        print(key,a.get('train'),a.get('rmse') or a['test'].get('rmse'))
    print('shape pools',sum(len(x) for x in model['shapes'].values()))


if __name__=='__main__':
    main()
