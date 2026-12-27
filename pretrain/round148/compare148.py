"""Pair the interior fifths by complete request. Keep every refusal in the denominator."""
from collections import Counter
from pathlib import Path
from statistics import median
import sys,json
D=Path(__file__).resolve().parent
P=D.parent
sys.path.insert(0,str(P/'round143'))
from retained143 import read,jobs,digest

VERSIONS=dict(transfer=[143,144,145,146,147,148],later=[144,145,146,147,148],
              guard=[144,146,148],further=[148])
def summarize(rows,keys):
    items=[rows[k]for k in keys]
    edges=[e for y in items for e in y.get('edges',())]
    stats=dict(contacts=sum(y['total']for y in items),
               inside=sum(y.get('attacks',0)for y in items),
               added=sum(y.get('retakes',0)for y in items),
               onApproach=sum(len(y.get('front',()))for y in items),
               returningRoot=sum(bool(y.get('renewed'))for y in items),
               weakMs=round(sum(y.get('weak',0)for y in items),2))
    if edges:
        stats.update(edgeCount=len(edges),medianReleaseMs=round(median(z[2]for z in edges),2),
                     medianAttackMs=round(median(z[3]for z in edges),2),
                     medianToDecayMs=round(median(z[4]for z in edges),2))
    return stats

def compare(a,b):
    assert a.keys()==b.keys()
    changed=[]
    for k,x in a.items():
        y=b[k]
        assert x.get('failed')is None and y.get('failed')is None
        assert (x['midi']==y['midi'])==(x['keys']==y['keys'] and x['clock']==y['clock'])
        if x['midi']!=y['midi']:changed.append(k)
    metrics=('clock','lower','written','prefix','directed','gestures')
    diff=Counter(f for k in changed for f in metrics if a[k].get(f)!=b[k].get(f))
    return dict(count=len(changed),others=diff,before=summarize(a,changed),after=summarize(b,changed),
        weakRiseMs=round(max((b[k]['weak']-a[k]['weak']for k in changed),default=0),2),
        gained=sum(bool(b[k].get('actual'))and not a[k].get('actual')for k in changed),
        lost=sum(bool(a[k].get('actual'))and not b[k].get('actual')for k in changed))

def result():
    results={}
    for tag,versions in VERSIONS.items():
        tests=list(jobs(tag));base=read(142,tag)
        assert len(base)==len(tests)=={'transfer':96,'later':144,'guard':108,'further':96}[tag]
        assert base.keys()=={k for k,c,w in tests}
        rounds=results[tag]=dict(requests=digest(tests),tested=len(tests),rounds={})
        data={}
        for v in [142]+versions:
            rows=data[v]=read(v,tag)
            totals=Counter(y['degree']for y in rows.values()if y.get('actual'))
            r=rounds['rounds'][str(v)]=dict(keys=digest({k:y['keys']for k,y in rows.items()}),
                actual=sum(totals.values()),byThird=totals,contacts=sum(y['total']for y in rows.values()))
            if v==142:continue
            d=r['against142']=compare(base,rows)
            if tag=='guard':assert not d['count']
            if v!=143:
                assert not d['others'] and d['count']==d['gained'] and not d['lost'] and d['weakRiseMs']<=200.01
                for name,y in rows.items():
                    if y['midi']==base[name]['midi']:continue
                    assert y['actual']and not y['wrong']and y['third']and not y['faults']
                    assert len(y['common'])==1 and y['log']['selected']
                    assert y['quality']==(4 if y['degree']=='V'else 3)
                    assert len(y['lines'])==3
        if tag in ('transfer','later'):
            rounds['against146']=compare(data[146],data[148])
            assert not rounds['against146']['lost']and not rounds['against146']['gained']
            rounds['backoff']=compare(data[147],data[148])
            assert rounds['backoff']['gained']==int(tag=='later')
    return results

if __name__=='__main__':
    for group,panel in result().items():
        print(group,[row['actual']for row in panel['rounds'].values()])
