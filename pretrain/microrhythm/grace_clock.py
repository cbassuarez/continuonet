"""Relative seconds for MR04. Callers own pitch, harmony, fingering and inter-cell checks."""
import json
from pathlib import Path
import numpy as np
import micro


def read(path=None):
    model=json.loads(Path(path or Path(__file__).with_name('gestures.json')).read_text())
    if model.get('version')!='MR04':
        raise ValueError('expected MR04')
    return model


def draw(model,kind,rng):
    pool=model[kind]
    player=pool[int(rng.integers(len(pool)))]
    return player[int(rng.integers(len(player)))]


def crushed(extra,span,rng,model,exact=False):
    # Use all three fields from the same MIDI observation. A close stagger
    # and an exact chord are separate editorial options. Keep the root fixed.
    duration,offset,_=draw(model,'crush',rng)
    t=0 if exact else min(.028,max(0.,offset))
    return extra,t,min(span,t+max(.038,min(.122,duration)))


def contacts(row,keys,span,rng,model,clock):
    """Pitch/on/off, in seconds from zero. Optional held fingers are indexed from zero.

    A fast return can have an interval under 84 ms between *different*
    pitches. A repeated key must still reset. Return None for a poor fit.
    """
    n=len(keys)
    if n<1 or span<.09:
        return None
    if n==1:
        return [(keys[0],0.,span)]
    w=row.get('weights') or [1]*n
    if len(w)!=n or min(w)<=0:
        raise ValueError('invalid durations')
    tail=.075
    if row.get('quick') and n==2:
        dt,_,dur=draw(model,'single',rng)
        gap=max(.044,min(.157,dt))
        if gap+tail>span:
            return None
        release=max(.037,min(span-.039,gap+.048,gap+dur-dt))
        return [(keys[0],0.,release),(keys[1],gap,span)]
    if row.get('measured') or n==2:
        gaps=[span*v/sum(w) for v in w[:-1]]
    elif n in (3,5) and micro.pivot(keys) is None and max(w[:-1])==min(w[:-1]):
        # Empirical shape, with an editorial tempo. Chain two complete
        # excursions using one tempo without copying the first pair twice.
        speed=row.get('speed',float(rng.uniform(.54,.94)))
        gaps=[]
        for i in range(n//2):
            gaps.extend(max(.053,min(.166,v*speed)) for v in draw(model,'return',rng))
    else:
        unit=row.get('unit',float(rng.uniform(.087,.121)))
        gaps=[unit*v for v in w[:-1]]
        if n>=6 and micro.pivot(keys)!=-1 and len(set(w[:-1]))==1:
            gaps=micro.redistribute(clock,keys,gaps,rng,high=.210)
    # Nothing is allowed to steal time from the next bass event.
    ts=[0.]
    last={keys[0]:0.}
    for m,d in zip(keys[1:],gaps):
        t=max(ts[-1]+max(.052,d),last.get(m,-1.)+.150)
        ts.append(t)
        last[m]=t
    if span-ts[-1]<(.049 if row.get('measured') else tail):
        return None
    out=[]
    for j,(m,t) in enumerate(zip(keys,ts)):
        end=span if j==n-1 or j in row.get('hold',()) else ts[j+1]-.013
        if m in keys[j+1:]:
            end=min(end,ts[keys.index(m,j+1)]-.052)
        if end-t<.036:
            return None
        out.append((m,t,end))
    return out
