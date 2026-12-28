from contextlib import contextmanager, nullcontext
from functools import wraps
from collections import Counter
from . import policy

from . import landing as land

def shape(env,seed):
    return (seed,env.organ,tuple((q['b'],q['on'],q['d'])for q in env.score),
            tuple((s.event,s.part,s.role) for s in env.sl))


@contextmanager
def drafts(slots,record):
    """Each native draft retains its own gestures and tempo, in original order."""
    import play
    raw=play._run.current()
    cursor=0
    @wraps(raw)
    def remember(env,seed,*a,**kw):
        nonlocal cursor
        if record:
            key=shape(env,seed)
            index=len(slots)
            slots.append(None)
            data=raw(env,seed,*a,**kw)
            kb=data[0]
            if getattr(kb,'right',None) and hasattr(kb.right,'tempo15'):
                times=[int(t) for _,t in kb.right.tempo15]
                if len(env.score)==len(times)==len(kb.events128):
                    slots[index]=(key,times,list(kb.events128))
            return data
        cursor+=1
        prev=slots[cursor-1] if cursor<=len(slots) else None
        if not prev or prev[0]!=shape(env,seed):return raw(env,seed,*a,**kw)
        initial=getattr(env,'clock33',None)
        fixed=getattr(env,'events128',None)
        if initial is not None and list(initial)!=prev[1]:return raw(env,seed,*a,**kw)
        if fixed is not None and list(fixed)!=prev[2]:return raw(env,seed,*a,**kw)
        with policy.fixed(env,prev[1][:],prev[2][:]):
            return raw(env,seed,*a,**kw)
    with play._run.using(remember):
        yield


@contextmanager
def addressed(base,pick):
    """Allow only a pure shift the join planner already chose for the pickup."""
    join=base['round024'].get('join29') or {}
    support=dict(join.get('support') or ())
    before=land.prepare.current()
    def candidate(p,i,events):
        s=land._current.get()
        if (not s or s.get('pick')!=pick or pick['slot']!=i or
            support.get(pick['m'])!=pick['at']):return before(p,i,events)
        offer=next((v for v in land.options(p,i,events)
                    if all(v[k]==pick[k] for k in ('slot','m','edge','rank','end')) and v['at']<pick['at']),None)
        if offer is None:return before(p,i,events)
        with land.stage(dict(s,pick=offer)):
            out=before(p,i,events)
            if getattr(p,'practiceLanding',None)==offer:p.practiceLanding=pick
            return out
    with land.prepare.using(candidate):
        yield


def trial(read,args,kw,base,pick,slots):
    import voice15
    try:
        with drafts(slots,False),addressed(base,pick),land.stage(dict(base=base,pick=pick,reserve=True)):
            other=read(*args,**kw)
        if land.old.stable(base,other,pick):return other
    except (voice15.Blocked,ValueError,AssertionError):pass
    return base
