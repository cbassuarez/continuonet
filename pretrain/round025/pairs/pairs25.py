"""Observe two new upper contacts. Predict before the attacks from planned keys and past grips."""
from functools import lru_cache
from math import exp, isfinite, log2
from pathlib import Path
import json

KINDS=('compact','up','down')
THREE=KINDS+('irregular',)
MODES=('fixed','clock','notes','last','recent','long','three','combined_recent','combined')


def observe(bass,seconds,contacts):
    """Contacts are non-bass (pitch, onset, release), seconds relative to the bass.

    Include keys already down. Call only after the opening has finished.
    A release before 32 ms of common sound is never counted as an inner hold.
    """
    if not isfinite(seconds) or seconds<=0:
        raise ValueError('Bad window')
    hits=[]
    held=[]
    for key,t,u in contacts:
        if not 0<=key<=127 or not isfinite(t) or not isfinite(u) or u<=t:
            raise ValueError('Invalid contact')
        if key<max(48,bass+3):
            continue
        if -.060<=t<=min(.240,seconds-.061):
            hits.append((t,key,u))
        elif t<-.060 and u>0:
            held.append((key,u))
    if len(hits)!=2:
        return None
    (x,p,off),(y,q,end)=sorted(hits)
    if not 0<abs(q-p)<=12 or min(off,end)<y+.032:
        return None
    if any(m==k and t<u for m,u in held for t,k,_ in hits):
        return None
    width=y-x
    kind='compact' if width<.048 else 'up' if p<q else 'down'
    low,high=sorted((p,q))
    incoming=tuple(sorted(m for m,u in held))
    inner=len(incoming)==1 and low<incoming[0]<high
    status=('free' if not incoming else 'other' if not inner else
            'inner' if held[0][1]>=y+.032 else 'released')
    return dict(keys=(low,high),kind=kind,width=width,incoming=incoming,status=status,early=x<0)


def context(bass,keys,incoming,quarters,pulse,strong):
    """All non-clock inputs are unordered pitch sets known before the new attacks."""
    if len(keys)!=2 or not all(isfinite(t) and t>0 for t in (quarters,pulse)):
        raise ValueError('Expected two keys and a positive clock')
    lo,hi=sorted(keys)
    if (not 0<=bass<=127 or any(not max(48,bass+3)<=m<=127 for m in (*keys,*incoming))
        or not 0<hi-lo<=12):
        raise ValueError('Invalid upper grip')
    inside=len(incoming)==1 and lo<incoming[0]<hi
    return [1.,log2(max(.125,quarters)),log2(max(.16,pulse)),float(bool(strong)),
        (lo-60)/12.,(lo-bass-15)/12.,(hi-lo-6)/6.,float(bool(incoming)),
        float(inside),float(len(incoming)>1)]


def summary(past):
    scale=1./(3+len(past))
    return [x*scale for x in (len(past),sum(k=='up' for i,n,k,w in past),
        sum(k=='down' for i,n,k,w in past),sum(k=='irregular' for i,n,k,w in past),
        sum(min(w/.1,2.5) for i,n,k,w in past))]


def history(event,past):
    """Each row is a completed (event index, fresh count, class, width in seconds)."""
    if type(event)!=int or event<0:
        raise ValueError('Invalid event index')
    last=-1
    pairs=[]
    triples=[]
    for i,n,k,w in past:
        if (type(i)!=int or not last<i<event or n not in (2,3) or
            k not in (KINDS if n==2 else THREE) or not isfinite(w) or w<0
            or (w<.048)!=(k=='compact')):
            raise ValueError('Invalid or non-causal history')
        (pairs if n==2 else triples).append((i,n,k,w))
        last=i
    recent=[a for a in pairs if a[0]>=event-4]
    row=recent[-1] if recent else None
    prev=[float(bool(row) and row[2]==k) for k in KINDS]+[min(row[3]/.1,2.5) if row else 0.]
    short=prev+summary(recent)
    tri_recent=summary([a for a in triples if a[0]>=event-4])
    dyad=short+summary(pairs)
    triple=tri_recent+summary(triples)
    return dict(last=prev,recent=short,long=dyad,three=triple,
                combined_recent=short+tri_recent,combined=dyad+triple)


def features(x,event,past):
    h=history(event,past)
    return dict(fixed=x[:1],clock=x[:4],notes=x,**{k:x+v for k,v in h.items()})


def distribution(x,coef):
    scores=[sum(a*b for a,b in zip(x,r,strict=True)) for r in coef]
    values=[exp(v-max(scores)) for v in scores]
    z=sum(values)
    return [v/z for v in values]


@lru_cache(1)
def fitted():
    data=json.loads(Path(__file__).with_name('pairs25.json').read_text())
    if data['version']!=1 or data['kinds']!=list(KINDS):
        raise ValueError('Unexpected pair model')
    return data


def predict(bass,keys,incoming,quarters,pulse,strong,event,past,*,mode='combined',model=None):
    """Diagnostic only. The history contains at most one accepted grip per earlier bass."""
    if mode not in MODES:
        raise ValueError('Unknown pair mode')
    x=context(bass,keys,incoming,quarters,pulse,strong)
    x=features(x,event,past)[mode]
    params=fitted() if model is None else model
    probabilities=distribution(x,params['weights'][mode])
    return dict(probabilities=dict(zip(KINDS,probabilities,strict=True)),automatic=False)
