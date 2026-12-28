"""Measure secondary upper contacts over a stable bass using pinned ACoRD alignments."""
from bisect import bisect_left
import json
import math
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'round059/contacts')]
from observations import read,us,PINS
from opportunity import features
from fit_time import fit,report,arrays
import numpy as np


def extract():
    rows=[]
    for (work,player,take),score,cells,notes in read():
        times=[t for m,t,u in notes]
        periods=[]
        for i,r in sorted(cells.items()):
            if i-1 not in cells:
                periods=[]
            d=r['written']
            estimate=d*(median(periods) if periods else .75)
            periods=(periods+[r['seconds']/d])[-4:]
            if r['multi']:
                continue
            x=features(d,estimate,r['quarter_offset'],r['meter'])
            a,b=us(r['on']),us(r['end'])
            third=a+(b-a)/3
            early=[]
            steps=set()
            for m,t,u in notes[bisect_left(times,a):bisect_left(times,a+5*(b-a)/6)]:
                if m<max(r['bass']+3,48) or u-t<50000:
                    continue
                if t<third:
                    early.append((m,t))
                else:
                    steps.update(abs(m-p) for p,on in early if t-on>=90000)
            rows.append((work,player,x,int(bool({0,1,2}&steps)),int(0 in steps),estimate))
    return rows


def train(rows,target):
    prior=json.loads((HERE/'time.json').read_text())['pretrain']
    training=[r for r in rows if r[0]<=3]
    held=[r for r in rows if r[0]>3]
    groups=dict(constant=[0],context=[0,1,2],written=[0,1,2,3],clock=[0,1,2,4],both=list(range(5)))
    weights={k:fit(training,ids,None if k=='constant' else prior['written' if 3 in ids else 'context'],target=target)
             for k,ids in groups.items()}
    weights.update(shuffled=fit(training,range(5),prior['written'],shuffle=True,target=target),
                   scratch=fit(training,range(5),target=target))
    scores=report(held,weights,target)
    def rate_loss(data,rate):
        _,y,m=arrays(data,target)
        times=np.array([r[5] for r in data])
        return float(m@np.where(y,-np.log(-np.expm1(-rate*times)),rate*times))
    # Fit the constant-rate rival on training works alone.
    lo,hi=.00001,10.
    for _ in range(48):
        a,b=(lo*2+hi)/3,(lo+hi*2)/3
        if rate_loss(training,a)<rate_loss(training,b):
            hi=b
        else:
            lo=a
    for g in scores:
        scores[g]['loss']['constant_rate']=round(rate_loss([r for r in held if r[0]==g],lo),7)
    probes=[]
    for d,seconds in [(1,.5),(1,1),(2,1),(2,2)]:
        x=features(d,seconds,0,'4/4')
        probes.append([d,seconds,round(1/(1+math.exp(-np.dot(x,weights['both']))),5)])
    return dict(weights=weights,rate=lo,training=report(training,weights,target),held=scores,probes=probes)


if __name__=='__main__':
    data=extract()
    result=dict(inputs=PINS,continued=train(data,3),renewed=train(data,4))
    for k in ('continued','renewed'):
        print(k,result[k]['held'],result[k]['probes'])
    (HERE/'divisions.json').write_text(json.dumps(result,indent=1,allow_nan=False)+'\n')
