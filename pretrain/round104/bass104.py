"""Occasional left-hand neighbors. Work only on the actual last, retained hand."""
from pathlib import Path
from math import log
import numpy as np
import figures,substitution15
from r024.ledger24 import evidence
from r024.bank import safe24,turn24,policy
from r031 import commit31
from r047 import bass47
from r043 import rehearse43
from r029.join29 import require

DISTANCE=8

def fingers(logbook,anchor,rows,notes,tempo,ppq):
    """The higher key lies towards the thumb. Verify approach, turn and departure."""
    principal=logbook['original_finger']=anchor['finger']
    delta=1 if rows[-2]['pitch']<anchor['pitch'] else -1
    ordered=sorted(range(1,6),key=lambda f:(abs(f-principal),abs(f-3)))
    for f in ordered:
        if not 1<=f+delta<=5:continue
        anchor['finger']=rows[-1]['finger']=f
        rows[-2]['finger']=f+delta
        if substitution15.verify(notes,tempo,ppq,rows):return f+delta

def intensity(florid):
    return min(.64,max(0.,(florid-.5)*1.28))

def distance(request):
    """Any recent, genuinely heard lower addition can postpone the next one."""
    after=(request or {}).get('after')
    if not after:return DISTANCE
    rows=after['body']['physical']['rows']
    last=max((r['tick'] for r in rows if r['hand']=='L' and r['track']==1),default=None)
    return DISTANCE if last is None else min(DISTANCE,1+sum(r['tick']>last and r['track']==0 for r in rows))

def statements(p,keep):
    starts=[s['event'] for s in p['structure'] if not s['part'] and not s['local']]
    ends=starts[1:]+[len(p['bass'])]
    for a,b in list(zip(starts,ends))[:len(p['plans'])]:
        if b<=keep and b-a>=3:yield a,b

def options(p,slots,locked,lo,hi,prior,rng):
    ordered=[]
    for i,s in enumerate(slots):
        if s.part or i in locked or not lo<s.event<hi-1 or s.event-prior<DISTANCE:continue
        if s.b<48 or s.b>62 or p['voicelines'][i].get('flow54'):continue
        for direction in (-1,1):
            def prob(*x):
                if direction!=-1 or x[1]>1.5:return None
                model=policy.load(Path(safe24.__file__).with_name('lower.json'))
                return policy.predict(model,policy.features(*x))
            for wait in (0,150):
                row,reason=safe24.opportunity(p,s.event,s,prob,maximum=6,direction=direction,wait=wait)
                if reason:continue
                # The sign model can rank like short lower hosts only.
                odds=1.
                if row['prob'] is not None:
                    ref=policy.load(Path(safe24.__file__).with_name('lower_clock.json'))
                    x=policy.features(s.b,s.d,s.beat,p['meter'])
                    clock=policy.predict(ref,x)['mordent']
                    odds=max(.5,min(2.,row['prob']['mordent']/max(clock,1e-12)))
                preference=log(odds)+(.4 if direction<0 else 0)-(.72 if wait else 0)
                row.update(direction=direction,wait=wait)
                ordered.append((preference+float(rng.gumbel()),row))
                break
    return [v for _,v in sorted(ordered,key=lambda pair:-pair[0])]

def insert(p,row,request,projection):
    import reader
    logbook=dict(spontaneous=True,reference=p['round024']['sha256'],decisions=[row])
    q=turn24._try(p,row,logbook)
    trace=q['round024']
    trace['pince']=logbook
    trace['evidence']=evidence(q)
    commit31.projected(q,logbook)
    bass47.confirm(p,q,request,projection)
    original=logbook['original_finger']
    played=logbook['fingers']
    f=played[0]
    require(played==[f,f-row['direction'],f],'Wrong left hand orientation')
    del trace['pince']
    trace.setdefault('bass104',[]).append(dict(event=row['event'],at=row['at'],pitch=row['pitch'],
        aux=row['aux'],wait=row['wait'],notes=row['notes'],fingers=played,original_finger=original,
        reference=logbook['reference'],rank='lower' if row['prob'] is not None else 'interpretation'))
    trace['evidence']=evidence(q)
    reader.verified24(q)
    return q

def offer(p,kw):
    trace=p['round024']
    chance=intensity(trace['florid'])
    if (not chance or p['instrument']!='harpsichord' or kw.get('ending') is not None
            or not rehearse43.ordinary(dict(kw,projection=None)) or 'pince' in trace
            or 'strokes24' in trace or 'strokes24' in p
            or trace['mode'] not in ('reference','cadence') or trace['remembered']['request']):return p
    request,projection=kw.get('continuation'),kw.get('projection')
    keep=(request or {}).get('keep') or len(p['bass'])
    slots=None
    prior=-distance(request)
    with commit31.window(request,projection):
        for lo,hi in statements(p,keep):
            rng=np.random.default_rng([p['seed'],104031,lo])
            if rng.random()>=chance:continue
            if slots is None:
                slots=figures.read(p['expanded'],p['sig'],p['meter'])['slots']
                locked=turn24.locked(p).union(trace['omit'])
            for row in options(p,slots,locked,lo,hi,prior,rng):
                try:q=insert(p,row,request,projection)
                except (ValueError,AssertionError):continue
                p,prior=q,row['event']
                break
    return p
