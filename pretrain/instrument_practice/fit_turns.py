"""Return after a nearby contact. Only aggregates leave the pinned study."""
from bisect import bisect_left
from collections import defaultdict
from itertools import combinations
import json
from pathlib import Path
from statistics import mean, median
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from fit_divisions import train, read, us, PINS
from opportunity import features


def visit(notes, a, b, low):
    voices=defaultdict(set)
    for m,on,off in notes:
        if m>=low and off-on>=50000 and on+50000<=b:
            voices[on].add(m)
    line=[(t,voices[t]) for t in sorted(voices)]
    present=clear=third=False
    for i,(t,keys) in enumerate(line):
        if 3*(t-a)>=b-a:
            break
        for j in range(i+1,len(line)):
            u,middle=line[j]
            if u-t<70000:
                continue
            for k in range(j+1,len(line)):
                v,last=line[k]
                if v-u<70000:
                    continue
                for root in keys & last:
                    for note in middle:
                        interval=abs(root-note)
                        if 1<=interval<=4:
                            present=True
                            third |= interval>=3
                            clear |= (i+2==k and root==max(keys)==max(last) and note==max(middle))
    return list(map(int,(present,clear,third)))


def extract():
    rows=[]
    for (work,player,take),score,cells,notes in read():
        times=[t for m,t,u in notes]
        periods=[]
        for i,c in sorted(cells.items()):
            if i-1 not in cells:
                periods=[]
            d=c['written']
            estimate=d*(median(periods) if periods else .75)
            periods=(periods+[c['seconds']/d])[-4:]
            if c['multi']:
                continue
            x=features(d,estimate,c['quarter_offset'],c['meter'])
            a,b=us(c['on']),us(c['end'])
            y=visit(notes[bisect_left(times,a):bisect_left(times,b)],a,b,max(48,c['bass']+3))
            assert y[1]<=y[0] and y[2]<=y[0]
            rows.append((work,player,x,y[0],y[1],estimate,y[2],(player,take),i,d))
    return rows


def pairs(rows,clock):
    strata=defaultdict(list)
    for r in rows:
        strata[r[8] if clock else (r[7],*r[2][1:3])].append(r)
    outcomes=defaultdict(list)
    for group,part in strata.items():
        for a,b in combinations(sorted(part,key=lambda r:r[5 if clock else 9]),2):
            if clock and b[5]<a[5]*1.2:
                continue
            if not clock and (b[9]<1.5*a[9] or max(a[5],b[5])>min(a[5],b[5])*1.1):
                continue
            outcomes[group if clock else group[0]].append(b[3]-a[3])
    changes=[x for group in outcomes.values() for x in group]
    return dict(groups=len(outcomes),pairs=len(changes),
                more=changes.count(1),less=changes.count(-1),
                delta=round(mean(map(mean,outcomes.values())),6) if outcomes else None)


def run():
    rows=extract()
    fit={name:train(rows,i) for i,name in [(3,'returning'),(4,'exposed')]}
    for name,r in fit.items():
        r['accepted']=all(w>0 for w in r['weights']['both'][-2:]) and all(
            metrics['loss']['both']<min(loss for k,loss in metrics['loss'].items() if k!='both')
            for metrics in r['held'].values())
    scores={}
    for w in range(1,6):
        part=[r for r in rows if r[0]==w]
        scores[w]=dict(n=len(part),visits=sum(r[3] for r in part),clear=sum(r[4] for r in part),
                       third=sum(r[6] for r in part),clock=pairs(part,True),written=pairs(part,False))
    return dict(inputs=PINS,models=fit,observed=scores)


if __name__=='__main__':
    result=run()
    (HERE/'turns.json').write_text(json.dumps(result,indent=1)+'\n')
    for w,row in result['observed'].items():
        print(w,row)
    for name,r in result['models'].items():
        print(name,r['accepted'],r['weights']['both'],r['held'])
