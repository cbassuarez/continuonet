"""Rehearse a substituted sixth again with the literal unmarked triad."""
from contextvars import ContextVar
from functools import wraps

_literal=ContextVar('literal168',default=False)


def triad(degrees,b):
    return (degrees.get(1)==b%12 and degrees.get(5)==(b+7)%12
            and 3 in degrees and (degrees[3]-b)%12 in (3,4))


def restrict(s,home,options):
    """Only structural choices enter this gate. Keep divisions intact."""
    if (_literal.get() and s.role=='_' and (s.b-home)%12 in (3,4) and triad(s.degrees,s.b)):
        return tuple(v for v in options if all(m%12 in s.pcs for m in v))
    return options


def substituted(p):
    from figures import keyinfo
    home=keyinfo(p['key'])[1]
    keep=p['round024'].get('join29',{}).get('keep')
    return any((keep is None or s['event']<keep)
               and s['role']=='_' and (s['b']-home)%12 in (3,4) and triad(s['degrees'],s['b'])
               and any(m%12 not in s['pcs'] for m in s['voicing']) for s in p['structure'])


def rehearse(read):
    @wraps(read)
    def call(*args,**kw):
        first=read(*args,**kw)
        if not substituted(first):return first
        # No replacement after issuing a note. Rehearse a complete path on
        # the same seed and incoming hand, including all physical checks.
        token=_literal.set(True)
        try:
            final=read(*args,**kw)
            if substituted(final):raise ValueError('No compatible triadic grip')
            return final
        finally:
            _literal.reset(token)
    return call
