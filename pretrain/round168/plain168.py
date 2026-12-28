"""Keep the third-degree unmarked triad literal in every proposed structural grip.

A fleeting sixth in a division is still a valid ornament. A written sixth,
a diminished triad or an ambiguous leading note has no intervention here.
"""
from contextvars import ContextVar
from functools import wraps
import numpy as np

_literal=ContextVar('literal168',default=False)


def triad(role,b,home,degrees):
    return (role=='_' and (b-home)%12 in (3,4)
            and degrees.get(1)==b%12 and degrees.get(5)==(b+7)%12
            and 3 in degrees and (degrees[3]-b)%12 in (3,4))


def eligible(s,home):
    return triad(s.role,s.b,home,s.degrees)


def legal(s,g):
    return all(m%12 in s.pcs for m in g)


def substituted(p):
    from figures import keyinfo
    home=keyinfo(p['key'])[1]
    # The native join verifies a count of *bass events*, not split slots.
    # A closed statement or absent cut makes the whole proposal audible.
    keep=(p['round024'].get('join29') or {}).get('keep')
    if type(keep) is not int or not 0<keep<len(p['bass']):keep=None
    return any((keep is None or s['event']<keep)
               and triad(s['role'],s['b'],home,s['degrees'])
               and any(m%12 not in s['pcs']for m in s['voicing'])for s in p['structure'])


def rehearse(read):
    @wraps(read)
    def call(*args,**kw):
        first=read(*args,**kw)
        if not substituted(first):return first
        from reader import NoReading
        # Rehearse a complete path on the same seed and incoming hand.
        # No event of the refused proposal has been issued to the player.
        token=_literal.set(True)
        try:
            final=read(*args,**kw)
            if substituted(final):raise ValueError('No compatible triadic grip')
            if final['seed']!=first['seed']:raise ValueError('Changed rehearsal seed')
            return final
        except NoReading:
            raise
        except ValueError as exc:
            raise NoReading('No verified reading',[
                dict(stage='literal168',reason=str(exc),passed=False)]) from exc
        finally:
            _literal.reset(token)
    return call


def active():
    return _literal.get()


def _resample(sl,path,layers,edges,opening,changed,rng):
    """Fit the replacement into its original neighbours when possible.

    A precise local replacement preserves an already sampled gesture elsewhere.
    If the attached resolutions forbid that, widen the same conditional draw
    before ceding the result to the ordinary counterpoint and hand checks.
    """
    from decisions import draw,constraint
    n=len(layers)
    near=set(changed)
    for attempt in range(5):
        if attempt==2:
            near.update(i+j for i in changed for j in (-1,1))
        if attempt>=3:
            near=set(range(n))
        # A perfect fifth is preferable to an omitted fifth when replacing a sixth.
        offers=[]
        for i,vs in enumerate(layers):
            if i not in near:
                offers.append([vs.index(path[i])])
            elif i in changed and attempt in (0,2):
                offers.append([j for j,v in enumerate(vs)if sl[i].degrees[5] in {m%12 for m in v}])
            else:
                offers.append(list(range(len(vs))))
        if not all(offers):continue
        weights=[opening[offers[0]]]
        arcs=[]
        for i,e in enumerate(edges):
            a,b=offers[i],offers[i+1]
            f=e[np.ix_(a,b)]
            if attempt<4 and (i in near or i+1 in near):
                after=sl[i+2]if i+2<n else None
                for j,u in enumerate(a):
                    if not weights[-1][j]:continue
                    for k,v in enumerate(b):
                        cost=constraint(sl[i],sl[i+1],layers[i][u],layers[i+1][v],after)
                        if cost>=35:f[j,k]=0.
            z=weights[-1]@f
            if not z.sum():break
            weights.append(z/z.sum())
            arcs.append(f)
        if len(weights)!=n:continue
        k=draw(weights[-1],rng)
        selected=[layers[-1][offers[-1][k]]]
        for i in reversed(range(n-1)):
            k=draw(weights[i]*arcs[i][:,k],rng)
            selected.append(layers[i][offers[i][k]])
        return selected[::-1]
    raise ValueError('No compatible triadic grip')


def condition(sl,home,path,layers,edges,opening,graph,rng):
    """Keep an already legal draw. Restrict later revoicings to the same triad."""
    masks={}
    changed=set()
    for i,s in enumerate(sl):
        if not eligible(s,home):continue
        keep=[j for j,v in enumerate(layers[i]) if legal(s,v)]
        if not keep:raise ValueError('No compatible grip for '+str(s))
        if len(keep)<len(layers[i]):
            masks[i]=keep
            if not legal(s,path[i]):changed.add(i)
    if masks:
        layers=layers.copy()
        edges=edges.copy()
        for i,keep in masks.items():
            layers[i]=tuple(layers[i][j]for j in keep)
            if i==0:
                opening=opening[keep]
                opening=opening/opening.sum()
            else:edges[i-1]=edges[i-1][:,keep]
            if i<len(edges):edges[i]=edges[i][keep,:]
    if graph is not None:graph.extend((layers,edges,opening))
    if changed:
        return _resample(sl,path,layers,edges,opening,changed,rng)
    return path
