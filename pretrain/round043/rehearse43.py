"""Plan the first entire performance with the same obligations as a return."""
from contextvars import ContextVar
from functools import wraps

_fresh=ContextVar('fresh43',default=False)


def ordinary(kw):
    cont=kw.get('continuation')
    return (kw.get('projection') is None and not kw.get('clauses') and not kw.get('breath')
            and kw.get('anticipate',True) and all(kw.get(k) is None for k in
                ('study','stroke','remember','pince','repeat','opening','upper','answer'))
            and (cont is None or type(cont) is dict and 'recall' not in cont))


def classify(read):
    # Classify at the public call, before a study unwraps its instructions.
    @wraps(read)
    def call(*args,**kw):
        packet=kw.get('continuation')
        token=_fresh.set(ordinary(kw) and (not packet or
                         packet.get('after') is None and packet.get('keep') is None))
        try:
            return read(*args,**kw)
        finally:
            _fresh.reset(token)
    return call


def fresh():
    return _fresh.get()


def compare(first,p,required,pinned):
    from r029.join29 import require,sevenths,complete
    current=sevenths(p,None)
    def intent(table):
        return {i:(r['degree'],r['local_pc'],r['family']) for i,r in table.items()}
    require(intent(required)==intent(current),'Changed cadential destination')
    complete(p,current,p['fingering']['assignments'])
    for key in ('seed','key','instrument','registration','bass','expanded','meter','time_signature'):
        require(first.get(key)==p.get(key),'Changed '+key)
    def shape(piece):
        return [{k:v for k,v in s.items() if k!='voicing'} for s in piece['structure']]
    require(shape(first)==shape(p),'Changed written harmony')
    def lower(piece):
        return [r for r in piece['fingering']['assignments'] if r['track']!=2]
    def clock(piece):
        return [v['mpb'] for v in piece['trajectory']]
    flags=dict(clock=clock(first)==clock(p),lower=lower(first)==lower(p))
    require(not pinned or all(flags.values()),'Changed pinned clock or lower hand')
    return flags
