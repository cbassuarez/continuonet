"""One requested lower pincé under the whole player's verification rules."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

import assess10
import figures
import keyaudit
import reader
import substitution15
from instrument import render
from r022.movement import movement22
from r024 import ledger24
from r024.strokes.strokes24 import _validate, _event_rows
from r024.voices import voices24
from . import policy, safe24


def _try(p, choice, log):
    q=deepcopy(p)
    event=choice['event']
    original,aux,back=choice['notes']
    n,=[a for a in q['actions'] if a['event']==event and a['bass']]
    n['end']=original[1]/960
    for (x,y,key),kind in ((aux,'lower'),(back,'ornament')):
        q['actions'].append(dict(n,on=x/960,end=y/960,m=key,bass=0,kind=kind))
    q['actions'].sort(key=lambda n:n['on'])
    q['events']=_event_rows(q)
    q['temperament']=render.tuning(a['m'] for a in q['actions'])
    data=assess10.encode(q)
    notes,tempos,ppq=keyaudit.decode(data)
    if not keyaudit.scan(notes,tempos,ppq)['passed']:
        raise ValueError('reset or key coverage')
    # Keep all existing fingers, even after the return. Search only the two inserted keys.
    witness=q['fingering']['assignments']
    anchor,=[r for r in witness if r['tick']==original[0] and r['track']==0]
    anchor['end']=original[1]
    for x,y,m in (aux,back):
        witness.append(dict(anchor,tick=x,end=y,pitch=m,track=1))
    passing=False
    for f in (anchor['finger']+1,anchor['finger']-1,1,2,3,4,5):
        if 1<=f<=5 and f!=anchor['finger']:
            witness[-2]['finger']=f
            if substitution15.verify(notes,tempos,ppq,witness):
                passing=True
                break
    if not passing:
        raise ValueError('no fingering with all existing fingers fixed')
    witness.sort(key=lambda r:(r['tick'],r['end'],r['pitch'],r['track']))
    checks=_validate(q,data)
    before,after=voices24.audit(p),voices24.audit(q)
    if any(before[k]!=after[k] for k in ('warnings','unresolved')):
        raise ValueError('changed voice obligations')
    digest=sha256(data).hexdigest()
    q['mr06'].update(sha256=digest,midi=digest,checks=checks)
    log.update(event=event,status='explicit',fingers=[anchor['finger'],f,anchor['finger']])
    q['round024'].update(sha256=digest,changed=digest!=q['round024']['details']['reference'],
                         verified=checks['literal'],movement=movement22.trace(q,model='recent',quantized=False))
    return q


def apply(p, *, rank='lower', event=None):
    trace=p['round024']
    if 'pince' in trace or trace['mode'] not in ('reference','cadence') or trace['remembered']['request'] or 'strokes24' in trace:
        raise ValueError('Use one unmodified reference or cadence reading')
    if event is not None and (type(event)!=int or not 0<=event<len(p['bass'])):
        raise ValueError('Expected an existing bass event')
    if rank not in ('lower','transfer','lower_clock'):
        raise ValueError('Unknown placement estimate')
    reader.verified24(p)
    model=policy.load(Path(__file__).with_name(rank+'.json'))
    def prob(*args):
        return policy.predict(model,policy.features(*args))
    log=dict(rank=rank,requested=event,status='declined',reference=trace['sha256'],decisions=[])
    protected={i for a,b,*_ in p['counterpoint']['required_motion'] for i in (a,b)}
    protected.update(i for a,*_ in voices24._obligations(p['structure']) for i in (a,a+1))
    protected.update(i for c in trace['details'].get('approaches',()) for i,s in enumerate(p['structure'])
                     if s['event'] in (c['event']-1,c['event']))
    slots=figures.read(p['expanded'],p['sig'],p['meter'])['slots']
    for i,s in enumerate(slots):
        if s.part or (event is not None and event!=s.event):
            continue
        row=dict(event=s.event)
        if p['instrument']!='harpsichord':
            reason='uncalibrated instrument'
        elif s.event in (0,len(p['bass'])-1):
            reason='boundary'
        elif i in protected:
            reason='obligation'
        elif i in trace['omit']:
            reason='suppressed'
        else:
            row,reason=safe24.opportunity(p,s.event,s,prob)
        log['decisions'].append(dict(row,reason=reason))
    candidates=[r for r in log['decisions'] if r['reason'] is None]
    for r in sorted(candidates,key=lambda r:-r['prob']['mordent']):
        try:
            q=_try(p,r,log)
            break
        except (ValueError,AssertionError) as exc:
            r['reason']=str(exc)[:110] or 'native verification'
    else:
        q=deepcopy(p)
    q['round024']['pince']=log
    q['round024']['evidence']=ledger24.evidence(q)
    reader.verified24(q)
    return q
