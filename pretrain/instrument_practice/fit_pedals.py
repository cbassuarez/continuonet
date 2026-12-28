"""Pedal-only interval-family language model. No timing or notes exported."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import groupby
from math import log
from pathlib import Path
from random import Random
from statistics import mean
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import pedal_data, pedal_extra

PRINT=HERE.parents[1]/'local/rhythm/micro-10/long-print'
STATES=('53','6','64','4','7','9','65')
SEED=71111


def family(bass,notes):
    # Project a changing verticality onto one salient interval. Do not infer
    # missing thirds from a bass alone. Complex sonorities lose information.
    v={(m-bass)%12 for m in notes if m>bass}-{0}
    if not v:
        return None
    sixth=bool(v & {8,9})
    if sixth and 5 in v: return '64'
    if sixth and 7 in v: return '65'
    if v & {1,2}: return '9'
    if 5 in v: return '4'
    if v & {10,11}: return '7'
    if sixth: return '6'
    if v & {3,4,7}: return '53'
    return None


def changes(seq):
    return [x for x,_ in groupby(s for s in seq if s)]


def passages(runs):
    for name,m,t,u,attacks,h,events in runs:
        times={a for p,a,b,fresh in events if t<=a<u and fresh and p>m}
        times.add(t)
        yield name,changes(family(m,pedal_data.sounding(events,a)) for a in sorted(times))


def examples():
    for title in ('heinichen','corrette'):
        rows=json.loads((PRINT/(title+'.json')).read_text())['rows']
        if title=='corrette':
            rows=rows[1:-1]
        for m,r in groupby(rows,key=lambda r:r['bass']):
            yield title,changes(family(m,row['upper']) for row in r)


def pairs(data):
    return [(a,b) for _,xs in data for a,b in zip(xs,xs[1:])]


def shuffled(ab):
    # Swap destinations subject to the same no-self-change support.
    rng=Random(SEED)
    ab=ab.copy()
    for _ in range(20*len(ab)):
        i,j=rng.sample(range(len(ab)),2)
        a,b=ab[i]
        x,y=ab[j]
        if a!=y and x!=b:
            ab[i],ab[j]=(a,y),(x,b)
    return ab


def fit(ab,context=True):
    counts=Counter(ab)
    base=Counter(y for x,y in ab)
    result={}
    for a in STATES:
        n=sum(base.values())-base[a]
        row={b:(base[b]+1)/(n+len(STATES)-1) for b in STATES if b!=a}
        if context:
            k=sum(counts[a,b] for b in row)
            row={b:(counts[a,b]+6*p)/(k+6) for b,p in row.items()}
        assert abs(sum(row.values())-1)<1.e-9
        result[a]=row
    return result


def score(weights,data):
    bytitle=defaultdict(list)
    for name,xs in data:
        for a,b in zip(xs,xs[1:]):
            bytitle[name].append(-log(weights[a][b]))
    return {name:round(mean(v),6) for name,v in bytitle.items()}


def stats(data):
    return dict(titles=sorted(set(n for n,_ in data)), episodes=len(data),
                changing=sum(len(xs)>1 for _,xs in data), transitions=len(pairs(data)),
                destinations=Counter(y for x,y in pairs(data)))


def main():
    assert changes(['4','4',None,'53','4'])==['4','53','4']
    assert family(50,[50,62,67,70])=='64'
    assert fit([('64','4')])['64']['4']>fit([('64','4')],False)['64']['4']
    co=list(passages(r for r in pedal_data.couperin() if r[0].startswith('c')))
    sc=list(passages(pedal_extra.extra()))
    printed=list(examples())
    held=list(passages(pedal_data.couperin(True)))
    assert not {n for n,_ in held}&{n for n,_ in co+sc+printed}
    ab=pairs(co+sc)
    full=ab+pairs(printed)
    variants=dict(base=fit(ab,False), mixed_base=fit(full,False), shuffled=fit(shuffled(full)),
                  shuffled_pretrain=fit(shuffled(ab)),
                  pretrain=fit(ab), adapted=fit(full))
    scores={k:score(w,held) for k,w in variants.items()}
    loss={k:round(mean(v.values()),6) for k,v in scores.items()}
    chosen='adapted' if loss['adapted']<loss['pretrain'] else 'pretrain'
    if loss[chosen]>=loss['mixed_base' if chosen=='adapted' else 'base']:
        chosen='none'
    def save(name,obj):
        path=HERE/('pedal_'+name+'.json')
        path.write_text(json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=False)+'\n')
        assert json.loads(path.read_text())==obj
        return sha256(path.read_bytes()).hexdigest()
    digest=save('prior',dict(fit=chosen,rows=variants.get(chosen,{})))
    sources={p.name:sha256(p.read_bytes()).hexdigest() for p in
             [Path(__file__),HERE/'pedal_data.py',HERE/'pedal_extra.py',PRINT/'heinichen.json',PRINT/'corrette.json']}
    summary={k:stats(v) for k,v in dict(couperin=co,scarlatti=sc,print=printed,held=held).items()}
    save('report',dict(seed=SEED,sources=sources,summary=summary,held=scores,loss=loss,
        fit=chosen,sha256=digest,train_self=score(variants['pretrain'],co+sc)))
    print({k:[v['episodes'],v['changing'],v['transitions']] for k,v in summary.items()})
    print(chosen,loss,digest)
    for t in scores['base']:
        print(t[:22],[v[t] for v in scores.values()])


if __name__=='__main__':
    main()
