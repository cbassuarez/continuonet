"""Move among the keys of a planned sweep. Preserve its range and landing."""
from collections import Counter
import math
import numpy as np
from . import law64

def context(played):
    """The longest contiguous run in the domain on which the rule was trained."""
    seq=[]
    for m,n in zip(played[-2::-1],played[:0:-1]):
        x=n-m
        if not 0<abs(x)<=9:break
        seq.append(x)
        if len(seq)==8:break
    return tuple(reversed(seq))

def fixed(line,bridge,rng):
    n=len(line)
    tail=n-(4 if bridge else 3)
    anchors={0,1,2,*range(tail,n)}
    visits=set()
    for i,m in enumerate(line):
        if m not in visits:
            anchors.add(i)
            visits.add(m)
    # Preserve occasional sweeps into the original register. A longer or
    # shorter arc can also turn around a different member of that grip.
    j=2
    while j<tail:
        j+=int(rng.integers(5,10))
        if j<tail:anchors.add(j)
    return anchors

def options(line,anchors,bridge):
    # Calculate the notes that can still reach the promised arrival. The
    # actual grip, travel, overlaps and reset are tested on the whole span.
    palette=sorted(set(line[:-1] if bridge else line))
    future=[()]*len(line)
    for i in reversed(range(len(line))):
        choices=[line[i]] if i in anchors else palette
        if i!=len(line)-1:
            choices=[m for m in choices if any(0<abs(m-n)<=9 for n in future[i+1])]
        if not choices:return None
        future[i]=choices
    return future

def choose(past,possible,aim,chance,prediction,trace):
    # Allocate probability to each available direction once, irrespective of
    # the number of available keys in that direction.
    x=context(past)
    if len(x)<2 or len(possible)<2:
        return min(possible,key=lambda k:abs(k-aim))
    probs=prediction(x)
    kinds=[law64.family(x[-1],m-past[-1])for m in possible]
    counts=Counter(kinds)
    weights=[]
    for m,k in zip(possible,kinds,strict=True):
        step=abs(m-past[-1])
        # Prefer moving to an adjacent chord member and keep a pull toward
        # the wider arc. Allow octave redistribution and an early return.
        w=probs[k]/counts[k]
        w*=math.exp(-.145*max(0,step-4)-.053*abs(m-aim))
        if m==aim:w*=1.55
        if len(past)>3 and abs(past[-3]-m)>12:w*=.28
        if past[-3]==past[-1] and m==past[-2]:w*=.41
        # Intermittent repetition is useful. Ease away from a third exact copy.
        q=past[-16:]+[m]
        if any(q[-d:]==q[-2*d:-d]==q[-3*d:-2*d] for d in range(2,len(q)//3+1)):w*=.27
        weights.append(w)
    z=chance*sum(weights)
    for m,w in zip(possible,weights,strict=True):
        z-=w
        if z<=0:break
    if trace is not None:
        trace.append((x,tuple(possible),aim,chance,tuple(probs),tuple(weights),m))
    return m

def propose(line,old,seed,event,mode,bridge,prediction=None,trace=None):
    if mode!='wave' or len(line)<9:return line
    draw=np.random.default_rng([seed,event,64602])
    anchors=fixed(line,bridge,draw)
    future=options(line,anchors,bridge)
    if future is None:return line
    choices=draw.random(len(line))
    out=[]
    for j,(m,allowed)in enumerate(zip(line,future,strict=True)):
        if j in anchors:out.append(m);continue
        source=(old+out)[-17:]
        possible=[v for v in allowed if 0<abs(v-out[-1])<=9]
        played=choose(source,possible,m,float(choices[j]),prediction or law64.forecast,trace)
        out.append(int(played))
    return out

def variants(p,i,bass,keys,times,line,previous,outgoing,request,gate,final,articulate,shape,clear):
    import grips04
    tail=previous['tail64'] if previous else []
    event=p.env.sl[i].event
    candidate=propose(line,tail,p.env.seed,event,request['mode'],bool(outgoing))
    # A fixed route between the same guide notes is always available to the hand.
    for seq in ([candidate,line] if candidate!=line else [line]):
        notes=articulate(times,p.b,seq,p.kb,gate=gate,final=final)
        if not notes:continue
        shape(p,notes,outgoing)
        if clear(p,i,notes) and grips04.feasible(p,i,bass+notes):
            info=dict(guide64=line,tail64=(tail+seq)[-17:])
            return seq,notes,info
    return None

def verify(seed,event,part,earlier):
    from r029.join29 import require
    guide=part['guide64']
    seq=part['pitches']
    old=[m for _,m in earlier[-17:]]
    require(len(guide)==len(seq) and part['tail64']==(old+seq)[-17:],'unheard contour history')
    if seq==guide:return
    crafted=propose(guide,old,seed,event,part['mode'],bool(part['outgoing']))
    require(seq==crafted and set(seq)==set(guide) and
        all(0<abs(q-r)<=9 for q,r in zip(seq,seq[1:])),'incorrect moving voice')
