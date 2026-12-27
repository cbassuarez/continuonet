"""Schedule only a lower turn whose three contacts survive the committed cut."""
from contextlib import contextmanager
from contextvars import ContextVar

_window=ContextVar('bass_window',default=(None,None))


@contextmanager
def window(continuation,projection):
    token=_window.set(((continuation or {}).get('keep'),projection))
    try:
        yield
    finally:
        _window.reset(token)


def preview(event):
    keep,_=_window.get()
    return type(keep) is int and event>=keep


def check(log,rows,origin=0):
    if not log or log['status']!='explicit':
        return
    target,=(d for d in log['decisions'] if d['event']==log['event'])
    for track,(a,b,m),finger in zip((0,1,1),target['notes'],log['fingers'],strict=True):
        if sum(n['tick']==a+origin and n['end']==b+origin and n['pitch']==m
               and n['track']==track and n['hand']=='L' and n['finger']==finger for n in rows)!=1:
            raise ValueError('Bass turn lost a scheduled contact')


def projected(p,log):
    keep,projection=_window.get()
    if projection is None:
        return
    # Inspect the same projection as the judge. Never keep the shortened bass
    # alone. A declined offer leaves the entire original principal available.
    import reader
    from r024.ledger24 import evidence
    from r029.join29 import portion
    p['round024']['pince']=log
    p['round024']['evidence']=evidence(p)
    part,_,_=portion(p,reader.verified24(p),keep,projection)
    check(log,part['rows'])
