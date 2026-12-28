"""Offline shrinkage for the timing of a sounded departure by a third and return."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from math import log
from pathlib import Path
from statistics import mean
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fit_attacks import BASE, RESERVE, SCORE, current_table, extract, forecast, odds, probability

GRID = (16., 8., 4., 2., 1., .5, .25, .125)
OUT = HERE/'third_timing.json'


def fit(local, probs, center, precision):
    titles = Counter(r.title for r in local)
    terms = [(1/titles[r.title], r.dotted, odds(probs[r])+center) for r in local]
    lo,hi = -16.,16.
    for _ in range(48):
        x = (lo+hi)/2
        gradient = precision*x + sum(w*(probability(z+x)-y) for w,y,z in terms)
        if gradient < 0:
            lo = x
        else:
            hi = x
    return (lo+hi)/2


def constant(rows):
    titles = Counter(r.title for r in rows)
    return (.5+sum(r.dotted/titles[r.title] for r in rows))/(len(titles)+1)


def offsets(rows, counts, excluded=None):
    """Exclude the row's own collection and any outer fold from its base probability."""
    tables = {}
    result = {}
    for r in rows:
        if r.group not in tables:
            table = defaultdict(lambda:[0,0])
            for g, source in counts.items():
                if g in (excluded, r.group):
                    continue
                for k, (even,dotted) in source.items():
                    table[k][0] += even
                    table[k][1] += dotted
            tables[r.group] = table
        result[r] = forecast(tables[r.group],r.context,4)
    return result


def loss(rows, predictions):
    titles = defaultdict(list)
    for r in rows:
        p = predictions[r]
        assert 0 < p < 1
        titles[r.title].append(-log(p if r.dotted else 1-p))
    return mean(mean(values) for values in titles.values())


def select(other, counts):
    outer = offsets(other,counts)
    scores = {}
    for g in sorted(counts):
        local = [r for r in other if r.group != g]
        validation = [r for r in other if r.group == g]
        if not validation:
            continue
        inner = offsets(local,counts,g)
        scores[g] = {'phase':loss(validation,outer)}
        for value in GRID:
            beta = fit(local,inner,0.,value)
            predictions = {r:probability(odds(outer[r])+beta) for r in validation}
            scores[g][str(value)] = loss(validation,predictions)
    average = {k:mean(s[k] for s in scores.values()) for k in next(iter(scores.values()))}
    choice = min(average,key=average.get)
    return dict(folds=scores,average=average,precision=None if choice=='phase' else float(choice))


def calibrate(training):
    counts = {g:current_table([r for r in training if r['group']==g])
              for g in sorted({r['group'] for r in training})}
    pairs = [r for r in extract(training) if r.action=='pair' and r.reachable_start]
    thirds = [r for r in pairs if r.third]
    other = [r for r in thirds if not r.return_third]
    returns = [r for r in thirds if r.return_third]
    chosen = select(other,counts)
    prior = offsets(thirds,counts)
    precision = chosen['precision']
    parent = fit(other,prior,0.,precision) if precision else 0.
    child = fit(returns,prior,parent,precision) if precision else 0.
    broad = fit(thirds,prior,0.,precision) if precision else 0.
    groups = dict(pairs=pairs,thirds=thirds,other=other,returns=returns)
    train = {k:dict(titles=len({r.title for r in rows}), cases=len(rows),
                    dotted=sum(r.dotted for r in rows), constant=constant(rows))
             for k,rows in groups.items()}
    return dict(selection=chosen, train=train, parent=parent, child=child, broad=broad,
                shift=parent+child)


def evaluate(cases,table,model):
    base = {r:forecast(table,r.context,4) for r in cases}
    methods = {'phase':base}
    for k in ('pairs','thirds','returns'):
        methods[k+'_constant'] = {r:model['train'][k]['constant'] for r in cases}
    for k in ('parent','broad','candidate'):
        methods[k] = {r:probability(odds(base[r])+(
            model['shift' if r.return_third else 'parent'] if k=='candidate' else model[k]))
            for r in cases}
    groups = {}
    for group in sorted({r.group for r in cases}):
        local = [r for r in cases if r.group==group]
        groups[group] = dict(cases=len(local),dotted=sum(r.dotted for r in local),
                             loss={k:loss(local,probs) for k,probs in methods.items()})
    average = {k:mean(row['loss'][k] for row in groups.values()) for k in methods}
    return dict(collections=groups,average=average)


def main():
    train,held = [],[]
    for r in map(json.loads,SCORE.open()):
        assert r['name'] != '08_huitieme_prelude'
        (held if r['group'] in RESERVE else train).append(r)
    assert {r['name'] for r in train}.isdisjoint(r['name'] for r in held)
    table = current_table(train)
    assert table == json.loads(BASE.read_text())['counts']
    result = dict(source=sha256(SCORE.read_bytes()).hexdigest(), incumbent=sha256(BASE.read_bytes()).hexdigest(),
                  held_groups=sorted(RESERVE), model=calibrate(train))
    OUT.write_text(json.dumps(result,allow_nan=False))
    model = json.loads(OUT.read_text())['model']
    print('Selection',model['selection']['average'])
    print('Offsets',model['parent'],model['child'],model['shift'])
    print('Training',model['train'])
    tests = [r for r in extract(held) if r.third and r.reachable_start]
    returns = [r for r in tests if r.return_third]
    assert {r.group for r in returns} == RESERVE
    result['held'] = {'all_thirds':evaluate(tests,table,model),
                      'other_thirds':evaluate([r for r in tests if not r.return_third],table,model),
                      'returns':evaluate(returns,table,model)}
    train_returns = Counter(r.context for r in extract(train) if r.return_third and r.reachable_start)
    test_returns = Counter(r.context for r in returns)
    cells = {}
    for context in sorted(train_returns.keys() | test_returns.keys()):
        p = forecast(table,context,4)
        cells[context[-1]] = dict(incumbent_counts=table.get(context[-1],[0,0]),
                                  train_returns=train_returns[context], held_returns=test_returns[context],
                                  phase=p, candidate=probability(odds(p)+model['shift']))
    assert all(0 < row['candidate'] < 1 for row in cells.values())
    result['placements'] = cells
    for name,data in result['held'].items():
        print(name,data['average'])
    OUT.write_text(json.dumps(result,indent=1,allow_nan=False)+'\n')


if __name__=='__main__':
    main()
