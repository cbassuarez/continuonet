"""One previously unplayed chord may prepare the seventh, after the ordinary search."""
from contextlib import contextmanager
from contextvars import ContextVar

_stream = ContextVar('continuation36',default=False)

@contextmanager
def streaming():
    token=_stream.set(True)
    try:
        yield
    finally:
        _stream.reset(token)


def boundary(p,slot):
    if _stream.get() or slot<2:
        return None
    before,approach=p['structure'][slot-1:slot+1]
    if (before['cycle']!=approach['cycle'] or before['local']<=0 or
            before['local']+1!=approach['local'] or before['part'] or
            before['event']+1!=approach['event']):
        return None
    return round(before['t']*960)


def rescue(base,offers,cut,prove,accept):
    """Run the identical proof on each rejected proposal in its original order."""
    if cut is None:
        return base
    for trial,muted,extra in offers:
        try:
            prove(base,trial,cut,muted)
        except (ValueError,AssertionError):
            continue
        return accept(trial,extra,cut)
    return base
