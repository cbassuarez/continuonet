"""Keep the score plan's already promised arrivals after a continuous roll."""
from contextvars import ContextVar
from contextlib import contextmanager
import numpy as np

_active=ContextVar('planned_landing63',default=None)

@contextmanager
def plan(base,flow,request):
    # Guard55 checks the whole set at verification. Only the destination is
    # needed here. A retained seventh has its own voice-leading solver, which
    # also has to preserve register and the following cadential motion.
    wanted={}
    if flow and flow['mode']!='elide':
        stop=flow['event']+flow['count']
        keep=(request or {}).get('keep')
        from r029 import join29
        held={j for k in join29.sevenths(base,keep)for j in (k,k+1)}
        for i,(s,v) in enumerate(zip(base['structure'],base['voicelines'],strict=True)):
            if keep is not None and s['event']>=keep:break
            if i not in held and s['event']>stop and v.get('prior'):
                wanted[i]=(round(s['t']*960),v['prior'][-1])
    token=_active.set(wanted or None)
    try:yield
    finally:_active.reset(token)

def constrain(i,mass,choices,old,right):
    """Mask only voicings that would erase the promised destination."""
    targets=_active.get()
    if not targets or not (i in targets or i+1 in targets):return True
    keep=True
    for slot,grip in ((i,old),(i+1,right)):
        if slot not in targets:continue
        m=targets[slot][1]
        keep=keep and m in grip
        excluded=np.array([m not in chord for chord in choices[slot]])
        if slot==i:mass[excluded,:]=0.
        else:mass[:,excluded]=0.
    return keep

def place(p,i,notes):
    """A placed note may share a downstroke with an already fixed voice."""
    targets=_active.get()
    if not targets or i not in targets:return notes
    t,m=targets[i]
    if t!=p.a or m not in p.env.path[i]:return notes
    group=[(a,j) for j,(a,u,x,h,k,req)in enumerate(notes)if x==m and h=='R']
    if not group:return notes
    a,j=min(group)
    if not t<a<=t+p.kb.ticks(.105):return notes
    _,u,x,h,k,req=notes[j]
    # Moving a spread into a block would reverse a deliberate musical choice.
    if k!='place':return notes
    proposal=notes.copy()
    proposal[j]=(t,u,x,h,k,req)
    import grips04
    if not grips04.feasible(p,i,proposal):return notes
    p.log[-1]['landing63']=dict(tick=t,pitch=m,earlierTicks=a-t,kind=k)
    return proposal
