"""Match previous right-hand releases in the proposal, never in the emitted notes."""
from contextlib import contextmanager
from unittest.mock import patch

@contextmanager
def prior(base,required,original,log):
    from r025.anticipate.anticipate25 import commitments
    import keybed
    i=min(required)
    cut=round(960*base['structure'][i]['t'])
    remembered=commitments(base,cut)
    with original(base,required):
        existing=keybed.Bed.commit
        def prepare(kb,events,j,end):
            if j!=i-1:return existing(kb,events,j,end)
            def lift(t,u,m,h):
                old=remembered.get((t,2,m)) if h=='R' else None
                if old and u<old['end']<=min(cut,end):
                    log.add((j,t,m,u,old['end']))
                    return old['end']
                return u
            return existing(kb,[(t,lift(t,u,m,h),m,h,k,v) for t,u,m,h,k,v in events],j,end)
        with patch.object(keybed.Bed,'commit',prepare):
            yield
