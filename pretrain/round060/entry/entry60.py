"""Forecast only at eligible, as-yet unplayed grips. Inputs in seconds and MIDI numbers."""
from functools import lru_cache
from pathlib import Path
from math import log2,exp,isfinite,fsum
import json

def observe(bass,duration,contacts):
    """One finished interval. Prior upper contacts are pitch, onset, release relative to bass.
    Exclude official bass notes. Include any earlier note still held into this event.
    Return one observation even on a rest in the upper part.
    """
    if duration<=0 or not isfinite(duration):raise ValueError('Expected a positive span')
    high=max(48,bass+3)
    kept=[(t,k,min(u,duration))for k,t,u in contacts if k>=high and t<duration and u>0]
    hold=int(any(t<0 for t,k,u in kept))
    hits=sorted(n for n in kept if 0<=n[0]<=min(.24,duration-.061))
    if len(hits) not in (2,3):return (0,0,0,0.,hold)
    times,keys,ends=zip(*hits)
    n=len(keys)
    if len(set(keys))!=n or max(keys)-min(keys)>12 or min(ends)<times[-1]+.032:
        return (0,0,0,0.,hold)
    width=times[-1]-times[0]
    broad=width>=.024*(n-1)
    rising=broad and all(a<b for a,b in zip(keys,keys[1:])) and all(y-x>=.008 for x,y in zip(times,times[1:]))
    return (n,int(broad),int(rising),width/(.05*(n-1)),hold)

def signature(history,n):
    same=[v for v in history if v[0]==n]
    z=len(same)+3
    return [len(same)/z,sum(v[1]for v in same)/z,sum(v[2]for v in same)/z,
            fsum(v[3] for v in same)/z]

def features(keys,bass,quarters,period,strong,pulse,marked,tonic,previous,history,arm='both'):
    """keys is an unordered intended grip. history contains only closed prior intervals."""
    keys=sorted(keys)
    if len(set(keys))!=3 or len(keys)!=3 or keys[-1]-keys[0]>12 or keys[0]<max(48,bass+3):
        raise ValueError('Expected a three-key upper grip')
    if not all(isfinite(v) and v>0 for v in (period,quarters)):raise ValueError('Clock unavailable')
    x=[log2(max(.125,quarters)),log2(max(.16,period)),float(strong)]
    if arm=='clock':return x
    a,b,c=keys
    degree=(bass-tonic)%12
    motion=bass-previous if previous is not None else 0
    x.extend([int(pulse),int(marked),int(degree==0),int(degree==7),int(motion in (5,-7)),
              min(1,abs(motion)/7),(a-60)/12,(a-bass-15)/12,(b-a-4)/4,(c-b-4)/4])
    if arm=='score':return x
    if arm=='dyad':return x+signature(history,2)
    if arm=='triple':return x+signature(history,3)
    if arm not in ('both','recent','no_carry'):raise ValueError('Unrecognized forecast')
    for h in ([history,history[-4:]] if arm=='recent' else [history]):
        x+=signature(h,2)+signature(h,3)
        if arm!='no_carry':x.append(sum(v[4] for v in h)/(len(h)+3))
    return x

def probability(weights,x):
    v=weights['bias']+fsum(c*f for c,f in zip(weights['coef'],x,strict=True))
    return 1/(1+exp(-v)) if v>=0 else exp(v)/(1+exp(v))

@lru_cache(1)
def fitted():
    p=Path(__file__).with_name('entry60.json')
    if not p.is_file():raise ValueError('No supported entry model')
    m=json.loads(p.read_text())
    if m['arm']!='both' or m['version']!=60:raise ValueError('Wrong entry model')
    return m

def predict(keys,bass,quarters,period,strong,pulse,marked,tonic,previous,history):
    return probability(fitted(),features(keys,bass,quarters,period,strong,pulse,marked,tonic,previous,history))
