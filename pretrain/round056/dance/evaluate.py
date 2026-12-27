"""One fixed descriptive allocation test, preserving common support within each fold."""
from collections import Counter, defaultdict
from itertools import combinations
from math import log, log1p
from pathlib import Path
from statistics import mean
import json
import sys

D = Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from observe import digest, LOCAL, save, PLAN

NAMES = ('pooled','title','swapped','unlabelled','coin','matched')
CREDITS = json.loads((D/'editions.json').read_bytes())
INFO = CREDITS['works']
COUNTS = json.loads((LOCAL/'counts.json').read_bytes())
LABEL = {k:v['label'] for k,v in INFO.items()}


def average(rows):
    rows = list(rows)
    return {f:mean(r[f] for r in rows) for f in rows[0]} if rows else {}


def panel(group,meter):
    return sorted(k for k,v in INFO.items() if v['panel']==group and v['meter']==meter)


def cells(target,unique):
    p = 'u_' if unique else ''
    return {k:{(r['count'],r['beat']):(r[p+'bars'],r[p+target]) for r in data['cells']}
            for k,data in COUNTS.items()}


def excluded(i,k,composer,uploader,role):
    a,b = INFO[i],INFO[k]
    return (a['edition']==b['edition'] or a['work']==b['work']
            or (composer and a['composer']==b['composer'])
            or (uploader and a['uploader']==b['uploader'])
            or (role and a['role']!=b['role']))


def predict(bank,train,ctx,labels,label):
    rates = defaultdict(lambda:defaultdict(list))
    all_composers = defaultdict(list)
    for k in train:
        if ctx not in bank[k]:
            continue
        n,y = bank[k][ctx]
        author = INFO[k]['composer']
        rates[labels[k]][author].append(y/n)
        all_composers[author].append(y/n)
    if len(rates)<2:
        return
    def balanced(d):
        return mean(mean(values) for values in d.values())
    r = {l:balanced(groups) for l,groups in rates.items()}
    other, = set(r)-{label}
    pooled = .75*mean(r.values())+.125
    # Additional diagnostic, not a replacement decision. Averaging the two
    # title arms cancels the title contrast and exactly matches their smoothing.
    title,swap = (r[label]+pooled)/2,(r[other]+pooled)/2
    return pooled,title,swap,.75*balanced(all_composers)+.125,.5,(title+swap)/2


def test(train_ids,eval_ids,composer=True,uploader=True,role=False,unique=False,target='on',labels=LABEL):
    bank = cells(target,unique)
    scores = {}
    by_label = defaultdict(lambda:defaultdict(list))
    for k in eval_ids:
        train = [i for i in train_ids if not excluded(i,k,composer,uploader,role)]
        assert all(INFO[i]['meter']==INFO[k]['meter'] and i!=k for i in train)
        table = bank[k]
        n = y = 0
        total = Counter()
        counts = set()
        for ctx,(size,hits) in sorted(table.items()):
            preds = predict(bank,train,ctx,labels,labels[k])
            if not preds:
                continue
            n += size
            y += hits
            counts.add(ctx[0])
            for tag,p in zip(NAMES,preds,strict=True):
                assert 0<p<1
                total[tag] += -hits*log(p)-(size-hits)*log1p(-p)
                total[tag+'_brier'] += hits*(1-p)**2+(size-hits)*p**2
        row = scores[k] = dict(n=n,eligible=sum(v[0] for v in table.values()),hits=y,
                              supported=sorted(counts),train=train)
        if n:
            values = {key:val/n for key,val in total.items()}
            values['observed'] = y/n
            row.update(values)
            by_label[labels[k]][INFO[k]['composer']].append(values)
    arms = {}
    for l in sorted(set(labels[k] for k in eval_ids)):
        group = [r for k,r in scores.items() if labels[k]==l]
        authors = by_label[l]
        avg = average(average(w) for w in authors.values())
        arms[l] = dict(avg,authors=len(authors),works=sum(bool(r['n']) for r in group),
                      eligible=sum(r['eligible'] for r in group),scored=sum(r['n'] for r in group),
                      wins=sum(bool(r['n']) and r['title']<r['pooled'] for r in group))
    gain = (mean(arms[l]['pooled']-arms[l]['title'] for l in arms)
            if len(arms)==2 and all(v['scored'] for v in arms.values()) else None)
    return dict(arms=arms,gain=gain,works=scores)


def variants(ids,tests,keyboard=False):
    kw = dict(composer=not (keyboard and INFO[ids[0]]['meter']=='6/8'),uploader=not keyboard)
    result = {key:test(ids,tests,**kw,**config) for key,config in
              [('main',{}),('unique',dict(unique=True)),('interior',dict(target='inside'))]}
    if keyboard:
        result['uploader'] = test(ids,tests,**(kw|dict(uploader=True)))
        result['role'] = test(ids,tests,**kw,role=True)
        a,b = sorted({LABEL[k] for k in ids})
        actual = result['main']['gain']
        gains = []
        for chosen in combinations(ids,sum(LABEL[i]==a for i in ids)):
            labels = {k:a if k in chosen else b for k in ids}
            gain = test(ids,ids,**kw,labels=labels)['gain']
            gains.append(gain)
        result['permuted'] = dict(assignments=len(gains),scoreable=sum(g is not None for g in gains),
            at_least_observed=sum(g is not None and g>=actual-1e-10 for g in gains) if actual is not None else None,
            gains=gains)
    return result


def win(record):
    return (record['scored']>0 and all(record['title'+s]<record[alt+s] for s in ('','_brier')
                                      for alt in ('pooled','swapped','unlabelled')))


def summary(views,transfer):
    passes = {name:all(win(r) for r in v['arms'].values()) for name,v in
              [('main',views['main']),('unique',views['unique']),('transfer',transfer['main'])]}
    passes['two_each'] = all(r['works']>=2 for r in views['main']['arms'].values())
    passes['uploader_support'] = all(r['scored']>0 for r in views['uploader']['arms'].values())
    return dict(checks=passes,recommend=all(passes.values()))


def trim(value):
    if isinstance(value,float):
        return round(value,7)
    if isinstance(value,dict):
        return {k:trim(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):
        return [trim(v) for v in value]
    return value


def run():
    assert PLAN==digest(D/'PLAN.md') and digest(LOCAL/'counts.json')==CREDITS['counts_sha256']
    assert set(COUNTS)==set(INFO)
    for k,v in COUNTS.items():
        assert sum(v['filters'].values())==INFO[k]['bounds'][1]-INFO[k]['bounds'][0]
        for c in v['cells']:
            assert c['bars']>=c['u_bars']>=1 and c['count']>=2 and c['beat']>1
    report = dict(pins={p.name:digest(p) for p in (D/'PLAN.md',D/'editions.json',Path(__file__))},
                  coverage={k:{f:v[f] for f in ('filters','unique')} for k,v in COUNTS.items()})
    for meter in ('3/4','6/8'):
        pool = panel('keys',meter)
        views = variants(pool,pool,True)
        transfer = variants(pool,panel('other',meter))
        states = defaultdict(Counter)
        for k,item in views['main']['works'].items():
            for row in COUNTS[k]['cells']:
                if row['count'] in item['supported']:
                    states[LABEL[k]].update({f:row[f] for f in ('on','held_only','silent')})
        for label,data in states.items():
            assert sum(data.values())==views['main']['arms'][label]['scored']
            views['main']['arms'][label]['raw_states'] = dict(data)
        report['keyboard '+meter] = views
        report['transfer '+meter] = transfer
        report['decision '+meter] = summary(views,transfer)
    for meter in ('6/8','12/8'):
        pool = panel('other',meter)
        report['lines '+meter] = variants(pool,pool)
    report['arnold'] = dict(main=test(panel('keys','6/8'),panel('arnold','6/8')))
    for k,v in report.items():
        if 'main' not in v:
            continue
        print(k)
        for view,val in v.items():
            if view=='permuted':
                print(view,val['at_least_observed'],val['scoreable'])
                continue
            print(view,[(l,r['works'],r['scored'],r['eligible'],r['wins'],
                  *(round(r[key],4) for key in NAMES[:4] if r['scored'])) for l,r in val['arms'].items()])
    report = trim(report)
    save(LOCAL/'details.json',report)
    # Public, compact tables. Preserve main work reversals and every aggregate.
    for section in report.values():
        for name,v in section.items():
            if not isinstance(v,dict) or 'arms' not in v:
                continue
            if name!='main':
                del v['works']
            else:
                v['works'] = {k:{f:x for f,x in r.items() if f in ('scored','n','eligible','hits',*NAMES)}
                              for k,r in v['works'].items()}
    save(D/'results.json',report)


if __name__=='__main__':
    run()
