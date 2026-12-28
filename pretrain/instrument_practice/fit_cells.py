"""Title-balanced distributions for competing written cells, offline only."""
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
import json
from math import gcd, log
from pathlib import Path
from statistics import mean
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fit_time import SCORE, RESERVE
from meter_profile import idiom

WIDTHS = (.5, 1., 1.5, 2., 3.)
LABELS = ('1:1', '3:1', '1:3', '2:1', '1:2', '1:1:1', '1:1:2',
          '2:1:1', '1:2:1', '1:1:1:1', 'other')
LEVELS = ('uniform', 'global', 'width', 'meter', 'phase', 'idiom')
PRIOR = 3
MINIMUM = (12, 3, 2)
EPS = 1e-7


def ratio(ds):
    # MR05 includes triplets and quintuplets. Never snap an irregular value
    # to its nearest ordinary division of the beat.
    ticks = [round(d*960) for d in ds]
    if any(t < 1 or abs(d-t/960) > EPS for t,d in zip(ticks,ds)):
        return 'other'
    step = gcd(*ticks)
    cell = ':'.join(str(t//step) for t in ticks)
    return cell if cell in LABELS else 'other'


def context(r, width):
    phase = Fraction(r['beat']/r['beat_unit']).limit_denominator(960) % 1
    where = 'down' if abs(r['beat']) < EPS else 'pulse' if not phase else '+'+str(phase)
    style = idiom(r['name'])
    return (f'{width:g}', r['timesig'], where) + ((style,) if style != 'other' else ())


def extract(rows):
    lines = defaultdict(list)
    for r in rows:
        lines[tuple(r[k] for k in ('group','name','track','segment','voice','mc','volta'))].append(r)
    for (group, title, *_), line in lines.items():
        line.sort(key=lambda r:r['t'])
        for i, a in enumerate(line):
            ds, width = [], 0.
            for j in range(i, len(line)):
                r = line[j]
                if (r['tie_uncertain'] or r['tied_in'] or any(r['tie_times']) or r['d'] <= 0
                    or r['timesig'] != a['timesig'] or r['beat'] < -EPS
                    or abs(r['t']-a['t']-width) > EPS or abs(r['beat']-a['beat']-width) > EPS
                    or r['beat'] + r['d'] > r['meter_q'] + EPS):
                    break
                ds.append(r['d'])
                width += r['d']
                if width > WIDTHS[-1]+EPS:
                    break
                if len(ds) >= 2:
                    for w in WIDTHS:
                        if abs(width-w) <= EPS:
                            yield group, title, context(a,w), LABELS.index(ratio(ds))
                            break


def fit(rows):
    # Every title supplies one unit of mass to each context it visits.
    counts = defaultdict(lambda:defaultdict(Counter))
    for group, name, ctx, y in rows:
        for i in range(len(ctx)+1):
            counts[ctx[:i]][group,name][y] += 1
    table = {}
    uniform = [1/len(LABELS)]*len(LABELS)
    for key, by_title in sorted(counts.items()):
        total = sum(by_title.values(), Counter())
        support = (total.total(), len(by_title), len({g for g,_ in by_title}))
        if key and (key[:-1] not in table or any(n < m for n,m in zip(support, MINIMUM))):
            continue
        parent = table[key[:-1]]['p'] if key else uniform
        dist = [(PRIOR*parent[i]+sum(t[i]/t.total() for t in by_title.values()))/(PRIOR+len(by_title))
                for i in range(len(LABELS))]
        assert abs(sum(dist)-1.) < 1e-10 and min(dist) > 0
        table[key] = dict(support=support, counts=[total[i] for i in range(len(LABELS))],p=dist)
    return table


def evaluate(rows, table):
    per_title = defaultdict(lambda:defaultdict(list))
    hits = Counter()
    for group,name,ctx,y in rows:
        p = 1/len(LABELS)
        for depth,level in enumerate(LEVELS):
            if 0 < depth <= len(ctx)+1 and ctx[:depth-1] in table:
                p = table[ctx[:depth-1]]['p'][y]
                hits[level] += 1
            per_title[group,name][level].append(-log(p))
    return dict(windows=len(rows),titles=len(per_title),supported={k:hits[k] for k in LEVELS[1:]},
                loss={k:mean(mean(t[k]) for t in per_title.values()) for k in LEVELS})


def groups(rows, table=None):
    result = {}
    for group in sorted({r[0] for r in rows}):
        fitted = table if table is not None else fit([r for r in rows if r[0]!=group])
        result[group] = evaluate([r for r in rows if r[0]==group],fitted)
    return result


def summary(results):
    return {k:mean(item['loss'][k] for item in results.values()) for k in LEVELS}


def main():
    assert [ratio(x) for x in ((.75,.25),(.25,.75),(.25,.5,.25),(.125,)*5)] == [
        '3:1','1:3','1:2:1','other']
    train, held = [], []
    with SCORE.open() as f:
        for line in f:
            r = json.loads(line)
            assert not (r['group']=='clavecin' and r['name'].startswith('08_'))
            (held if r['group'] in RESERVE else train).append(r)
    # A title must belong to only one collection, even in the inner folds.
    ownership = {}
    for r in train + held:
        owner = ownership.setdefault(r['name'], r['group'])
        assert owner == r['group']
    train = list(extract(train))
    folds = groups(train)
    validation = summary(folds)
    selected = min(LEVELS,key=validation.get)
    table = fit(train)
    check = groups(list(extract(held)), table)
    assert set(check)==RESERVE
    print('Training validation', validation)
    print('Selected', selected)
    print('Held collections', summary(check))
    model = {'source':sha256(SCORE.read_bytes()).hexdigest(), 'widths':WIDTHS, 'labels':LABELS,
             'minimum_windows_titles_groups':MINIMUM, 'prior_titles':PRIOR,
             'folds':folds, 'validation':validation, 'selected':selected, 'held':check,
             'held_average':summary(check), 'contexts':{'|'.join(ctx) or 'all':row for ctx,row in table.items()}}
    def rounded(a):
        if isinstance(a,dict): return {k:rounded(v) for k,v in a.items()}
        if isinstance(a,list): return [rounded(v) for v in a]
        return round(a,8) if isinstance(a,float) else a
    result = rounded(model)
    for entry in result['contexts'].values():
        assert sum(entry['counts']) == entry['support'][0]
        assert abs(sum(entry['p']) - 1) < 1e-7 and min(entry['p']) > 0
    (HERE/'cells.json').write_text(json.dumps(result,separators=(',',':'),allow_nan=False)+'\n')


if __name__ == '__main__':
    main()
