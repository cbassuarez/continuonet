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

def reservations(times,partners):
    # Plan the grip and any simultaneous attacks before moving its interior.
    keep=set()
    for t,x in partners:
        j=times.index(t)
        keep.update(range(j-1,j+2))
    return sorted(keep)

def fixed(line,bridge,rng,keep):
    n=len(line)
    tail=max(3,n-6)
    anchors={0,1,2,*keep,*range(tail,n)}
    # A vaulted sweep still has roots in the low part of the chord.
    # Let that key mark its return on wide grips.
    if max(line)-min(line)>=12:
        anchors.update(k for k,m in enumerate(line)if m==min(line))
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
    # Let one more uninterrupted sweep sing. Keep the next return
    # undecided. This is a contour choice, independent of the beat.
    stretches=[]
    start=0
    for end in range(1,len(line)):
        if end+1==len(line)or (line[end]-line[end-1])*(line[end+1]-line[end])<0:
            if end-start>=3 and any(i not in anchors for i in range(start,end+1)):
                stretches.append((start,end))
            start=end
    if stretches:
        start,end=stretches[int(rng.integers(len(stretches)))]
        anchors.update(range(start,end+1))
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
        # Once under way, let a hand complete a sweep through this
        # register. Keep partial returns where the line turns early.
        if k==0 and step<=5:w*=2.65 if x[-1]*x[-2]>0 else 1.95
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

def propose(line,old,seed,event,mode,bridge,keep,attempt,prediction=None,trace=None):
    if mode!='wave' or len(line)<9:return line
    draw=np.random.default_rng([seed,event,64602+attempt])
    anchors=fixed(line,bridge,draw,keep)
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

def voices(notes,keys,start,stop):
    # Identify the parts whose actual contacts give them a moving rhythm
    # to echo. A route through an octave can otherwise turn an extra voice
    # into a melodic answer even with no change of harmony.
    from poly10 import read
    parts=read([(m,a,u)for a,u,m,h,k,req in notes],keys,start,stop)
    return [i for i,part in enumerate(parts)if len({m for m,t,u in part})>1]

def variants(p,i,bass,keys,times,line,base,contacts,previous,outgoing,request,gate,final,articulate,shape,clear):
    import grips04
    from r062 import motion62
    tail=previous['tail64']if previous else []
    event=p.env.sl[i].event
    mode=request['mode']
    reserve=reservations(times,contacts['extra62'])
    path=voices(base,keys,p.a,p.b)
    failures=[]
    def accepted(seq,notes,number):
        data=dict(guide64=line,tail64=(tail+seq)[-17:],route64=number,parts64=path,limits64=failures)
        return seq,notes,data
    if mode!='wave' or len(line)<9:return accepted(line,base,None)
    if event>=request.get('anchor64',event+1):
        failures.append('landing')
        return accepted(line,base,None)
    for k in range(3):
        seq=propose(line,tail,p.env.seed,event,mode,bool(outgoing),reserve,k)
        if seq==line:
            failures.append('guide')
            continue
        notes=articulate(times,p.b,seq,p.kb,gate=gate,final=final)
        if not notes:
            failures.append('key')
            continue
        shape(p,notes,outgoing)
        for t,x in contacts['extra62']:
            notes=motion62.add(p.kb,notes,t,x,seq[times.index(t)])
            if not notes:break
        if not notes:
            failures.append('group')
            continue
        if voices(notes,keys,p.a,p.b)!=path:
            failures.append('voice')
            continue
        if clear(p,i,notes) and grips04.feasible(p,i,bass+notes):
            return accepted(seq,notes,k)
        failures.append('grip')
    return accepted(line,base,None)

def verify(seed,event,part,earlier):
    from r029.join29 import require
    guide=part['guide64']
    seq=part['pitches']
    old=[m for _,m in earlier[-17:]]
    require(len(guide)==len(seq) and part['tail64']==(old+seq)[-17:],'unheard contour history')
    number=part['route64']
    if number is None:
        require(seq==guide,'missing chosen route')
        return
    require(number in range(3)and number==len(part['limits64']),'unknown trial')
    keep=reservations(part['times'],part['extra62'])
    crafted=propose(guide,old,seed,event,part['mode'],bool(part['outgoing']),keep,number)
    require(seq==crafted and set(seq)==set(guide) and all(seq[k]==guide[k]for k in keep) and
        all(0<abs(q-r)<=9 for q,r in zip(seq,seq[1:])),'incorrect moving voice')

def protect(p,flow):
    """After a failed voice check, keep more of the planned grip at the exit."""
    if not flow or flow['mode']!='wave' or p is None:return
    # Anchor the last grip we actually varied. If the destination still
    # needs support, allow no detour from the full guide on the next try.
    active=[s['event'] for s,v in zip(p['structure'],p['voicelines'],strict=True)
            if (part:=v.get('flow54')) and part.get('route64')is not None]
    if not active:return
    first=flow['event']
    limit=max(active) if 'anchor64' not in flow else first
    if limit<flow.get('anchor64',first+flow['count']):
        return dict(flow,anchor64=limit)
