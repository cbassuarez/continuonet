"""Replay deployed support and hold out ambiguous catalogue and editor clusters."""
from collections import defaultdict,Counter
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import fit as f
from sources import OUT,HERE,write
import dance25 as model


def clusters():
    catalog=json.loads((OUT/'catalog.json').read_bytes())
    links={k:{k} for k in f.TRAIN}
    rows=defaultdict(list)
    for k in f.TRAIN:
        rows['composer',f.GROUP[k][0]].append(k)
        rows['edition',f.INFO['credits'][k]['url'].split('/scores/')[0]].append(k)
        for key in ('best_path','best_arrangement','best_unique_arrangement'):
            label=catalog[k][key]
            if label and label!='NA':
                rows[key,label].append(k)
    flags=[]
    for (kind,label),ids in rows.items():
        if len(ids)<2:
            continue
        for i in ids:
            links[i].update(ids)
        if len({f.GROUP[i][0] for i in ids})>1:
            flags.append(dict(field=kind,ids=ids))
    for i in f.TRAIN:
        prev=set()
        while prev!=links[i]:
            prev=links[i].copy()
            for k in prev:
                links[i].update(links[k])
    return flags,links


def sensitivity(task,links,source=False,language=False,role=False,matched=None,actual=False,concerts=False):
    sample=f.EXTERNAL if source else f.TRAIN
    scores={}
    n=0
    for k in sample:
        composer,name,genre,texture,lang=f.GROUP[k]
        if concerts and genre not in ('C','S'):
            continue
        train=[i for i in f.TRAIN if i not in links.get(k,()) and f.GROUP[i][0]!=composer and
               (not language or f.GROUP[i][-1]==lang) and (not role or f.GROUP[i][-2]==texture)]
        estimate=f.Estimate(task,'all',train)
        if actual:
            totals=defaultdict(lambda:[0.,0.])
            total=0
            for (sig,prev),counts in estimate.targets[k].items():
                if prev=='-':
                    continue
                ref=estimate.estimate(sig)
                if not ref or ref['composers']<2:
                    continue
                current=estimate.estimate(sig,prev)
                if not current or current['composers']<2:
                    current=ref
                if source:
                    prior=dict(density=int(prev[0]),withdraw={'n':False,'y':True,'?':None}[prev[1]])
                    q=model.predict(sig,prior)
                    for label in ('chaconne','passacaille','sicilienne'):
                        assert model.predict(sig,prior,label)==q
                    expected=current['p'] if task=='density' else current['p'][1]
                    if task in ('density','renew'):
                        assert q[task]==expected
                for key,r in (('meter',ref),('context',current)):
                    for j,v in enumerate(f.losses(counts,r['p'])):
                        totals[key][j]+=sum(counts)*v
                total+=sum(counts)
            if total:
                scores[k]={key:[v/total for v in vs] for key,vs in totals.items()}
                n+=total
        else:
            support,p=estimate.assess(k,matched)
            if p:
                scores[k]=p
                n+=support['n']
    out=f.summary(scores,matched)
    out['opportunities']=n
    out['groups']=dict(Counter(f.GROUP[k][2] for k in scores))
    return out


def displaced(task,source=False):
    # Exact expectation over reassignment within one held work and meter.
    # Aggregating by the activity opportunity preserves the marginal context
    # and response distributions, erasing their particular association.
    rows={}
    for k in f.EXTERNAL if source else f.TRAIN:
        training=tuple(j for j in f.TRAIN if f.GROUP[k][0]!=f.GROUP[j][0])
        fit=f.Estimate(task,'all',training)
        groups=defaultdict(list)
        for (sig,prior),counts in fit.targets[k].items():
            if prior=='-':
                continue
            baseline=fit.estimate(sig)
            if not baseline or baseline['composers']<2:
                continue
            estimate=fit.estimate(sig,prior)
            if not estimate or estimate['composers']<2:
                estimate=baseline
            groups[sig].append((counts,estimate['p']))
        totals=defaultdict(lambda:[0.,0.])
        n=0
        for events in groups.values():
            pooled=f.columns([a for a,p in events])
            for a,p in events:
                for name,r in [('context',a),('displaced',pooled)]:
                    for j,v in enumerate(f.losses(r,p)):
                        totals[name][j]+=v*sum(a)
                n+=sum(a)
        if n:
            rows[k]={mode:[v/n for v in data] for mode,data in totals.items()}
    return dict(losses=f.average_work(rows),wins=sum(r['context'][0]<r['displaced'][0] for r in rows.values()),
                works=len(rows))


def check():
    assert model.previous('3/4',[0,0,1,2],[.5,1.,1.5,3.])==dict(density=1,withdraw=False)
    assert model.previous('6/8',[-1,3],[.3])==dict(density=0,withdraw=True)
    assert model.previous('6/8',[],[])==dict(density=0,withdraw=None)
    assert model.previous('3/4',[0,1,1.25,2],[.5,1.125,1.6,2.75])==dict(density=2,withdraw=True)
    assert model.previous('6/8',[0],[2.625])['withdraw']
    assert not model.previous('6/8',[0],[2.625001])['withdraw']
    assert model.previous('3/4',[0,1],[15])==model.previous((3,4),[0,1],[3])
    assert model.predict('3/2')['renew'] is None
    assert model.exemplar('buxtehude-buxwv161','3/2')['renew'] is not None
    assert model.exemplar('buxtehude-buxwv161','3/4')['renew'] is None
    assert len(model.exemplars())==18
    for sig in model._load()['meters']:
        for d in range(4):
            for status in (True,False,None):
                obs=dict(density=d,withdraw=status)
                p=model.predict(sig,obs)
                for kind in ('chaconne','passacaille','sicilienne','gigue'):
                    assert p==model.predict(sig,obs,kind)
                if p['density'] is not None:
                    assert abs(sum(p['density'])-1)<1e-12 and min(p['density'])>0
                for task in ('renew','withdraw','dotted'):
                    assert p[task] is None or 0<p[task]<1
    for version in ('all','unique'):
        for k,work in f.BANK.items():
            expected=f.INFO['credits'][k]['bars' if version=='all' else 'unique']
            assert expected==sum(sum(r[2:6]) for r in work[version])
            for r in work[version]:
                assert len(r)==12
                pulse=model.meter(r[0])[1]
                assert sum(r[6:8])==pulse*sum(r[2:6])
                assert sum(r[8:10])<=sum(r[2:6])
                assert sum(r[10:12])<=sum(r[6:8])


def main():
    f.read()
    check()
    flags,links=clusters()
    results=dict(shared=flags,contexts={},titles={},counts={})
    for task in ('density','renew','withdraw','dotted'):
        context=dict(cluster=sensitivity(task,links),supported=sensitivity(task,{},actual=True),
                     external=sensitivity(task,{},actual=True,source=True),
                     external_named=sensitivity(task,{},actual=True,source=True,concerts=True))
        results['contexts'][task]=context
        results.setdefault('displaced',{})[task]=dict(held=displaced(task),external=displaced(task,True))
        titles={}
        for sig in f.PAIR:
            titles[sig]=dict(cluster=sensitivity(task,links,matched=sig),
                             same_role=sensitivity(task,{},role=True,matched=sig),
                             same_language=sensitivity(task,{},language=True,matched=sig))
        results['titles'][task]=titles
        print(task,{k:(r['works'],[round(y[0],4) for y in r['losses'].values()]) for k,r in context.items()})
    counts=defaultdict(Counter)
    for k,group in f.GROUP.items():
        for row in f.BANK[k]['all']:
            d=counts[group[2]+' '+row[0]]
            d.update(dict(bars=sum(row[2:6]),renew=row[7],pulses=sum(row[6:8]),withdraw=row[9],
                          sounding=sum(row[8:10]),equal=row[10],dotted=row[11]))
    results['counts']=dict(counts)
    write(HERE/'review.json',results)


if __name__=='__main__':
    main()
