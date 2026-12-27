"""Fixed-duration location of a written sign. Works, never pairs, are the comparison units."""
from collections import Counter, defaultdict
from hashlib import sha256
import gzip
import json
import os
for k in ('OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[k] = '1'
from pathlib import Path
import random
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT/'local/round027/bass'
sys.path[:0] = [str(HERE),str(ROOT/'pretrain/specials/left')]
import space27
import fit
import policy


def load():
    raw = gzip.decompress((OUT/'events.jsonl.gz').read_bytes())
    assert sha256(raw).hexdigest() == json.loads((HERE/'inventory.json').read_bytes())['sha256']
    return list(map(json.loads,raw.splitlines()))


def contrasts(rows, *, strict=False, mordent=False, shuffle=False):
    """Yield one positive plus every same-movement plain attack of exactly its duration."""
    buckets = defaultdict(list)
    rng = random.Random(270307)
    for i,r in enumerate(rows):
        if not strict or space27.support(r['x']):
            buckets[r['file'],r['x']['duration']].append(i)
    for ids in buckets.values():
        labels = [rows[i]['label'] for i in ids]
        if shuffle:
            rng.shuffle(labels)
        plain = [i for i,s in zip(ids,labels) if s == 'plain']
        if plain:
            for i,s in zip(ids,labels):
                if s != 'plain' and (not mordent or s == 'mordent'):
                    yield i, plain


def features(rows):
    return np.array([space27.vector(r['x'],r['u']) for r in rows],float)


def train(rows, *, subset='joint', shuffle=False):
    assert all(r['fold']=='train' for r in rows)
    contrasts_ = list(contrasts(rows,shuffle=shuffle))
    marks = Counter(rows[i]['group'] for i,_ in contrasts_)
    x = features(rows)
    cut = len(space27.BASS)
    if subset == 'bass':
        x[:,cut:] = 0
    elif subset == 'upper':
        x[:,:cut] = 0
    mass = []
    diffs = []
    for i,plain in contrasts_:
        mass.extend([min(1,10/marks[rows[i]['group']])/len(plain)]*len(plain))
        diffs.append(x[i]-x[plain])
    mass = np.array(mass)
    d = np.vstack(diffs)
    w = np.zeros(d.shape[1])
    for _ in range(40):
        p = 1/(1+np.exp(-d@w))
        grad = d.T@(mass*(p-1))+4*w
        hess = (d.T*(mass*p*(1-p)))@d + 4*np.eye(d.shape[1])
        change = np.linalg.solve(hess,grad)
        w -= change
        if abs(change).max()<1e-10:
            break
    assert abs(grad).max()<1e-6 and np.isfinite(w).all()
    return w.tolist()


def matrix(rows,models,mordent):
    f = features(rows)
    scores = {name:f@w for name,w in models.items()}
    scores['chance'] = np.zeros(len(rows))
    scores['quiet'] = np.array([space27.quiet(r['u']) for r in rows])
    old = (ROOT/'pretrain/round024/bank/weights.json').read_bytes()
    assert sha256(old).hexdigest() == 'eefdbd95c4295ba3051f46fe4bfc1e8a414306b10dea17f25adb3e30b3c11e9e'
    controls = json.loads(old)
    controls['s01'] = policy.load()
    xx = fit.vector(rows)
    for name in ('s01','lower','transfer','lower_clock'):
        p = fit.predict(xx,controls[name])
        scores[name] = np.log(p[:,1] if mordent else 1-p[:,0])-np.log(p[:,0])
        if mordent:
            # R024 actually sorts by absolute probability of that one mark.
            scores[name+'_live'] = np.log(p[:,1])
    return list(scores),np.stack(list(scores.values()),axis=1)


def metrics(diff):
    win = (diff>1.e-12)+.5*(abs(diff)<=1.e-12)
    p = 1/(1+np.exp(-diff))
    return np.stack([win,np.logaddexp(0,-diff),(p-1)**2,np.maximum(p,1-p),
                     (abs(diff)<=1.e-12).astype(float)],axis=-1)


def report(names,arr):
    return {k:{label:round(float(n),6) for label,n in zip(('accuracy','loss','brier','confidence','ties'),xs)}
            for k,xs in zip(names,arr)}


def assess(rows,models):
    result = {}
    for mordent in (False,True):
        names,z = matrix(rows,models,mordent)
        for strict in (False,True):
            by = defaultdict(lambda:defaultdict(list))
            counts = defaultdict(Counter)
            sets = defaultdict(set)
            for r in rows:
                if strict and not space27.support(r['x']):
                    continue
                source = r['source']
                counts[source]['exposed'] += 1
                counts[source]['marked'] += int(r['label']=='mordent' if mordent else r['label']!='plain')
                sets[source].add(r['group'])
            for i,plain in contrasts(rows,strict=strict,mordent=mordent):
                src,group = rows[i]['source'],rows[i]['group']
                by[src][group].append(metrics(z[i]-z[plain]).mean(axis=0))
                counts[src].update(pairs=len(plain),comparisons=1)
            table = {}
            macros = []
            for src,c in sorted(counts.items()):
                summary = table[src] = dict(exposed=c['exposed'],groups=len(sets[src]),marked=c['marked'],
                    compared_groups=len(by[src]),compared_marks=c['comparisons'],pairs=c['pairs'])
                if by[src]:
                    a = np.stack([np.mean(v,axis=0) for v in by[src].values()])
                    summary['scores'] = report(names,a.mean(axis=0))
                    j,b = names.index('joint'),names.index('bass')
                    summary['better_than_bass'] = int((a[:,j,1]<a[:,b,1]).sum())
                    if src!='scarlatti_dev':
                        macros.append(a.mean(axis=0))
            tag = ('mordent' if mordent else 'any')+('_strict' if strict else '_all')
            result[tag] = dict(sources=table,held_with_contrasts=len(macros),held_mean=report(names,np.mean(macros,axis=0)))
    return result


def main():
    rows = load()
    tr = [r for r in rows if r['fold']=='train']
    te = [r for r in rows if r['fold']!='train']
    assert not {r['group'] for r in tr}&{r['group'] for r in te}
    models = {k:train(tr,subset=k) for k in ('joint','bass','upper')}
    models['shuffle'] = train(tr,shuffle=True)
    for source in sorted({r['source'] for r in tr}):
        models['drop_'+source] = train([r for r in tr if r['source']!=source])
    result = assess(te,models)
    for k,r in result.items():
        print(k,r['held_with_contrasts'],{n:round(v['accuracy'],3) for n,v in r['held_mean'].items()})
    strict = result['mordent_strict']
    successes = [src for src,v in strict['sources'].items() if src!='scarlatti_dev'
                 and v['compared_marks']>=10 and v['scores']['joint']['loss']<v['scores']['bass']['loss']]
    mean = strict['held_mean']
    rivals = [name for name,v in mean.items() if not name.startswith('drop_')
              and name!='joint' and v['accuracy']>=mean['joint']['accuracy']]
    result['gate'] = dict(eligible_sources_beating_bass=successes,matched_or_better=rivals,
                          passed=len(successes)>=3 and not rivals)
    result['training'] = dict(exposed=len(tr),groups=len({r['group'] for r in tr}),
        comparisons=Counter(tr[i]['source'] for i,_ in contrasts(tr)),
        groups_with_marks=len({tr[i]['group'] for i,_ in contrasts(tr)}),
        mordent_comparisons=Counter(tr[i]['source'] for i,_ in contrasts(tr,mordent=True)),
        strict_mordent_comparisons=Counter(tr[i]['source'] for i,_ in contrasts(tr,mordent=True,strict=True)))
    print(result['training'],result['gate'])
    weights = dict(features=space27.NAMES,models=models)
    for filename,info in [('weights',weights),('results',result)]:
        (HERE/(filename+'.json')).write_text(json.dumps(info,indent=1,allow_nan=False)+'\n')
    for r,v in zip(te[::53],features(te[::53])@models['joint']):
        assert abs(space27.rank(r['x'],r['u'])-v) < 1.e-12


if __name__ == '__main__':
    main()
