"""Refusal-only experiment. Search stock grips before adding a physical 4+5 dyad.
All validators and the renderer remain active. Use only in a standalone process.
"""
import numpy as np
import decisions, voices, sonority9
import support23,play
from contextlib import contextmanager
from unittest.mock import patch

def mark(sl):
    # Pitch classes at fourths that require a held key under the MIDI audit.
    out={}
    for j in range(1,len(sl)-1):
        a,b,c=sl[j-1:j+2]
        pc=b.degrees.get(4)
        dest=c.degrees.get(3)
        if (pc,dest,True) in sonority9._resolutions(b,c) and pc in sonority9._allowed(a):
            out[j]=pc,dest
    return out

def mask(sl,layers,edges,init,seed):
    # Bind a single physical fourth. If two guide coordinates represent it,
    # use only grips whose first such coordinate prepares and resolves it.
    # Force its entry by an identical key, its exit by a step in that rank.
    obligations=mark(sl)
    alpha=[init]
    for i,matrix in enumerate(edges):
        a,b=sl[i:i+2]
        for r,u in enumerate(layers[i]):
            for k,v in enumerate(layers[i+1]):
                if voices.parallel(a,b,u,v) or any(
                   not any(x%12==pc and y%12==dest and x-y in (1,2) for x,y in zip(u,v))
                   for pc,dest in voices.targets(a,b)):
                    matrix[r,k]=0
                if i+1 in obligations:
                    pc,_=obligations[i+1]
                    ranks=[j for j,x in enumerate(v) if x%12==pc]
                    if not ranks or u[ranks[0]]!=v[ranks[0]]:
                        matrix[r,k]=0
                if i in obligations and len(set(u))<3:
                    if not support23.release(a,b,u,v):matrix[r,k]=0
                    else:
                        x,y=support23.dyad(u,a)
                        if u.index(x)!=next(j for j,(m,n) in enumerate(zip(u,v)) if m==x and m-n in (1,2) and n%12==b.degrees[3]):
                            matrix[r,k]=0
        z=alpha[-1]@matrix
        if not np.isfinite(z.sum()) or z.sum()<=0:
            raise ValueError('No path respecting preparations, incoming slot '+str(i+1))
        alpha.append(z/z.sum())
    rng=np.random.default_rng(seed+9089)
    k=decisions.draw(alpha[-1],rng)
    answer=[layers[-1][k]]
    for i in reversed(range(len(edges))):
        k=decisions.draw(alpha[i]*edges[i][:,k],rng)
        answer.append(layers[i][k])
    return answer[::-1]
@contextmanager
def shadow(log):
    grip=decisions.grip_path
    def complete(sl,home,seed,octaves=(),graph=None,excluded=None):
        g=[]
        sampled=grip(sl,home,seed,octaves,g,excluded)
        original=sampled
        obligations=mark(sl)
        if not obligations:
            path=sampled
        else:
            try:
                path=mask(sl,*g,seed)
            except ValueError as err:
                if not str(err).startswith("No path"):raise
                # Rank-preserving upper keys need more support than the stock
                # three distinct keys can sometimes give. Follow support23:
                # two coordinates for one held key, plus a real fifth.
                base=decisions.vocabulary
                def expand(s,home,octaves,i,excluded=None):
                    vs=base(s,home,octaves,i,excluded)
                    if i not in obligations or s.role!="4" or 5 not in s.degrees:return vs
                    pc,dest=obligations[i]
                    fifth=s.degrees[5]
                    if not set(s.must)<={pc,fifth}:return vs
                    low=max(49,s.b+1+12*int(s.event in octaves))
                    skip=(excluded or {}).get(i,())
                    new=set()
                    for x in range(low,85):
                        if x%12!=pc:continue
                        for y in range(max(low,x-9),min(x+10,85)):
                            if y%12==fifth:new.add(tuple(sorted((x,x,y))))
                    return vs+tuple(sorted(new-set(skip)))
                g=[]
                with patch.object(decisions,'vocabulary',expand):
                    grip(sl,home,seed,octaves,g,excluded)
                path=mask(sl,*g,seed)
            log.append(dict(seed=seed,slots=list(obligations),changes=sum(x!=y for x,y in zip(path,original))))
        if graph is not None:graph.extend(g)
        return path
    protect=play.protect
    def carry_support(sl,path):
        enter,leave,carry,cp=protect(sl,path)
        for j,(pc,dest) in mark(sl).items():
            if j+1>=len(path):continue
            pair=support23.dyad(path[j],sl[j])
            if pair:
                x,y=pair
                if y not in path[j+1]:raise ValueError('Lost dyad support')
                leave[j].add(y)
                carry[j+1].add(y)
        return enter,leave,carry,cp
    with patch.object(decisions,'grip_path',complete),patch.object(play,'protect',carry_support):
        yield
