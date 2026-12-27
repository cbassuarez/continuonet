"""Read actual ACoRD key-down times. Run in this checkout with NumPy only."""
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
import json
import sys
import numpy as np
from gesture22 import LABELS, opening, describe, probabilities, spacing, digest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / 'local/round022/gesture'
ZIP = ROOT / 'local/work/acord.zip'
ALIGNED = ROOT / 'local/work/aligned.json'
sys.path.insert(0, str(ROOT / 'pretrain/microrhythm'))
from pair_scan import align, scores, ARCHIVE, verified, spans, bar_map, metric
import corpus

PENALTY = .005
SEED = 220712
VARIANTS = ('fixed', 'clock', 'grip', 'history', 'shuffle')


def extract():
    from bisect import bisect_left, bisect_right
    sources = {str(p.relative_to(ROOT)): digest(p.read_bytes()) for p in (ZIP, ALIGNED,
               ROOT / 'player/align.py', ROOT / 'player/legacy/score.py', ROOT / 'player/corpus.py',
               ROOT / 'pretrain/microrhythm/pair_scan.py')}
    assert sources['local/work/acord.zip'] == ARCHIVE
    assert sources['local/work/aligned.json'] == 'ba605458b160fabceb1692aaa047043f9b1a34dab3abdd76b483834e6a6a3c7f'
    bars = bar_map(ZIP)
    takes = json.loads(ALIGNED.read_bytes())
    midi = align.readzip(ZIP)[1]
    music = {w: corpus.prepare(s, corpus.SIG[w]) for w, s in scores(ZIP).items()}
    assert len(takes) == len(midi) == 175
    output = []
    audit = defaultdict(Counter)
    for take in takes:
        w, player, n = tag = tuple(take[k] for k in ('piece', 'player', 'take'))
        score, raw = music[w], midi[tag]
        ids, times = verified(score, take['groups'], raw)
        anchors = {j for j in ids if j is not None}
        tt = [x[1] for x in raw]
        assert tt == sorted(tt)
        valid = dict(spans(score, times))
        audit[w]['takes'] += 1
        audit[w]['unverified_or_discontinuous'] += len(score) - len(valid)
        old, last = None, None
        tempo = []
        for i, (a, end, q, duration) in valid.items():
            pulse = median(tempo[-6:]) if tempo else .7
            if i-1 not in valid:
                pulse = .7
                old = None
                tempo = []
            tempo.append((end-a)/duration)
            bass = score[i]['b']
            # Don't borrow the next grip's anticipation. Each attack belongs to at most one window.
            hits = [j for j in range(bisect_left(tt, a-.06), bisect_right(tt, min(a+.24, end-.061)))
                    if j not in anchors and raw[j][0] >= max(48, bass+3)]
            if len(hits) != 3:
                audit[w]['count_other_than_three'] += 1
                continue
            keys, on, lengths = zip(*(raw[j] for j in hits))
            if len(set(keys)) != 3 or max(keys) - min(keys) > 12:
                audit[w]['pitch_or_repetition'] += 1
                continue
            if min(t+d for t,d in zip(on, lengths)) < on[-1] + .032:
                audit[w]['no_overlap'] += 1
                continue
            kind, width, ratio = opening(keys, on)
            audit[w][kind] += 1
            _, offset, _ = metric(bars[w], q)
            if old and i - last > 4:
                old = None
            output.append(dict(work=w, player=player, take=n, alignment=take['source'],
                               position=i, ids=hits, kind=kind, width=width, ratio=ratio,
                               keys=keys, bass=bass, duration=duration, pulse=pulse,
                               strong=(offset==0), previous=old))
            old, last = (kind, width), i
    return output, sources, audit


def weights(rows):
    """Each take represented equally within its player and score."""
    counts = Counter((r['work'], r['player'], r['take']) for r in rows)
    players = Counter(k[:2] for k in counts)
    works = Counter(k[0] for k in players)
    return np.array([1. / (len(works)*works[w]*players[w,p]*counts[w,p,n])
                     for w,p,n in ((r['work'],r['player'],r['take']) for r in rows)])


def features(r, variant):
    return describe(r['keys'], r['bass'], r['duration'], r['pulse'], r['strong'], r['previous'],
                    'history' if variant == 'shuffle' else variant)


def solve(x, y, w):
    # Full-batch multinomial descent with a spectral upper bound on curvature.
    coef = np.zeros((x.shape[1], y.shape[1]))
    reg = np.eye(x.shape[1]) * PENALTY
    reg[0,0] = 0
    step = 1. / np.linalg.eigvalsh(.5*x.T @ (w[:,None]*x) + reg)[-1]
    for i in range(2500):
        z = x @ coef
        z -= z.max(axis=1, keepdims=True)
        pred = np.exp(z)
        pred /= pred.sum(axis=1, keepdims=True)
        grad = x.T @ ((pred-y) * w[:,None]) + reg @ coef
        if np.max(abs(grad)) < 1e-8:
            break
        coef -= step * grad
    return coef.T.tolist(), dict(iterations=i+1, max_grad=float(np.max(abs(grad))))


def fit(rows, variant):
    assert {r['work'] for r in rows} == {1,2,3}
    x = np.array([features(r, variant) for r in rows])
    direction = np.array([LABELS.index(r['kind']) for r in rows])
    y = np.eye(len(LABELS))[direction]
    targets = np.array([[r['width'],r['ratio']] for r in rows])
    active = np.isin(direction, [1,2])
    if variant == 'shuffle':
        rng = np.random.default_rng(SEED)
        groups = defaultdict(list)
        for i,r in enumerate(rows):
            groups[r['work'],r['player'],r['take']].append(i)
        for group in groups.values():
            y[group] = y[rng.permutation(group)]
            for choice in (1,2):
                ix = [j for j in group if direction[j] == choice]
                if ix: targets[ix] = targets[rng.permutation(ix)]
    coefs, diagnostics = solve(x, y, weights(rows))
    train = np.column_stack((x[active], (direction[active]==2)))
    w = weights([r for i,r in enumerate(rows) if active[i]])
    xx = train.T*w
    reg = np.eye(train.shape[1])*PENALTY
    reg[0,0] = 0
    timing = np.linalg.solve(xx @ train + reg, xx @ targets[active]).T.tolist()
    medians = {k: median(r['width'] for r in rows if r['kind']==k) for k in ('up','down')}
    return dict(choice=coefs, timing=timing, medians=medians), diagnostics


def losses(rows, model, variant):
    # Evaluate the pure-Python deployment function, including its clamps.
    out=[]
    for r in rows:
        x = features(r,variant)
        p = probabilities(x,model['choice'])
        k = r['kind']
        loss = -np.log(p[LABELS.index(k)])
        if k in ('up','down'):
            a,b = spacing(x,k,model['timing']) if variant != 'fixed' else (model['medians'][k],.5)
            out.append([loss, 1000*abs(a-r['width']), abs(b-r['ratio'])])
        else:
            out.append([loss,np.nan,np.nan])
    return np.array(out)


def summary(rows, loss, indices):
    if not indices:
        return None
    subset = [rows[i] for i in indices]
    roll_ix = [i for i in indices if rows[i]['kind'] in ('up','down')]
    width, ratio = (weights([rows[i] for i in roll_ix]) @ loss[roll_ix,1:]) if roll_ix else (None,None)
    return dict(n=len(subset), sweeps=len(roll_ix), CE=float(weights(subset) @ loss[indices,0]),
                ms=width, fraction=ratio)


def compare(rows, models):
    panels=defaultdict(list)
    for i, r in enumerate(rows):
        w = str(r['work'])
        for panel in [w, w+'/'+r['player'], w+'/'+r['alignment']]:
            panels[panel].append(i)
    ans=defaultdict(dict)
    for v,m in models.items():
        per=losses(rows,m,v)
        for panel, indices in panels.items():
            ans[panel][v] = summary(rows,per,indices)
    return ans


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    rows, sources, audit = extract()
    def write(path, value):
        path.write_text(json.dumps(value,indent=1,allow_nan=False,sort_keys=True)+'\n')
    train = [r for r in rows if r['work']<4]
    print('Counts',dict(audit))
    models,diagnostics = {},{}
    for v in VARIANTS:
        models[v], diagnostics[v] = fit(train, v)
    path = OUT/'models.json'
    write(path,models)
    results = compare(rows,json.loads(path.read_bytes()))
    for w in ('4','5'):
        print(w,results[w])
    people=sorted(set(r['player'] for r in rows))
    wins=[p for p in people if results['5/'+p]['history']['CE'] <
          min(results['5/'+p][k]['CE'] for k in ('clock','grip'))]
    count = Counter(r['kind'] for r in train)
    gates=dict(choice=all(results[w]['history']['CE'] < min(results[w][k]['CE']
                    for k in ('clock','grip','shuffle')) for w in ('4','5')),
               people=len(wins)>len(people)/2, width=all(results[w]['history']['ms'] <
                    min(results[w][k]['ms'] for k in ('fixed','clock')) for w in ('4','5')),
               ratio=all(results[w]['history']['fraction'] <= results[w]['fixed']['fraction']
                         for w in ('4','5')),
               support=min(count['up'],count['down'])>=20)
    print('Gates',gates,'people',wins)
    artifact = dict(format='R022-grip-1', labels=LABELS, model=models['history'], support=count,
                    gates=gates, automatic=all(gates.values()), training=[1,2,3],
                    sources=sources, plan=digest((HERE/'PLAN.md').read_bytes()))
    write(HERE/'gesture22.json',artifact)
    write(HERE/'results.json',dict(results=results, diagnostics=diagnostics, gates=gates,
          wins=wins, counts=audit, code={f:digest((HERE/f).read_bytes()) for f in
          ('fit.py','PLAN.md','gesture22.py')}, sources=sources, model=digest((HERE/'gesture22.json').read_bytes())))
    with (OUT/'rows.jsonl').open('w') as f:
        for r in rows:
            f.write(json.dumps(r,separators=(',',':'))+'\n')


if __name__=='__main__':
    main()
