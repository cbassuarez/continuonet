"""Condition a wide sampled grip on the nearest playable bass octave.

Try to keep neighbouring voicings first. Carry through genuine left-hand
octaves. Keep existing spacing when the vocabulary has no closer option.
"""
from contextvars import ContextVar
from functools import wraps
import numpy as np

_enabled=ContextVar('close_inner_voice',default=False)


def condition(sl,path,layers,edges,opening,graph,rng,octaves):
    masks={}
    changed=set()
    for i,(s,g) in enumerate(zip(sl,path)):
        if s.event in octaves:
            continue
        keep=[k for k,v in enumerate(layers[i]) if min(v)<=s.b+12]
        if keep and min(g)>s.b+12:
            masks[i]=keep
            changed.add(i)
    if not changed:
        if graph is not None:graph.extend((layers,edges,opening))
        return path
    layers=layers.copy()
    edges=edges.copy()
    for i,keep in masks.items():
        layers[i]=tuple(layers[i][k] for k in keep)
        if i==0:
            opening=opening[keep]
            opening=opening/opening.sum()
        else:
            edges[i-1]=edges[i-1][:,keep]
        if i<len(edges):edges[i]=edges[i][keep,:]
    from decisions import draw
    for radius in (0,1,len(sl)):
        offers=[]
        for i,vs in enumerate(layers):
            if i in changed:
                group=list(range(len(vs)))
            elif radius and any(abs(i-j)<=radius for j in changed):
                group=[k for k,v in enumerate(vs) if min(v)<=max(sl[i].b+12,min(path[i]))]
            else:
                group=[vs.index(path[i])]
            offers.append(group)
        weights=[opening[offers[0]]]
        arcs=[]
        for i,edge in enumerate(edges):
            f=edge[np.ix_(offers[i],offers[i+1])]
            z=weights[-1]@f
            if not z.sum():break
            weights.append(z/z.sum())
            arcs.append(f)
        if len(weights)!=len(sl):continue
        k=draw(weights[-1],rng)
        chosen=[layers[-1][offers[-1][k]]]
        for i in reversed(range(len(arcs))):
            k=draw(weights[i]*arcs[i][:,k],rng)
            chosen.append(layers[i][offers[i][k]])
        if graph is not None:graph.extend((layers,edges,opening))
        return chosen[::-1]
    raise ValueError('No reachable close tenor')


def place(read):
    @wraps(read)
    def call(*args,**kw):
        from reader import NoReading
        import voice15
        if kw.get('pickup_protected') or kw.get('projection') or kw.get('study'):
            return read(*args,**kw)
        token=_enabled.set(True)
        try:
            return read(*args,**kw)
        except (NoReading,voice15.Blocked,ValueError):
            pass
        finally:
            _enabled.reset(token)
        return read(*args,**kw)
    return call
