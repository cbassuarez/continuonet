"""ContinuoNet R024. Score and verified decisions share a single entry point."""
from hashlib import sha256
from threading import RLock

import assess10
import priority
from r023.core import respond
from r023.placement import allocate
from r023.phrases.phrases23 import audit
from r022.runtime import TRAVEL
from r024.arrival24 import initial
from r024.recall import recall24
from r024 import ledger24

_LOCK = RLock()
PRACTICES = ('continuo', 'couperin', 'diruta', 'santamaria')


class NoReading(ValueError):
    pass


def round024(text, bass=None, *, school=None, florid=1, light=None, rh_options=None,
             style='unspecified', distribution='lottery', study=None, clauses=(),
             remember=None, stroke=None, pince=None, **config):
    """One realization at one seed. The score and options alone determine what plays."""
    if stroke is not None and pince is not None:
        raise ValueError('Only one explicit stroke or bass turn per reading')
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
    marked=tuple(clauses)
    recall={} if remember is None else dict(remember)
    if recall.keys()-{'event','lag','hide','trace'}:
        raise ValueError('Unknown memory instruction')
    plans=[]
    with _LOCK, recall24.policy(**recall):
        try:
            p,packet = initial(packet,respond)
            omit = packet["config"]["rh_options"]["omit"]
            if marked and request['mode']=='cadence':
                from r024.phrasing24 import plan
                ledger24.boundaries(p,marked)
                changed=p['round022']['changed']
                p,plans=plan(p,marked,packet,respond)
                plans[0]['baseline_changed']=changed
        except ValueError as exc:
            if exc.args[:1] == ('No verified reading',):
                raise NoReading(*exc.args) from None
            raise
    withdrawn=p['round022'].get('arrival24',{}).get('suppressed',())
    if withdrawn:
        omit=sorted(set(omit).union(withdrawn))
    masked = set(omit)
    for n in p['actions']:
        if (n['hand']=='R' and n['i'] in masked
                and n['kind'] not in ('place','spread','resolution')):
            raise NoReading('No verified reading', [
                dict(stage='omission', slot=n['i'], kind=n['kind'], passed=False)])
    if request['mode'] in ('up','down','rasgueado'):
        from r024.strokes.normalize24 import normalize
        p=normalize(p)
    trace = p.pop('round022')
    if request['mode'] in TRAVEL and request['event']<len(p['bass']) and request['event'] not in marked:
        marked += (request['event'],)
    ledger24.boundaries(p,marked)
    if recall.get('event') is not None and recall['event']>=len(p['bass'])-1:
        raise ValueError('A remembered release needs a following bass')
    try:
        actual=recall24.verify(p,assess10.encode(p)) if recall else []
    except ValueError as exc:
        raise NoReading('No verified reading', [
            dict(stage='memory', reason=str(exc), passed=False)]) from None
    p['round024'] = result = dict(trace, model='R024', seed=p['seed'], instrument=p['instrument'],
                         school=school, style=style, florid=float(florid), omit=omit,
                         allocation=allocation, interior=audit(p),clauses=sorted(marked),
                         remembered=dict(request=recall,events=[r['event'] for r in actual]))
    if plans:
        result['phrasing']=plans
        result['changed']=result['sha256']!=plans[0]['origin'] or plans[0]['baseline_changed']
    result['evidence']=ledger24.evidence(p)
    if stroke is not None:
        from r024.strokes import strokes24
        return strokes24.apply(p,**stroke)
    if pince is not None:
        from r024.bank import turn24
        return turn24.apply(p,**pince)
    return p


def verified24(p):
    data = assess10.encode(p)
    trace = p['round024']
    if sha256(data).hexdigest() != trace['sha256'] or ledger24.evidence(p)!=trace['evidence']:
        raise ValueError('Performance or evidence changed after verification')
    return data


def performance(p):
    """Materialize physical and musical observations on demand, after the only solve."""
    return ledger24.record(p,verified24(p),clauses=p['round024']['clauses'])


chains = continuo = round023 = round024
verified23 = verified24
