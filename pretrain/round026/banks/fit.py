"""A bounded notation study. Work-balanced held metrics use disjoint score groups."""
from collections import Counter,defaultdict
from statistics import mean
from random import Random
from math import log
import gzip,json
import scores as s
from extract import shard,sha,write,FIELDS
import law26

ARMS=('pooled','clock','past','small','without_added','shuffle','full')
HEADS=law26.TASKS
SEED=260831


def rows(file):
    raw=gzip.decompress(shard(file).read_bytes())
    if sha(raw)!=file['sha']:
        raise ValueError('Unexpected features')
    for row in json.loads(raw):
        assert len(row)==len(FIELDS)
        yield row


def split():
    inventory=json.loads((s.HERE/'inventory.json').read_bytes())
    assert inventory['fields']==list(FIELDS)
    raw=(s.HERE/'editions.json').read_bytes()
    assert sha(raw)==inventory['editions']
    groups=defaultdict(list)
    for row in json.loads(raw):
        if 'reject' not in row:
            groups[row['group']].append(row)
    for grp in groups.values():
        assert len({(r['source'],r['split']) for r in grp})==1
    return groups


def examples(files):
    out=defaultdict(list)
    def add(name,label):
        out[name].append((tags,HEADS[name].index(label)))
    for file in files:
        for r in rows(file):
            task,bar,pulse,beat,d,prior,before,goal,n,lab,early,end,grace,v,count,top=r
            tags=law26.buckets(bar/s.PPQ,pulse/s.PPQ,beat/s.PPQ,d/s.PPQ,
                    prior/s.PPQ if prior is not None else None,before,goal,top)
            if task=='sign':
                add('mark','plain' if lab=='plain' else 'marked')
                if lab!='plain':
                    add('family',lab)
                if grace is not None:
                    add('grace_into',grace)
            else:
                assert task=='path' and d==pulse and (n>0)==(lab!='direct')
                add('move','active' if n else 'direct')
                if n:
                    add('shape',lab)
                    add('begin',HEADS['begin'][early])
                    add('join',end)
    return out


def accumulate(head,opps,k,rng=None):
    mass=min(1.,800/len(opps))
    y=[y for tags,y in opps]
    if rng:
        rng.shuffle(y)
    for (tags,_),label in zip(opps,y,strict=True):
        for table,index in zip(head,('all',*tags),strict=True):
            if index not in table:
                table[index]=[0.]*k
            table[index][label]+=mass


def training(groups):
    models={arm:{name:[{} for _ in range(5)] for name in HEADS}
            for arm in ('small','without_added','shuffle','full')}
    rng=Random(SEED)
    for group,files in sorted(groups.items()):
        if files[0]['split']!='train':
            continue
        for name,opps in examples(files).items():
            for arm,model in models.items():
                if arm=='small' and files[0]['exposure']!='R024':
                    continue
                if arm=='without_added' and files[0]['exposure']=='added':
                    continue
                accumulate(model[name],opps,len(HEADS[name]),rng if arm=='shuffle' else None)
    return models


def predict(models,name,tags,arm):
    if arm in ('pooled','clock','past'):
        return law26.probabilities(models['full'][name],tags,arm)
    return law26.probabilities(models[arm][name],tags)


def evaluate(models,opps):
    metrics={}
    for name,items in opps.items():
        results=metrics[name]={}
        counts=Counter(HEADS[name][y] for _,y in items)
        results.update(n=len(items),counts=counts)
        distinct=set(t for t,y in items)
        for arm in ARMS:
            distributions={t:predict(models,name,t,arm) for t in distinct}
            loss=brier=positive=hits=0.
            for t,y in items:
                p=distributions[t]
                nll=-log(p[y])
                loss+=nll
                brier+=1+sum(x*x for x in p)-2*p[y]
                if y and name=='mark':
                    positive+=nll
                    hits+=1
            n=len(items)
            results[arm]=dict(loss=loss/n,brier=brier/n,marked=positive/hits if hits else None)
    return metrics


def aggregate(records):
    stats={}
    for name in HEADS:
        cases=[r[name] for r in records if name in r]
        if not cases:
            continue
        counts=sum((Counter(r['counts']) for r in cases),Counter())
        z=stats[name]=dict(n=sum(counts.values()),groups=len(cases),counts=counts)
        for arm in ARMS:
            m=z[arm]={key:mean(r[arm][key] for r in cases) for key in ('loss','brier')}
            m['beaten_by_full']=sum(r[arm]['loss']>r['full']['loss'] for r in cases)
            values=[r[arm]['marked'] for r in cases if r[arm]['marked'] is not None]
            if values:
                m['marked']=mean(values)
            m.update({k:round(v,7) for k,v in m.items()})
        rivals=('pooled','clock','small','shuffle')
        z['checks']=dict(support=z['n']>=20 and z['groups']>=3 and len(counts)>=2,
                         loss=all(z['full']['loss']<z[k]['loss'] for k in rivals),
                         brier=all(z['full']['brier']<=z[k]['brier'] for k in rivals))
        if name=='mark':
            z['checks']['positive']=all(z['full'].get('marked',1e10)<=z[k].get('marked',0)
                                         for k in ('small','clock'))
        z['passed']=all(z['checks'].values())
    return stats


def main():
    groups=split()
    models=training(groups)
    weights=models['full']
    write(s.HERE/'tables.json',weights)
    loaded=json.loads((s.HERE/'tables.json').read_bytes())
    assert loaded==weights
    models['full']=loaded
    by=defaultdict(dict)
    for group,files in sorted(groups.items()):
        tag=files[0]['split']
        if tag!='train':
            tag=files[0]['source']+'/'+tag
        by[tag][group]=evaluate(models,examples(files))
    results={tag:aggregate(work.values()) for tag,work in by.items()}
    gates={}
    for name in HEADS:
        passing=[tag for tag,z in results.items() if tag!='train' and z.get(name,{}).get('passed')]
        gates[name]=dict(collections=passing,
            eligible={'scarlatti_sonatas/dev','scarlatti_sonatas/late','bach_en_fr_suites/test',
                      'cpe_bach_keyboard/test'}.issubset(passing))
        print(name,gates[name])
    counts={name:dict(buckets=sum(map(len,layers)),values=sum(map(len,layers))*len(HEADS[name]),
                      nonzero=sum(x>0 for layer in layers for v in layer.values() for x in v))
            for name,layers in loaded.items()}
    report=dict(seed=SEED,trained=counts,groups=len(groups),gate=gates,sets=results,
                sha256={k:sha((s.HERE/k).read_bytes()) for k in ('tables.json','editions.json','inventory.json')})
    write(s.HERE/'results.json',report)
    write(s.OUT/'by_work.json',by)


if __name__=='__main__':
    main()
