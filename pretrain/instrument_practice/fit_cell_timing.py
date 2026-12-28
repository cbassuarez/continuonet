"""Fit timing among competing printed subdivisions with the same attack count."""
from collections import Counter,defaultdict
from hashlib import sha256
import json
from math import log
from pathlib import Path
from random import Random
from statistics import mean
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cell_timing import LABELS,WIDTHS,context,label,key
from fit_time import SCORE,RESERVE
from fit_attacks import clear

LEVELS=('count','span','meter','phase','shape')
PRIOR=3
MINIMUM=(12,3,2)
EPS=1e-7


def extract(rows):
    lines=defaultdict(list)
    for r in rows:
        lines[tuple(r[k] for k in ('group','name','track','segment','voice','mc','volta'))].append(r)
    for (group,title,*_),line in lines.items():
        line.sort(key=lambda r:r['t'])
        for i,a in enumerate(line):
            ticks=[]
            pitches=[]
            for r in line[i:i+4]:
                d=round(960*r['d'])
                if (len(r['keys'])!=1 or not clear(r) or r['timesig']!=a['timesig']
                    or r['grace'] or r['after'] or r['beat']< -EPS or d<1
                    or r['beat']+r['d']>r['meter_q']+EPS or abs(d-960*r['d'])>EPS
                    or abs(r['t']-a['t']-sum(ticks)/960)>EPS
                    or abs(r['beat']-a['beat']-sum(ticks)/960)>EPS
                    or abs(r['holds'][0]-r['d'])>EPS
                    or pitches[-1:]==r['keys']):
                    break
                ticks.append(d)
                pitches.extend(r['keys'])
                if len(ticks)>=2 and sum(ticks) in WIDTHS:
                    ctx=context(a['timesig'],round(960*a['beat']),sum(ticks),pitches)
                    yield group,title,ctx,label(ticks)


def train(rows,shuffle=False):
    tables=defaultdict(lambda:defaultdict(Counter))
    rng=Random(42017)
    if shuffle:
        # Preserve the meter, length, pitch contour and all label frequencies.
        phases=defaultdict(list)
        for _,_,ctx,_ in rows:
            phases[ctx[:3]].append(ctx[3])
        for v in phases.values():
            rng.shuffle(v)
    for g,t,ctx,y in rows:
        if shuffle:
            ctx=(*ctx[:3],phases[ctx[:3]].pop(),ctx[4])
        for n in range(1,len(ctx)+1):
            tables[ctx[:n]][g,t][y]+=1
    out={}
    for ctx,titles in sorted(tables.items()):
        total=sum(titles.values(),Counter())
        support=[total.total(),len(titles),len({g for g,_ in titles})]
        labels=LABELS[int(ctx[0])]
        if len(ctx)==1:
            back={y:1/len(labels) for y in labels}
        else:
            if key(ctx[:-1]) not in out or any(a<b for a,b in zip(support,MINIMUM)):
                continue
            back=out[key(ctx[:-1])]['p']
        p={y:(PRIOR*back[y]+sum(c[y]/c.total() for c in titles.values()))/(PRIOR+len(titles)) for y in labels}
        assert min(p.values())>0 and abs(sum(p.values())-1)<1e-9
        out[key(ctx)]=dict(p=p,counts=dict(sorted(total.items())),support=support)
    return out


def assess(test,tables):
    held={}
    for group in sorted({g for g,*_ in test}):
        fitted,shuffled=tables(group)
        scores=defaultdict(lambda:defaultdict(list))
        seen=Counter()
        for g,title,ctx,y in test:
            if group!=g:continue
            for idx,level in enumerate(LEVELS,1):
                cell=key(ctx[:idx])
                if cell in fitted:
                    base=fitted[cell]['p'][y]
                    seen[level]+=1
                scores[title][level].append(-log(base))
                if idx==4:
                    cell=next(key(ctx[:j]) for j in (4,3,2,1) if key(ctx[:j]) in shuffled)
                    scores[title]['shuffle'].append(-log(shuffled[cell]['p'][y]))
        held[group]=dict(coverage=seen,titles=len(scores),
            loss={k:mean(mean(s[k]) for s in scores.values()) for k in (*LEVELS,'shuffle')})
    return held


def summary(groups):
    return {k:mean(r['loss'][k] for r in groups.values()) for k in (*LEVELS,'shuffle')}


def main():
    rows=list(map(json.loads,SCORE.open()))
    assert all(r['group']!='clavecin' or not r['name'].startswith('08_') for r in rows)
    source=[r for r in rows if r['group'] not in RESERVE]
    data=list(extract(source))
    def pair(x):return train(x),train(x,True)
    folds=assess(data,lambda group:pair([r for r in data if r[0]!=group]))
    fit,shuffled=pair(data)
    cv=summary(folds)
    assert all(len({g for g,t,*_ in data if title==t})==1 for title in {t for _,t,*_ in data})
    print('validation',len(data),cv,flush=True)
    # Choose phase on the eleven inner folds only. Never tune strength on held scores.
    accept=cv['phase']<min(cv['meter'],cv['shuffle'])
    frozen=json.dumps(fit,sort_keys=True,separators=(',',':'),allow_nan=False)
    other=list(extract([r for r in rows if r['group'] in RESERVE]))
    assert not {t for _,t,*_ in data}.intersection(t for _,t,*_ in other)
    held=assess(other,lambda g:(json.loads(frozen),shuffled))
    avg=summary(held)
    assert set(held)==RESERVE
    wins=sum(r['loss']['phase']<r['loss']['meter'] for r in held.values())
    accept=accept and wins>=4 and avg['phase']<min(avg['meter'],avg['shuffle'])
    print('held',len(other),avg,'wins',wins,'eligible',accept)
    for g,r in held.items():
        print(g,r['coverage'],[round(r['loss'][k],4) for k in (*LEVELS,'shuffle')])
    for t in ('pulse','1/2'):
        row=fit['2|960|4/4|'+t]
        print(t,row)
    report=dict(split=sorted(RESERVE),input=sha256(SCORE.read_bytes()).hexdigest(),
        prior=PRIOR,minimum=MINIMUM,folds=folds,validation=cv,held=held,average=avg,
        windows=[len(data),len(other)],phase_eligible=accept)
    path=HERE/'cell_timing.json'
    path.write_text(json.dumps({k:r for k,r in fit.items() if k.count('|') in (2,3)},
        sort_keys=True,separators=(',',':'),allow_nan=False)+'\n')
    report['weights']=sha256(path.read_bytes()).hexdigest()
    (HERE/'cell_timing_report.json').write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')


if __name__=='__main__':
    main()
