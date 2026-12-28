"""Train the sign prior, then adapt to observed keyboard mobility. No scores in the output."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys
from statistics import median
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from opportunity import features
BASE = HERE.parents[1]/'local/rhythm/micro-05'
SCORE = BASE/'score/rows.jsonl'
PERF = BASE/'performance/cells.jsonl'
RESERVE = {'c11','c12','c13','c14','parnasse'}
SEED = 42017


def data():
    scores, performance = [], []
    for s in map(json.loads, SCORE.open()):
        if s['tie_uncertain'] or s['beat'] >= s['meter_q'] or s['code']=='other':
            continue
        x = features(s['d'], .75*s['d'], s['beat'], s['timesig'])
        x[-1] = 0.  # No clock in the print.
        scores.append((s['group'],s['name'],x,int(s['code']!='plain')))
    cells = sorted(map(json.loads, PERF.open()), key=lambda r:
                   (r['work'],r['player'],r['take'],r['position']))
    history = {}
    for s in cells:
        k = s['work'],s['player'],s['take']
        prev, periods = history.get(k,(-1,[]))
        if prev + 1 != s['position']:
            periods = []
        d = s['written']
        pace = median(periods) if periods else .75
        history[k] = s['position'], (periods+[s['seconds']/d])[-4:]
        if not s['multi']:
            x = features(d,d*pace,s['quarter_offset'],s['meter'])
            observed = features(d,s['seconds'],s['quarter_offset'],s['meter'])
            performance.append((s['work'],s['player'],x,int(s['mobile']),int(s['compact']),observed))
    return scores,performance


def arrays(rows, target=3, actual=False):
    counts = Counter(r[0] for r in rows)
    mass = np.array([1/counts[r[0]] for r in rows])
    return (np.array([r[5 if actual else 2] for r in rows]),
            np.array([r[target] for r in rows],dtype=float), mass / mass.sum())


def fit(rows,keep,prior=None,shuffle=False,**options):
    X,y,m = arrays(rows,**options)
    if shuffle:
        np.random.default_rng(SEED).shuffle(y)
    X[:,[i for i in range(5) if i not in keep]] = 0
    ref = np.zeros(5) if prior is None else np.array(prior)
    w = ref.copy()
    penalty = np.array([1.e-7]+[.002 if prior is not None else .001]*4)
    for _ in range(32):
        p = 1/(1+np.exp(-X@w))
        grad = X.T@(m*(p-y))+penalty*(w-ref)
        H = (X.T*(m*p*(1-p)))@X + np.diag(penalty)
        w -= np.linalg.solve(H,grad)
    return w.tolist()


def loss(rows,w,**options):
    X,y,m = arrays(rows,**options)
    z = X@w
    return round(float(m@(np.logaddexp(0,z)-y*z)),7)


def report(rows, models, target=3):
    return {g:dict(n=len(part),positive=sum(r[target] for r in part),
                   loss={k:loss(part,w,target=target,actual=k=='retrospective') for k,w in models.items()})
            for g in sorted({r[0] for r in rows})
            for part in [[r for r in rows if r[0]==g]]}


def main():
    scores,perf = data()
    sign_fit = [r for r in scores if r[0] not in RESERVE]
    pre = {k:fit(sign_fit,range(n)) for k,n in [('context',3),('written',4)]}
    result = dict(seed=SEED, sources={str(p.relative_to(BASE)):hashlib.sha256(p.read_bytes()).hexdigest()
                                      for p in (SCORE,PERF)},
                  features=['intercept','bar_start','pulse','log2_quarters','log2_seconds_plus_150ms'],
                  pretrain=pre,training_movements=len(set(r[1] for r in sign_fit)),
                  signs=report([r for r in scores if r[0] in RESERVE],pre))
    for label,target in [('mobile',3),('compact',4)]:
        train = [r for r in perf if r[0]<=3]
        held = [r for r in perf if r[0]>3]
        groups = dict(constant=[0],context=[0,1,2],written=[0,1,2,3],clock=[0,1,2,4],both=list(range(5)))
        models = {k:fit(train,ids,None if k=='constant' else pre['written' if 3 in ids else 'context'],target=target)
                  for k,ids in groups.items()}
        models.update(scratch=fit(train,range(5),target=target),
                      shuffled=fit(train,range(5),pre['written'],shuffle=True,target=target),
                      retrospective=fit(train,range(5),pre['written'],target=target,actual=True))
        result[label] = dict(weights=models,train=report(train,models,target),held=report(held,models,target))
    (HERE/'time.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['signs'],result['mobile']['weights']['both'])
    print(result['mobile']['held'],result['compact']['held'])


if __name__=='__main__':
    main()
