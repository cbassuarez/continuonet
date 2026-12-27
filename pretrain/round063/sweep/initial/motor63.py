"""Elapsed pacing for a continued gesture. The bass supplies a boundary, never a rate."""
from functools import lru_cache
from pathlib import Path
import json,math,numpy as np
from r060.motion60 import motor,noise

SECOND=960_000_000

@lru_cache(1)
def calibration():
    return json.loads(Path(__file__).with_name('pace63.json').read_bytes())

@lru_cache(96)
def knots(seed,start,number,block):
    # Smooth, aperiodic changes of pace in elapsed seconds. Adjacent blocks share
    # a value at the boundary. No alignment to the number or length of bars.
    rng=np.random.default_rng([seed,start,number,block,63117])
    widths=rng.uniform(.215,.585,24)
    x=np.r_[0.,np.cumsum(widths)]
    y=np.clip(rng.normal(size=len(x)),-1.62,1.62)
    return tuple(x),tuple(y)

def drift(seed,start,number,age):
    from bisect import bisect_right
    block=0
    corner=None
    while True:
        t,v=knots(seed,start,number,block)
        if age<t[-1]:break
        corner=v[-1]
        block+=1
        age-=t[-1]
    i=bisect_right(t,age)-1
    f=(age-t[i])/(t[i+1]-t[i])
    y=corner if not i and corner is not None else v[i]
    return y+(v[i+1]-y)*f*f*(3.-2.*f)

def gap(seed,start,mode,j,history,age):
    style=('wave','circle','arc','fan').index(mode)
    block,pos=divmod(j,64)
    m=motor()
    p=calibration()
    center,width=p['centerMs'],p['iqrMs']
    # R060 fitted the log response to recent durations. Retain its intercept,
    # slope, normalization and random stream. The source width here describes
    # successive attacks within a brisk moving span, before the physical limits.
    mu=m['pooledByte'][0]*m['pooledScale']
    intercept,slope=[q*m['paceScale']for q in m['paceByte']]
    recent=[math.log(dt*1000/center)for dt in history[-3:]]
    prediction=intercept-mu+slope*sum(recent)/max(1,len(recent))
    sigma=math.asinh(width/(2*center))/.67449
    curve=drift(seed,start,style,age)
    detail=noise(seed,start,style,block)[pos]
    value=center*math.exp(prediction+sigma*(.78*detail+.50*curve))
    # A returned key can be only two attacks away. Keep the two intervals
    # together long enough even when the pitches have yet to be chosen.
    floor=max(63.5,150.-history[-1]*1000 if history else 0.)
    def smooth(x):return max(0.,x)+3.*math.log1p(math.exp(-abs(x)/3.))
    return (floor+smooth(value-floor)-smooth(value-155.))*.001

def run(p,request,previous,event):
    start,mode=request['event'],request['mode']
    kb=p.kb
    a,b=kb.abs(p.a),kb.abs(p.b)
    t,j,trail,origin=previous['carry59'] if previous else (a,0,[],a)
    if not a<=t<b:return [],None
    final=event+1==start+request['count']
    crossing=request.get('bridge')if event==start else None
    recent=trail.copy()
    # Reserve a complete release ahead of a repeated note. An omitted attack
    # never contributes an interval or consumes a draw from the stream.
    room=round((.094 if final else .076 if crossing=='repeat' else .043)*SECOND)
    times=[]
    while t<=b-room:
        tick=p.a+round((t-a)/kb.mpb)
        times.append(tick)
        heard=kb.abs(tick)
        recent=(recent+[heard])[-4:]
        history=[(y-x)/SECOND for x,y in zip(recent,recent[1:])]
        t+=round(gap(p.env.seed,start,mode,j,history,(heard-origin)/SECOND)*SECOND)
        j+=1
    if not final:
        if t<b:t=b+round(.006*SECOND+.19*(b-t))
        if crossing and times:
            if crossing=='repeat':t=max(t,recent[-1]+round(.157*SECOND))
            t=max(t,b+round((.023 if crossing=='neighbor' else .021)*SECOND))
        t=max(t,b+round(.003*SECOND))
    return times,[t,j,recent,origin]
