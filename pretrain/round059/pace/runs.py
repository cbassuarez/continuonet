"""Descriptive key timing, retaining no event or pitch records outside memory."""
from pathlib import Path
from collections import Counter
from bisect import bisect_left
from math import exp,log
from statistics import fmean,pstdev
import json,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'contacts'))
from observations import read,digest,us
import numpy as np

def candidates(keys,allow,min_gap):
    seq=[]
    for i,r in enumerate(keys):
        p,t,e=r
        compact=(i>0 and t-keys[i-1][1]<min_gap or i+1<len(keys) and keys[i+1][1]-t<min_gap)
        legal=not compact and e-t>=20000 and p%12 in allow
        if seq and (not legal or not 2<=abs(p-seq[-1][0])<=12 or t-seq[-1][1]>320000):
            yield seq
            seq=[]
        if legal:seq.append(r)
    if seq:yield seq

def runs(parts,compact=16000,anticipate=45000):
    results=[]
    c=Counter()
    for tag,score,cells,notes in parts:
        times=[r[1] for r in notes]
        for j,r in sorted(cells.items()):
            if r['multi']:
                c['divided']+=1
                continue
            threshold=max(48,r['bass']+3)
            a=us(r['on'])-anticipate
            z=us(r['end'])-anticipate
            keys=[x for x in notes[bisect_left(times,a):bisect_left(times,z)] if x[0]>=threshold]
            harmony=set(score[j]['parts'][0]['tones'])|{r['bass']%12}
            count=0
            for seq in candidates(keys,harmony,compact):
                n=len(seq)
                if n<3:continue
                ps,ts,es=zip(*seq)
                steps=[y-x for x,y in zip(ps,ps[1:])]
                if len(set(ps))<3 or max(ps)-min(ps)>16 or max(map(abs,steps))<3:continue
                gaps=[(b-a)/1000 for a,b in zip(ts,ts[1:])]
                over=[(e-b)/1000 for e,b in zip(es,ts[1:])]
                turn=min(steps)<0<max(steps)
                other=any(k not in set(ps) and k>=threshold and t<ts[0] and e>=ts[-1]+32000
                          for k,t,e in notes[:bisect_left(times,ts[0])])
                results.append(dict(tag=tag,site=j,n=n,gaps=gaps,over=over,up=min(steps)>0,
                     chord=min(es)>=ts[-1]+32000,turn=turn,other=other,repeated=n>len(set(ps)),
                     beat=1000*r['seconds']/r['written'],pulse=r['pulse'],denom=int(r['meter'].split('/')[1]),
                     age=(ts[0]-us(r['on']))/1000,manual=r['source']!='auto'))
                count+=1
            c['with_run' if count else 'no_run']+=1
    assert sum(c.values())==16122
    return results,dict(c)
def groups(rows):
    return dict(short=[r for r in rows if r['n']==3],rise=[r for r in rows if r['n']==3 and r['up'] and r['chord']],
        longer=[r for r in rows if r['n']>=4],wave=[r for r in rows if r['n']>=6])
if __name__=='__main__':
    rows,c=runs(read())
    print(c)
    for w in ('train',4,5):
        for k,v in groups([r for r in rows if (r['tag'][0]<4 if w=='train' else r['tag'][0]==w)]).items():
            if not v:print(w,k,'empty');continue
            print(w,k,len(v),len({(r['tag'][0],r['site'])for r in v}),[round(x,1)for x in np.quantile([g for r in v for g in r['gaps']],[.1,.5,.9])],round(float(np.median([pstdev(r['gaps'])/fmean(r['gaps'])for r in v])),2))
