"""MR04. Preserve onset and release pairs within a touch. Each player has one vote."""
from collections import defaultdict
import json
import math
from pathlib import Path
from statistics import fmean

ROOT = Path(__file__).resolve().parents[2]/'local/rhythm'
OUT = ROOT/'micro-04'


def rows(p):
    with p.open() as f:
        yield from map(json.loads, f)


def med(pairs):
    total = sum(v for x,v in pairs)
    c = 0
    for x,v in sorted(pairs):
        c += v
        if c >= total*.5-1.e-10:
            return x
    raise ValueError('empty pool')


def balanced(pool):
    return [(x,1/len(xs)/len(pool)) for xs in pool.values() for x in xs]


def fit():
    pools = {s:{k:defaultdict(list) for k in ('single','crush')} for s in ('train','dev','test')}
    for r in rows(OUT/'midi/graces.jsonl'):
        if not r['strict']:
            continue
        if r['kind']=='single':
            duration = -r['signed_onsets'][0]
        elif r['kind']=='crush' and r['mode']=='simultaneous':
            duration = r['durations'][0]
        else:
            continue
        pools[r['split']][r['kind']][r['player']].append(
            [duration, r['signed_onsets'][0], r['durations'][0]])
    joint=defaultdict(list)
    def one(pool):
        return {k:[math.log(x[0]) for x in xs] for k,xs in pool.items()}
    target = {}
    model = dict(version='MR04')
    for kind,pool in pools['train'].items():
        model[kind]=list(pool.values())
        for k,xs in one(pool).items():
            joint[k].extend(xs)
        target[kind]=med(balanced(one(pool)))
    target['pooled']=med(balanced(joint))
    result = dict(median_ms={k:round(1e3*math.exp(t),3) for k,t in target.items()},
                  metric='Mean absolute log error. Each player weighted equally within a class and across all contacts for the pooled score.')
    for split,pairs in pools.items():
        combined=defaultdict(list)
        res=result[split]={}
        for kind in [*pairs,'all']:
            if kind!='all':
                d={k:[(kind,x) for x in xs] for k,xs in one(pairs[kind]).items()}
                for k,xs in d.items():
                    combined[k].extend(xs)
            else:
                d=combined
            res[kind]=dict(players=len(d),n=sum(map(len,d.values())))
            for name in ('pooled','separate'):
                res[kind][name]=fmean(fmean(abs(x-target[k if name=='separate' else name])
                                             for k,x in xs) for xs in d.values())
    returns=defaultdict(list)
    for r in rows(ROOT/'micro-03/midi/neighbors.jsonl'):
        if r['eligible'] and r['kind']=='return' and r['split']=='train' and len(r['gaps'])==2:
            returns[r['player']].append(r['gaps'])
    model['return']=list(returns.values())
    result['return']=dict(n=sum(map(len,returns.values())), players=len(returns),
                          limit='Both directions pooled. Only four upper excursions. Fast compression and chaining pairs are editorial.')
    (OUT/'gestures.json').write_text(json.dumps(model,separators=(',',':'))+'\n')
    (OUT/'contact-eval.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=1))

if __name__=='__main__':
    fit()
