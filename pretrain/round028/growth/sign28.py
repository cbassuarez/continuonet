"""Incremental transfer test using frozen R026 counts and its original back-off equations."""
from collections import defaultdict
from copy import deepcopy
from random import Random
import sys,json,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from learn28 import ledger,read
from stream28 import old,digest,dump,PPQ
import fit as fit26
import law26
import numpy as np


def hosts(file):
    for row in read(file)[0]:
        task,bar,pulse,beat,d,pd,last,goal,_,lab,_,_,_,_,_,top=row
        assert task=='sign'
        tags=law26.buckets(bar/PPQ,pulse/PPQ,beat/PPQ,d/PPQ,pd/PPQ if pd is not None else None,last,goal,top)
        yield tags,int(lab!='plain')


def train(files):
    raw=(old.HERE/'tables.json').read_bytes()
    assert digest(raw)=='7d8902213192b230bdb6059a8b48377134f742cb90dbd8e3e8eb0376d48d03bf'
    base=json.loads(raw)['mark']
    models=dict(old=base,expanded=deepcopy(base),shuffle=deepcopy(base),extra_only=[{} for _ in base])
    rng=Random(281814)
    groups=defaultdict(list)
    for r in files:
        if r['source']!='prior' and r['split']=='train' and r['signs']:
            groups[r['group']].append(r)
    for gr,rows in sorted(groups.items()):
        clean=[]
        shuffle=[]
        for f in rows:
            a=list(hosts(f))
            y=[b for _,b in a]
            rng.shuffle(y)
            clean.extend(a)
            shuffle.extend((v[0],b) for v,b in zip(a,y,strict=True))
        for name in ('expanded','extra_only','shuffle'):
            fit26.accumulate(models[name],shuffle if name=='shuffle' else clean,2)
    return models


def evaluate(groups,models):
    names=(*models,'clock','past','constant')
    score=[]
    count=positive=0
    cache={}
    for xs in groups.values():
        if not xs:
            continue
        y=np.array([a[1] for a in xs])[:,None]
        count+=len(y)
        positive+=int(y.sum())
        for t,_ in xs:
            if t not in cache:
                cache[t]=[law26.probabilities(models.get(k,models['expanded']),t,
                          'full' if k in models else 'pooled' if k=='constant' else k)[1] for k in names]
        p=np.array([cache[t] for t,_ in xs])
        loss=-np.log(np.where(y,p,1-p))
        score.append((loss.mean(axis=0),((p-y)**2).mean(axis=0),p.mean(axis=0),
                     loss[y[:,0]==1].mean(axis=0) if y.sum() else None,float(y.mean())))
    def avg(values):
        return round(float(np.mean(values)),7) if values else None
    stats={}
    for i,name in enumerate(names):
        stats[name]=dict(loss=avg([v[0][i] for v in score]),brier=avg([v[1][i] for v in score]),
            expected=avg([v[2][i] for v in score]),positive=avg([v[3][i] for v in score if v[3] is not None]),
            expanded_better=int(sum(v[0][1]<v[0][i] for v in score)))
    good=stats['expanded']
    passed=(positive>=10 and sum(v[3] is not None for v in score)>=3 and
        all(good['loss']<stats[k]['loss'] and good['brier']<stats[k]['brier'] and
            good['positive']<=stats[k]['positive'] for k in ('old','clock','shuffle')))
    return dict(groups=len(score),positive_groups=sum(v[3] is not None for v in score),
                rate=avg([v[-1] for v in score]),n=count,marks=positive,scores=stats,passed=bool(passed))


def main():
    start=time.perf_counter()
    files=ledger()
    models=train(files)
    dump(HERE/'sign_counts.json',models['extra_only'])
    sets=defaultdict(lambda:defaultdict(list))
    for f in files:
        if f['source']!='prior' and f['split']=='test':
            sets[f['composer']][f['group']].extend(hosts(f))
    for gr,rows in fit26.split().items():
        if rows[0]['split']!='train':
            name=rows[0]['source']+'/'+rows[0]['split']
            sets[name][gr].extend(fit26.examples(rows).get('mark',[]))
    results={}
    for name,groups in sorted(sets.items()):
        r=results[name]=evaluate(groups,models)
        print(name,r['n'],r['marks'],r['positive_groups'],r['passed'],
           {s:round(m['loss'],5) for s,m in r['scores'].items()})
    new=[k for k,v in results.items() if '/' not in k and v['passed']]
    prior=[k for k,v in results.items() if '/' in k and v['passed']]
    dump(HERE/'signs.json',dict(sets=results,passed_held=new,passed_earlier=prior,
                              seconds=round(time.perf_counter()-start,2)))


if __name__=='__main__':
    main()
