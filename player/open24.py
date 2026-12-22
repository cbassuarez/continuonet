"""A vacant pitch after a real two-key plateau. No future-hand variables.

All event triples are (pitch, relative onset, relative release) in units of
this bass duration. An optional fourth field carries a score label which
is removed before computing a state. The window closes at the next bass.
"""
from dataclasses import dataclass
import math,json
from itertools import combinations, permutations
from pathlib import Path
from functools import lru_cache

# 0,1,2 = absent, initial quarter, remaining part of the bass value.
WHEN=('absent','early','late')
WHO=('lower','upper','other')
INTERVALS=(0,3,4,7,8,9,10,11)
DEPTH=5
@dataclass(frozen=True)
class Frame:
    b:int
    notes:tuple
    keys:tuple
    since:float
    until:float
def frame(b,notes):
    """Find the last convincing grip. Omit fleeting rolls and release tails.
    Timestamps in a completed frame are clipped BEFORE storage or learning."""
    clean=tuple(sorted((int(m),max(-1.,round(float(a),6)),min(1.,round(float(z),6)))
                       for m,a,z,*_ in notes if m>b and a<1 and z>0 and z>a))
    times=sorted({.05,.86,*[x for m,a,z in clean for x in (a,z)if .05<x<.86]})
    groups=[]
    for a,z in zip(times,times[1:]):
        here=tuple(sorted(m for m,x,y in clean if x<=a and z<=y))
        if groups and groups[-1][2]==here:groups[-1]=(groups[-1][0],z,here)
        else:groups.append((a,z,here))
    # Dwell, with a small bias toward what just sounded. Never infer a
    # missing voice from an instant of broken-chord arpeggiation.
    a,z,keys=max(((x,y,g)for x,y,g in groups if g and len(g)==len(set(g)) and y-x>=.16-1e-7),
                 key=lambda t:((t[1]-t[0])*(1+.24*t[1]),len(t[2]),t[1]),default=(0.,0.,()))
    return Frame(int(b),clean,keys,a,z)
def targets(previous,b,pcs=None):
    """Generate all local pitch queries before inspecting the next attack."""
    if len(previous.keys)!=2:return ()
    lo,hi=previous.keys
    if hi-lo>12:return ()
    blocked=set(previous.keys)|{m for m,a,z in previous.notes if z>=.93}
    return tuple(m for m in range(max(int(b)+1,hi-12,lo-5),min(97,lo+13,hi+6))
        if m not in blocked and (m-b)%12 in INTERVALS and (pcs is None or m%12 in pcs))
def arrival(m,notes):
    """A new audible target, its phase, and the strike that established it.
    Passing touches alone are not negatives. Exclude pickups into the bass."""
    ns=sorted((n for n in notes if n[0]==m and n[1]<1 and n[2]>0),key=lambda n:n[1])
    if not ns:return 0,None
    if ns[0][1]<-1.e-6:return -1,None
    first=next((n for n in ns if min(1.,n[2])-max(0.,n[1])>=.12-1e-6),None)
    if first is None or first!=ns[0]:return -1,None
    return (1 if first[1]<.25-1e-6 else 2),first
def voiced(previous,prevnotes,arrived):
    """Score-only ownership. Ambiguous unisons and chords give no label."""
    if not arrived or len(arrived)<4:return -1
    t=.5*(previous.since+previous.until)
    ids=[j for m in previous.keys for v,a,z,j in prevnotes if a<=t<z and v==m]
    if len(ids)!=2 or len(set(ids))!=2 or None in ids or arrived[3] is None:return -1
    return ids.index(arrived[3]) if arrived[3]in ids else 2
def refill(history,m):
    """Last observed richer grip in which a line could have dropped out.
    Link live pitches by minimum movement, counting overlapping keys first.
    Keep the dropped note in its actual octave. This is a predictor only."""
    if not history or len(history[-1].keys)!=2:return ()
    now=history[-1].keys
    for j,h in enumerate(reversed(history[:-1]),1):
        pre=h.keys
        if len(pre)>4 or len(pre)<2:break
        match=min(combinations(pre,2),key=lambda q:(sum(abs(k-v)for k,v in zip(q,now)),
                 -len(set(q)&set(now)),q))
        if max(abs(k-v)for k,v in zip(match,now))>5:break
        if len(pre)>2:
            missing=min(set(pre)-set(match),key=lambda k:(abs(k-m),k))
            return (j,missing,pre.index(missing))
        now=match
    return ()
def links(prev,after):
    """Smallest total motion between the two actual sonorities."""
    count=min(len(prev),len(after))
    return min((tuple(zip(left,right)) for left in combinations(prev,count)
                for right in permutations(after,count)),
               key=lambda pairs:(sum(abs(a-b) for a,b in pairs),-sum(a==b for a,b in pairs),pairs),
               default=())
def label_by_distance(prev,cur,m):
    """Retrospective rival for ownership, with access to the arrival chord."""
    return next((prev.index(a) for a,b in links(prev,cur) if b==m),2)
def onset_group(notes,target):
    """Neighboring stable notes overlapping the attack, with time for a roll."""
    a=target[1];u=min(1.,target[2])
    t=a+min(.105,.49*(u-a))
    keys=tuple(sorted(m for m,x,z,*_ in notes if x<=t<z and min(1.,z)-max(0.,x)>=.09))
    if not 1<=len(keys)<=5 or len(set(keys))!=len(keys) or target[0] not in keys:return ()
    return keys
