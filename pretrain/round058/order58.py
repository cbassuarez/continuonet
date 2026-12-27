"""Keep the automatic rise in the original solve before any explicit request."""
from functools import wraps
from r024 import ledger24
from r031 import commit31
from r043 import rehearse43


def timed(lock):
    def decorate(read):
        @wraps(read)
        def call(*args, **kw):
            if not rehearse43.ordinary(kw) or kw.get('florid') == 0:
                return read(*args, **kw)
            from r052 import roll52
            with lock:
                p = read(*args, **kw)
                request = kw.get('continuation')
                with commit31.window(request, None):
                    return roll52.apply(p, request)
        return call
    return decorate


def completed(p):
    """The automatic timing is a property of the source, keep its original witness."""
    if 'strokes24' not in p:
        return p
    from r024.strokes import strokes24
    from copy import deepcopy
    strokes24.verify(p)
    if not p['strokes24'].get('automatic52'):
        raise ValueError('Use a single stroke')
    source = deepcopy(p)
    trace = source['round024']
    trace['prior52'] = trace.pop('strokes24')
    del source['strokes24']
    trace['evidence'] = ledger24.evidence(source)
    return source
