"""Request-local rehearsal state. No mutation of reader or solver functions."""
from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps


def dispatch(native):
    """Bind only inside a request. Nested rehearsals restore the caller's policy."""
    active=ContextVar(native.__qualname__,default=native)

    @contextmanager
    def using(behavior):
        token=active.set(behavior)
        try:
            yield
        finally:
            active.reset(token)

    @wraps(native)
    def call(*a,**kw):
        return active.get()(*a,**kw)

    call.current=active.get
    call.using=using
    return call


@contextmanager
def fixed(env,times,events):
    missing=object()
    saved={k:getattr(env,k,missing) for k in ('clock33','events128')}
    try:
        env.clock33,env.events128=times,events
        yield
    finally:
        for k,v in saved.items():
            if v is missing:
                delattr(env,k)
            else:
                setattr(env,k,v)


@contextmanager
def constrain(base):
    """Keep prior tempo and actions only where the score and seed already agree."""
    from r071 import respond71
    original,previous=respond71.reserve.current(),respond71.anchor.current()
    bass=[(m,q,d) for m,q,d,_ in base['bass']]
    clock=[int(t['mpb']) for t in base['trajectory']]
    actions=[(t['action'],t['mode']) for t in base['trajectory']]

    def reserve(env,override):
        planned=original(env,override)
        if planned is not None:
            return planned
        if [(r['b'],r['on'],r['d']) for r in env.score]==bass:
            return clock[:]

    def anchor(k):
        old=previous(k)
        return old if old is not None or k>=len(actions) else actions[k]

    with respond71.reserve.using(reserve),respond71.anchor.using(anchor):
        yield
