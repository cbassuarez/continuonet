"""ContinuoNet R023. One synchronous inference call in a dedicated Python or WebAssembly worker."""
from hashlib import sha256
from threading import RLock

import assess10
import priority
from r023.core import respond
from r023.placement import allocate
from r023.phrases.phrases23 import audit
from r022.runtime import handle

# Some inherited gesture layers install scoped proposal functions. A whole realization
# owns them through its last verification, including retries and exceptional exits.
_LOCK = RLock()
PRACTICES = ('continuo', 'couperin', 'diruta', 'santamaria')


class NoReading(ValueError):
    pass


def round023(text, bass=None, *, school=None, florid=1, light=None, rh_options=None,
             style='unspecified', distribution='lottery', study=None, **config):
    """Single seed. The score determines every option regardless of the caller."""
    opts = dict(rh_options or {})
    if set(opts) - {'school','omit'}:
        raise ValueError('Unknown right-hand option')
    if school is not None and opts.get('school', school) != school:
        raise ValueError('Conflicting ornament practices')
    school = opts.get('school', 'continuo' if school is None else school)
    if school not in PRACTICES:
        raise ValueError('Unknown ornament practice')
    if config.get('instrument', 'harpsichord') not in ('organ','harpsichord'):
        raise ValueError('Unknown instrument')
    if (config.get('cadences','mr09') != 'mr09' or config.get('right','ornaments') != 'ornaments'
        or not config.get('guarded',True) or config.get('seconds') is not None):
        raise ValueError('Use the complete guarded player')
    config.setdefault('seed',19)
    config.setdefault('cadences','mr09')
    omit, allocation = allocate(text,bass,config,float(florid),light,opts.get('omit',()),distribution)
    request = {'mode':'cadence', **({} if study is None else study)}
    config.update(text=text, bass=bass, rh_options=dict(school=school, omit=omit), round022=request)
    packet = dict(config=config, style=priority.dance(style), placement='free')
    with _LOCK:
        try:
            p = handle(packet,respond)
        except ValueError as exc:
            if exc.args[:1] == ('No verified reading',):
                raise NoReading(*exc.args) from None
            raise
    # Check the final hand even when a later cadence, stroke or travel
    # proposal reached the solver. Never silently erase an emitted note.
    masked = set(omit)
    for n in p['actions']:
        if (n['hand']=='R' and n['i'] in masked
                and n['kind'] not in ('place','spread','resolution')):
            raise NoReading('No verified reading', [
                dict(stage='omission', slot=n['i'], kind=n['kind'], passed=False)])
    trace = p.pop('round022')
    p['round023'] = dict(trace, model='R023', seed=p['seed'], instrument=p['instrument'],
                         school=school, style=style, florid=float(florid), omit=omit,
                         allocation=allocation, interior=audit(p))
    return p


def verified23(p):
    data = assess10.encode(p)
    if sha256(data).hexdigest() != p['round023']['sha256']:
        raise ValueError('Performance changed after verification')
    return data


# Historical callers get exactly the same function object, including the site bridge.
chains = continuo = round023
