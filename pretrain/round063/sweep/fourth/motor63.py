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

def freedom(plan):
    # The connected and close grips in the hand solver need more even
    # releases. Keep the same draws and phrasing when testing either.
    return .25 if plan.get('compact') else .55 if plan.get('connected') else 1.

def shape(seed,start,mode,onsets,unit,first,j,trail,origin,amount):
    """Place the hand inside its planned span. Return tick positions in this cell."""
    if len(onsets)<6:return onsets
    # Compute in physical time. A little room on either side of a scheduled
    # stroke allows a local acceleration without racing the next grip.
    rel=[(t-onsets[0])*unit for t in onsets]
    anchor=first+rel[0]
    played=[0]
    recent=trail[-3:]+[anchor]
    lower=round(.063*SECOND)
    pair=round(.150*SECOND)
    for i,aim in enumerate(rel[1:-1],1):
        history=[(y-x)/SECOND for x,y in zip(recent,recent[1:])]
        dt=gap(seed,start,mode,j+i-1,history,(recent[-1]-origin)/SECOND)
        shifted=played[-1]-rel[i-1]
        proposal=played[-1]+round(dt*SECOND-.16*shifted)
        after=len(rel)-1-i
        # Reserve the last stretch by pairs. A short gap is fine between
        # different keys. The same key may be back after just two intervals.
        lo=max(played[-1]+lower,aim-round(.058*SECOND))
        # The next interval can begin on a different key at the next bass.
        # Protect both sides of that landing before walking into a new grip.
        hi=min(aim+round(.058*SECOND),rel[-1]-pair*(after//2)-round(.073*SECOND)*(after%2))
        if len(played)>1:lo=max(lo,played[-2]+pair)
        if i==1 and trail:lo=max(lo,pair+trail[-1]-anchor)
        if lo>hi+unit:raise ValueError('no release before return')
        chosen=min(hi,max(lo,aim+round(amount*(proposal-aim))))
        actual=round(chosen/unit)*unit
        played.append(actual)
        recent=(recent+[anchor+actual])[-4:]
    times=[onsets[0]+round(x/unit) for x in played]+[onsets[-1]]
    return times

def run(p,request,previous,event):
    from r060.motion60 import gap as spacing
    start,mode=request['event'],request['mode']
    kb=p.kb
    a,b=kb.abs(p.a),kb.abs(p.b)
    t,j,trail,origin=previous['carry59'] if previous else (a,0,[],a)
    if not a<=t<b:return [],None
    first_index=j
    final=event+1==start+request['count']
    crossing=request.get('bridge')if event==start else None
    room=round((.094 if final else .076 if crossing=='repeat' else .043)*SECOND)
    # R060 plans the density over the available seconds. A new harmony
    # starts with the ACTUAL previous groups. This calculation chooses the
    # attack count, the two edges and a proposed first attack in the next one.
    estimates=trail.copy()
    if event==start+1 and request.get('bridge')=='repeat':estimates=[]
    onsets=[]
    while t<=b-room:
        tick=p.a+round((t-a)/kb.mpb)
        onsets.append(tick)
        estimates=(estimates+[kb.abs(tick)])[-4:]
        history=[(y-x)/SECOND for x,y in zip(estimates,estimates[1:])]
        t+=round(spacing(p.env.seed,start,mode,j,history)*SECOND)
        j+=1
    if not onsets:return [],None
    if not final:
        if t<b:t=b+round(.006*SECOND+.19*(b-t))
        if crossing:
            if crossing=='repeat':t=max(t,estimates[-1]+round(.157*SECOND))
            t=max(t,b+round((.023 if crossing=='neighbor' else .021)*SECOND))
        t=max(t,b+round(.003*SECOND))
    times=shape(p.env.seed,start,mode,onsets,kb.mpb,kb.abs(onsets[0]),first_index,trail,origin,freedom(request))
    actual=(trail+[kb.abs(x) for x in times])[-4:]
    return times,[t,j,actual,origin]

def clear_bass(p,i,part):
    """Reserve the actual next written bass key, including the reset after key-up."""
    if i+1>=len(p.env.sl):return True
    key=p.env.sl[i+1].b
    for a,u,m,*_ in part:
        if m==key and (p.kb.sec(p.b-a)<.148 or p.kb.sec(p.b-u)<.051):return False
    return True
