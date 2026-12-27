"""A conditional change of activity, with a fixed rank inside the original outcome."""
from pathlib import Path
from functools import lru_cache
import json,math
import numpy as np

@lru_cache(None)
def recent():
    b=json.loads(Path(__file__).with_name('recent71.json').read_bytes())
    return b['scale'],tuple(b['weights'])

def probabilities(x,delta):
    scale,w=recent()
    z=float(scale*sum(a*b for a,b in zip(x[:20],w,strict=True)))
    return tuple(1./(1.+math.exp(-a))for a in (z,z+delta))

def sample(seed,event,was,x,delta):
    p,q=probabilities(x,delta)
    rank=float(np.random.default_rng([seed,event,71037]).random())
    # Partition the reference probability space by the rhythm already played.
    position=p*rank if was else p+(1-p)*rank
    return dict(recent=p,matched=q,rank=rank,position=position,goal=int(position<q))

def pulse(notes,a):
    import meter12
    ns=sorted((t,u)for t,u in notes if a<=t<a+960)
    inside=[t for t,u in ns]
    # If the chord settles early and sounds together, count its entry once.
    leading=[(t,u)for t,u in ns if t<=a+240]
    if (len(leading)>1 and leading[0][0]<a+120 and
            min(u for t,u in leading)>=leading[-1][0]+60):
        inside=inside[:1]+inside[len(leading):]
    pos=meter12.positions(inside,a,960)
    count=sum(j>1 for j in pos)
    return [int(bool(pos)and pos[0]<=1),int(count>0),int(count>1),int(any(t<a<u for t,u in notes))]
