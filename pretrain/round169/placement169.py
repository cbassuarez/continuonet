"""Move only an already playable supporting response, using one earlier bar."""
from functools import lru_cache
import json
from math import exp,log
from pathlib import Path

@lru_cache(maxsize=1)
def coefficients():
    return json.loads(Path(__file__).with_name('bar169.json').read_bytes())

def earlier(p,j,w,n):
    """Read issued contacts at the same phase, grouped from the first key in real time."""
    from r119.dance119 import measure
    from keyaudit import clock
    from keybed import MS
    a=p.a-3*w
    if a<j*w or j+n>3:return
    times=clock(p.tempo15)
    start,stop=times(a),times(a+n*w)
    prior=[(r['onset'],r['off'],r['m'])for r in p.kb.notes
           if r['hand']=='R' and r['onset']<stop and r['off']>start]
    return [measure(prior,times(x),times(x+w)-times(x),60*MS)
            for x in range(a,a+n*w,w)]

def adjustment(j,hist,zs,observed):
    """Normalized difference from R119's existing support. Keep the same playback blend."""
    from r119.dance119 import tables
    tab=tables()['3/4'];model=coefficients()
    shift=0.
    for prev,heard in zip(zs,observed,strict=True):
        for k,(task,weight)in enumerate((('contact',.56),('rhythm',.44))):
            row=tab[task][j][hist[k]+1];total=sum(row)
            old=row[heard[k]]/total
            factor=exp(model[task]['3/4'])
            fresh=old*(factor if prev[k]==heard[k]else 1.)/(1+(factor-1)*row[prev[k]]/total)
            shift+=weight*log((.032+fresh)/(.032+old))
        hist=heard;j+=1
    return shift

def variant(edits):
    start=edits[0][3]
    return tuple((m,a,t-start,u)for m,a,lift,t,u in edits)

def choose(p,i,options,count,hist,j,w,sig,base):
    """Call after R119's first verified choice, before committing it. No fresh draw."""
    import grips04
    net,trial,edits,family,after,gain=base
    if (tuple(sig)!=(3,4)or w!=960 or p.b-p.a!=len(after)*w or
            any(a<p.a for m,a,lift,t,u in edits)or len(after)<2):return base
    prior=earlier(p,j,w,len(after))
    if not prior:return base
    key=variant(edits)
    ref=None;offers=[]
    for score,events,changes,kind,late,heard,delta in options:
        if kind!=family or variant(changes)!=key:continue
        weight=score-log(count[kind,late])
        if events is trial:ref=weight
        offers.append((weight,events,changes,kind,heard,delta))
    if ref is None or len(offers)<2:return base
    old=adjustment(j,hist,prior,after)
    new=[]
    for weight,events,changes,kind,heard,delta in offers:
        if trial is events:continue
        # Do not cross, split or absorb another voice's attack.
        if any(min(x[3],y[3])<=a<=max(x[3],y[3])
               for x,y in zip(edits,changes,strict=True)
               for a,u,m,h,k,must in events if k!='response119'):continue
        value=adjustment(j,hist,prior,heard)
        improved=weight-ref+.83*(value-old)
        if improved>0:new.append((improved,events,changes,heard,delta,value))
    for extra,events,changes,heard,delta,value in sorted(new,key=lambda x:-x[0]):
        if not grips04.feasible(p,i,events):continue
        p.log[-1]['bar169']=dict(previous=prior,original=edits,before=after,
                                shift=round(value-old,6),margin=round(extra,6))
        return net+extra,events,changes,family,heard,delta
    return base
