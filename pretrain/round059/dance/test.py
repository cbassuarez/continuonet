"""Fixed within-meter estimate of the first upper restrike. Run after count.py."""
from collections import Counter, defaultdict
from itertools import combinations
from math import log, log1p
from statistics import mean
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from count import D,LOCAL,R56,INFO,o
assert o.digest(R56/'evaluate.py')=='53186c2b31430ea99360d28489f5ce7b10837c1ce3bcefe6442b32486e2bde85'
import evaluate as base
DATA = json.loads((LOCAL/'counts.json').read_bytes())
LABEL = base.LABEL
assert set(DATA)==set(LABEL)==set(INFO)


def cells(bass=True,only=None):
    result = {}
    for k,d in DATA.items():
        table = defaultdict(Counter)
        for r in d['cells']:
            if only and not r[only]:
                continue
            table[r['pos'],r['bass'] if bass else 'all'].update(r['freq'])
        result[k] = {ctx:(f.total(),f['half']+f['twothirds']+f['later']) for ctx,f in table.items()}
    return result


def test(train_ids,eval_ids,bass=True,only=None,composer=True,uploader=False,role=False,labels=LABEL):
    bank = cells(bass,only if only!='held' else None)
    query = cells(bass,only)
    plain = cells(False,only if only!='held' else None)
    rows = {}
    groups = defaultdict(lambda:defaultdict(list))
    for k in eval_ids:
        train = [i for i in train_ids if not base.excluded(i,k,composer,uploader,role)]
        assert all(INFO[i]['meter']==INFO[k]['meter'] and i!=k for i in train)
        total = Counter()
        n = y = 0
        for ctx,(size,hits) in query[k].items():
            p = base.predict(bank,train,ctx,labels,labels[k])
            if not p:
                continue
            pos = base.predict(plain,train,(ctx[0],'all'),labels,labels[k])[3]
            n+=size
            y+=hits
            for name,q in zip((*base.NAMES,'beat'),(*p,pos),strict=True):
                assert 0<q<1
                total[name]+= -hits*log(q)-(size-hits)*log1p(-q)
                total[name+'_brier']+=hits*(1-q)**2+(size-hits)*q**2
        row = rows[k] = dict(eligible=sum(v[0] for v in query[k].values()),n=n,hits=y)
        if n:
            losses = {name:t/n for name,t in total.items()}
            groups[labels[k]][INFO[k]['composer']].append(losses)
            row.update(losses)
    arms = {}
    for l in sorted({labels[k] for k in eval_ids}):
        a = [r for k,r in rows.items() if labels[k]==l]
        b = [r for r in a if r['n']]
        avg = base.average(base.average(v) for v in groups[l].values())
        arms[l] = dict(avg,eligible=sum(r['eligible'] for r in a),
                      n=sum(r['n'] for r in b),hits=sum(r['hits'] for r in b),
                      composers=len(groups[l]),works=len(b),
                      titlewins=sum(r['title']<r['pooled'] for r in b),
                      basswins=sum(r['unlabelled']<r['beat'] for r in b))
    gain = mean(r['pooled']-r['title'] for r in arms.values()) if len(arms)==2 and all(r['n'] for r in arms.values()) else None
    return dict(arms=arms,gain=gain,rows=rows)


def phases(ids):
    out={}
    for k in ids:
        p = DATA[k]
        stats = Counter()
        for r in p['cells']:
            f = Counter(r['freq'])
            stats.update(f)
            if r['two']:
                stats.update({'two_'+name:n for name,n in f.items()})
            if r['held']:
                stats.update({'held_'+name:n for name,n in f.items()})
        assert sum(stats[name] for name in ('third','twothirds','half','earlier','later'))==p['stats'].get('moving',0)
        out[k]=dict(label=LABEL[k],phase=stats,
                    **{f:p['stats'].get(f,0) for f in ('bars','kept','excluded','moving','only_start','no_start')})
    return out


def wins(arms):
    return all(r['n'] and all(r['title'+s]<r[a+s] for s in ('','_brier')
                               for a in ('pooled','swapped','matched','unlabelled','beat'))
               for r in arms.values())


def run():
    out = {}
    for meter in ('3/4','6/8','12/8'):
        ids = base.panel('keys',meter)
        other = base.panel('other',meter)
        data=out[meter]={'within_other':test(other,other,bass=False,uploader=True)}
        if not ids:
            continue
        for name,kw in [('primary',{}),('unique',dict(only='unique')),('two',dict(only='two')),
                        ('held',dict(only='held')),('position',dict(bass=False)),
                        ('role',dict(role=True)),('uploader',dict(uploader=True))]:
            data[name] = test(ids,ids,composer=meter=='3/4',**kw)
        data['transfer']=test(ids,other,bass=False,uploader=True)
        if meter=='6/8':
            data['arnold']=test(ids,base.panel('arnold',meter),bass=True,uploader=True)
        a,b = sorted({LABEL[k] for k in ids})
        gains = [test(ids,ids,composer=meter=='3/4',labels={k:a if k in choice else b for k in ids})['gain']
                 for choice in combinations(ids,sum(LABEL[i]==a for i in ids))]
        gain = data['primary']['gain']
        data['assignments'] = dict(total=len(gains),scorable=sum(g!=None for g in gains),
                                   at_least=sum(g!=None and g>=gain-1e-10 for g in gains) if gain!=None else None)
        checks = {k:wins(data[k]['arms']) for k in ('primary','unique','two','transfer')}
        checks.update({k:all(v['works']>0 for v in data[k]['arms'].values()) for k in ('uploader','role')})
        checks['two_works']=all(v['works']>=2 for v in data['primary']['arms'].values())
        data['gates']=dict(checks,recommend=all(checks.values()))
    o.save(LOCAL/'full.json',out)
    compact = {m:{k:v.get('arms',v) for k,v in obj.items()} for m,obj in out.items()}
    for m,obj in compact.items():
        for k,arms in obj.items():
            if k in ('gates','assignments'):
                print(m,k,arms)
                continue
            for label,r in arms.items():
                print(m,k,label,r['works'],r['hits'],r['n'],r['eligible'],r['titlewins'],r['basswins'],
                      *(f"{r[v]:.3f}" for v in ('pooled','title','swapped','matched','unlabelled','beat','pooled_brier','title_brier') if v in r))
    o.save(D/'results.json',dict(results=compact,phases=phases(INFO),counts_sha256=o.digest(LOCAL/'counts.json'),
                               plan_sha256=o.digest(D/'PLAN.md')))
if __name__=='__main__':
    run()
