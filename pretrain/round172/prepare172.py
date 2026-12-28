"""Rehear a failed preparation before accepting a reading.

The search follows the existing pitch distribution, with a first pass that
minimizes displacement of surrounding grips. Two coordinates of a guide can
represent one held fourth. The keyboard must also carry the physical fifth.
"""
from contextvars import ContextVar
from functools import wraps
from types import SimpleNamespace
import numpy as np

_seen=ContextVar('missed_preparation172',default=None)
_mode=ContextVar('preparing172',default=None)

class Disconnected(ValueError):
    pass

def notice(log,piece):
    # Remember only the exact rejected schedule, never parse an exception's text.
    failed=_seen.get()
    if failed is not None and log.get('sha256')and not active():
        if obligations([SimpleNamespace(**s)for s in piece['structure']]):failed.add(log['sha256'])

def active():
    return _mode.get()is not None

def obligations(sl):
    import sonority9
    found={}
    for i in range(1,len(sl)-1):
        a,b,c=sl[i-1:i+2]
        pc=b.degrees.get(4)
        if pc is None or a.t+a.d<b.t-1.e-6 or b.t+b.d<c.t-1.e-6:continue
        dest=c.degrees.get(3)
        if (pc,dest,True)in sonority9._resolutions(b,c)and pc in sonority9._allowed(a):
            found[i]=pc,dest
    return found

def add_pair(vs,s,i,targets,octaves,excluded):
    if i not in targets or s.role!='4' or 5 not in s.degrees:return vs
    fourth=targets[i][0];fifth=s.degrees[5]
    if not set(s.must)<={fourth,fifth}or getattr(s,'open_fifth',False):return vs
    low=max(49,s.b+1+12*int(s.event in octaves))
    skip=set((excluded or {}).get(i,()))|set(vs)
    added=set()
    for x in range(low,85):
        if x%12!=fourth:continue
        for y in range(max(low,x-9),min(85,x+10)):
            if y%12==fifth:added.add(tuple(sorted((x,x,y))))
    return vs+tuple(sorted(added-skip))

def allowed(sl,i,u,v,obligations):
    import voices,support23
    a,b=sl[i:i+2]
    if voices.parallel(a,b,u,v):return False
    for pc,dest in voices.targets(a,b):
        if not any(m%12==pc and n%12==dest and m-n in (1,2)for m,n in zip(u,v)):return False
    if i+1 in obligations:
        pc,_=obligations[i+1]
        pos=next((j for j,x in enumerate(v)if x%12==pc),None)
        if pos is None or u[pos]!=v[pos]:return False
    if i in obligations:
        pc,dest=obligations[i]
        j=next((j for j,x in enumerate(u)if x%12==pc),None)
        if j is None or v[j]%12!=dest or u[j]-v[j]not in (1,2):return False
        if len(set(u))<3 and not support23.release(a,b,u,v):return False
    return True

def route(sl,targets,g,sampled,seed,local):
    """Forward filtering and backward draw. Keep exact constraints for later voicings too."""
    from decisions import draw
    vs,edges,opening=g
    cost=lambda i:np.array([int(v!=sampled[i])for v in vs[i]],dtype=int)
    big=len(vs)+1
    score=np.where(opening>0,cost(0),big)
    alpha=[opening]
    arcs=[]
    for i,matrix in enumerate(edges):
        for j,u in enumerate(vs[i]):
            for k,v in enumerate(vs[i+1]):
                if not allowed(sl,i,u,v,targets):matrix[j,k]=0
        step=matrix
        if local:
            arrival=np.where((matrix>0)&(alpha[-1]>0)[:,None],score[:,None],big)
            best=arrival.min(axis=0)
            step=np.where(arrival==best,matrix,0.)
            score=best+cost(i+1)
        z=alpha[-1]@step
        total=z.sum()
        if not np.isfinite(total)or total<=0:raise Disconnected('No prepared entrance')
        alpha.append(z/total)
        arcs.append(step)
    last=alpha[-1]
    if local:last=np.where(score==score[last>0].min(),last,0.)
    rng=np.random.default_rng(seed+9089)
    k=draw(last,rng)
    path=[vs[-1][k]]
    for i in reversed(range(len(edges))):
        k=draw(alpha[i]*arcs[i][:,k],rng)
        path.append(vs[i][k])
    return path[::-1]

def path(ordinary,sl,home,seed,octaves,graph,excluded):
    targets=obligations(sl)
    if not targets:return ordinary(sl,home,seed,octaves,graph,excluded)
    g=[]
    sampled=ordinary(sl,home,seed,octaves,g,excluded)
    local=_mode.get()=='local'
    try:
        candidate=route(sl,targets,g,sampled,seed,local)
    except Disconnected:
        g=[]
        ordinary(sl,home,seed,octaves,g,excluded,additional=targets)
        candidate=route(sl,targets,g,sampled,seed,local)
    if graph is not None:graph.extend(g)
    return candidate

def carry(sl,path,leave,held):
    import support23
    for i in obligations(sl):
        if i+1>=len(path):continue
        pair=support23.dyad(path[i],sl[i])
        if pair:
            _,fifth=pair
            if fifth not in path[i+1]:raise Disconnected('Lost the fifth')
            leave[i].add(fifth)
            held[i+1].add(fifth)

def prove(p):
    """Check actual issued right-hand keys as well as the guide."""
    import support23,reader,keyaudit
    slots=[SimpleNamespace(**s)for s in p['structure']]
    path=[s.voicing for s in slots]
    notes,_,ppq=keyaudit.decode(reader.verified24(p))
    found=0
    for i,(pc,dest)in obligations(slots).items():
        u,v,w=path[i-1:i+2]
        j=next((j for j,x in enumerate(v)if x%12==pc),None)
        if j is None or u[j]!=v[j]or w[j]%12!=dest or v[j]-w[j]not in (1,2):
            raise Disconnected('Unprepared fourth in the guide')
        x,y=v[j],w[j]
        t=round(slots[i].t*ppq)
        end=round(slots[i+1].t*ppq)
        if (sum(h==2 and m==x and a<t and b==end for a,b,m,h in notes)!=1
            or any(h==2 and m==x and t<=a<end for a,b,m,h in notes)
            or sum(h==2 and m==y and a==end for a,b,m,h in notes)!=1):
            raise Disconnected('The fourth did not hold and resolve')
        pair=support23.dyad(v,slots[i])
        if pair and sum(h==2 and m==pair[1] and a<end<b for a,b,m,h in notes)!=1:
            raise Disconnected('The supporting fifth lifted at the resolution')
        found+=1
    if not found:raise Disconnected('No written fourth to recover')
    return found

def revisit(decline):
    def decorate(read):
        @wraps(read)
        def call(*args,**kw):
            if active():return read(*args,**kw)
            failed=set()
            token=_seen.set(failed)
            try:
                try:return read(*args,**kw)
                except decline as err:
                    records=err.args[1]if len(err.args)>1 else None
                    if (not failed or not isinstance(records,(list,tuple))
                        or not any(isinstance(r,dict)and r.get('stage')=='harmony, preparation and cadence'
                                   and r.get('sha256')in failed for r in records)):raise
                    for approach in ('local','weighted'):
                        mode=_mode.set(approach)
                        try:
                            trial=read(*args,**kw)
                            prove(trial)
                            return trial
                        except (ValueError,AssertionError):pass
                        finally:_mode.reset(mode)
                    # The original refusal is more useful than a failed speculative path.
                    raise
            finally:_seen.reset(token)
        return call
    return decorate
