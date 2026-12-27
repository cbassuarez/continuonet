"""Optional return contrast at the existing head-1 gate. No generation or random draws here."""
from contextlib import contextmanager
from contextvars import ContextVar
from . import returns25

_active = ContextVar('echo25',default=None)
_PPQ = 960
_LENGTHS = (.5,1.,2.)
_DISTANCES = (8,16)


def _request(repeat):
    if repeat is None:
        return None
    if not isinstance(repeat,dict):
        raise ValueError('Expected one return instruction')
    if set(repeat)=={'trace'} and repeat['trace'] is True:
        return dict(trace=True)
    event,lag,hide=repeat.get('event'),repeat.get('lag'),repeat.get('hide',False)
    if (set(repeat)-{'event','lag','hide'} or type(event)!=int or type(lag)!=int
            or lag not in _DISTANCES or event<lag or type(hide)!=bool):
        raise ValueError('Select one returning bass event and a delay of 8 or 16 attacks')
    return dict(event=event,lag=lag,hide=hide)


@contextmanager
def policy(repeat):
    """An exception or a nested off control restores the exact outer context."""
    token=_active.set(_request(repeat))
    try:
        yield
    finally:
        _active.reset(token)


def _meter(tag,meter):
    pair=tag.get('time_signature')
    return f'{pair[0]}/{pair[1]}' if pair else meter


def _same(a,b,n,passes,lag):
    # The append-only finish uses the last cycle number again. Exclude it explicitly.
    j=b['event']
    return (j>=lag and j<n*passes and lag%n==0 and a['event']==j-lag
            and a['cycle']==(j-lag)//n and b['cycle']==j//n and b['d'] in _LENGTHS
            and not b['part'] and all(a[k]==b[k] for k in (
                'local','part','b','bass','text','sig','d','beat','role','pcs','must')))


def _free(p,i):
    env=p.env
    row=p.log[-1]
    if (not env.guarded or env.reading or p.placement=='off' or i in p.omit or i in p.forced
            or i+3>=len(env.sl) or row.get('action')!='base' or row.get('prior') or p.due
            or p.pending or env.carry[i] or env.leave[i] or env.enter[i]
            or any(note['u']>p.a for note in p.held)):
        return False
    for s in env.sl[i-1:i+2]:
        if (getattr(s,'approach',None) or getattr(s,'arrival',None)
                or getattr(s,'sixth19',None) or getattr(s,'hemi',0)):
            return False
    return True


def _observation(event,bass,attacks):
    # Time numerators are integer microseconds times PPQ. Retain the actual right
    # strikes, even ones outside the window, independently of the single-bit cue.
    a,m,u=bass[event]
    b,_,v=bass[event+1]
    if a>=b or u>=v:
        raise ValueError('Unclosed return observation')
    hits=sorted([t,key,time] for t,key,time in attacks if a<=t<b)
    scale=1000*_PPQ
    flag=returns25.activity(m,(v-u)/scale,((key,(time-u)/scale) for _,key,time in hits))
    return dict(event=event,bass=m,ticks=[a,b],clock=[u,v],attacks=hits,flag=flag)


def _decision(slot,s,meter,bass,attacks,lag,cfg):
    j=s['event']
    old=_observation(j-lag,bass,attacks)
    recent=[_observation(k,bass,attacks) for k in range(j-4,j)]
    trace=cfg.get('trace',False)
    hidden=cfg.get('hide',False)
    estimate=returns25.predict(s['d'],s['beat'],meter,[x['flag'] for x in recent],
                               None if hidden else old['flag'],lag,event=j)
    step=0. if trace else estimate['delta_logit']/2
    return dict(event=j,slot=slot,cycle=s['cycle'],position=s['local'],lag=lag,
                source_event=j-lag,trace=trace,hidden=hidden,observed=old,
                recent=recent,prediction=estimate,tilt=[0.,-step,step])


def adjust(self,i,head,z):
    """At the pre-priority point. A rejected local attempt discards its own row."""
    cfg=_active.get()
    if cfg is None or head!=1 or len(z)!=3 or not self.pool20:
        return z
    env=self.env
    s=env.sl[i]
    j=s.event
    if j<8 or j!=cfg.get('event',j) or not _free(self,i):
        return z
    if any(len(env.parts[k])!=1 for k in range(j-4,j+1)):
        return z
    rows=[]
    for lag in (_DISTANCES if cfg.get('trace') else [cfg['lag']]):
        if j<lag or len(env.parts[j-lag])!=1:
            continue
        old=env.sl[env.parts[j-lag][0]]
        if not _same(vars(old),vars(s),env.n,env.cycles,lag):
            continue
        # No proposed target notes or releases. kb.time is the current bass onset.
        notes=self.kb.notes[:self.initial]
        bass=[(n['a'],n['m'],n['onset']) for n in notes if n['bass']]
        if len(bass)!=j or self.a!=self.kb.start:
            raise ValueError('Incomplete performed bass prefix')
        bass.append((self.a,s.b,self.kb.time))
        attacks=[(n['a'],n['m'],n['onset']) for n in notes if n['hand']=='R']
        rows.append(_decision(i,vars(s),_meter(env.tag,env.meter),bass,attacks,lag,cfg))
    if not rows:
        return z
    self.log[-1]['echo25']=rows
    if cfg.get('trace') or cfg['hide']:
        return z
    return [v+t for v,t in zip(z,rows[0]['tilt'],strict=True)]


def verify(p,repeat):
    """Use only finalized MIDI for the independent reconstruction of the five observations."""
    import assess10
    import keyaudit
    cfg=_request(repeat)
    rows=[(v,r) for v in p['voicelines'] for r in v.get('echo25',())]
    if cfg is None:
        if rows:
            raise ValueError('Unexpected return evidence')
        return None
    event=cfg.get('event')
    if event is not None and event>=len(p['bass']):
        raise ValueError('Return event outside the score')
    result=dict(request=cfg,status='trace' if cfg.get('trace') else 'declined',events=[],rows=[])
    if not rows:
        return result
    notes,tempo,ppq=keyaudit.decode(assess10.encode(p))
    clock=keyaudit.clock(tempo)
    bass=[(a,m,clock(a)) for a,b,m,h in notes if h==0]
    if ppq!=_PPQ or [(t,m) for t,m,_ in bass]!=[(round(q*ppq),m) for m,q,_,_ in p['bass']]:
        raise ValueError('Return bass mismatch')
    attacks=[(a,m,clock(a)) for a,b,m,h in notes if h==2]
    slots={}
    for s in p['structure']:
        slots.setdefault(s['event'],[]).append(s)
    passes=len(p['plans'])
    n=sum(s['cycle']==0 and s['part']==0 for s in p['structure'])
    if passes<2 or n==0:
        raise ValueError('Return requires repeated statements')
    protected={r[k] for r in p['cadential']['cadences'] for k in ('approach','arrival')}
    omitted=set(p['round024']['omit'])
    seen=set()
    for v,r in rows:
        i=v['slot']
        s=p['structure'][i]
        j,lag=s['event'],r['lag']
        if (type(lag)!=int or lag not in _DISTANCES or (j,lag) in seen
                or (event is not None and (event!=j or lag!=cfg['lag']))
                or j<lag or j+1>=len(bass) or i+3>=len(p['structure']) or i in omitted or v.get('prior')
                or v.get('entry14') not in ('free','plain','ornament') or len(v['entry_probs'])!=3
                or protected.intersection((i-1,i,i+1))
                or any(len(slots[k])!=1 for k in (j-lag,*range(j-4,j+1)))
                or not _same(slots[j-lag][0],s,n,passes,lag)):
            raise ValueError('Invalid return target')
        seen.add((j,lag))
        check=_decision(i,s,_meter(p,p['meter']),bass,attacks,lag,cfg)
        if r!=check:
            raise ValueError('Return history differs from the emitted MIDI')
        # A chosen ornament may still yield a plain key at the later MR04 selection.
        chosen=[d['chosen'] for d in v.get('priority05',()) if d['head']==1]
        gate=('free','plain','ornament')[chosen[0]] if chosen else v['entry14']
        result['rows'].append(dict(event=j,slot=i,lag=lag,source_event=j-lag,gate=gate,
                                 old=r['observed']['flag'],visible=r['prediction']['old'],
                                 recent=r['prediction']['recent_flags'],entry=v['entry14'],
                                 tilt=r['tilt'],target=_observation(j,bass,attacks)['flag']))
        if j not in result['events']:
            result['events'].append(j)
    if event is not None:
        result['status']='hidden' if cfg['hide'] else 'offered'
    return result


@contextmanager
def matched(base):
    """Experiment only. Under the reader lock, fix the clock to the no-return reading."""
    if base is None:
        yield
        return
    from unittest.mock import patch
    import play
    perform=play.perform
    periods=tuple(int(row['mpb']) for row in base['trajectory'])
    def same_clock(*args,**kw):
        # The cadence reader may independently pin the identical reference.
        if kw.get('clock33') is not None and tuple(kw['clock33'])!=periods:
            raise ValueError('Conflicting fixed clocks')
        return perform(*args,**dict(kw,clock33=periods))
    with patch.object(play,'perform',same_clock):
        yield


def compare(base,p,repeat):
    """Strict opt-in control against the full source performance. Never refinger the prefix."""
    from hashlib import sha256
    import assess10
    import keyaudit
    cfg=_request(repeat)
    if cfg is None or cfg.get('trace') or cfg['hide']:
        raise ValueError('Expected one visible return target')
    j=cfg['event']
    evidence=verify(p,cfg)
    def snapshot(piece):
        data=assess10.encode(piece)
        notes,tempo,ppq=keyaudit.decode(data)
        cut=round(piece['bass'][j][1]*ppq)
        edge=round(piece['bass'][j+1][1]*ppq) if j+1<len(piece['bass']) else None
        fingers=piece['fingering']['assignments']
        slots=piece['structure']
        trace=piece['round024']
        return dict(digest=sha256(data).hexdigest(),clock=(ppq,tempo),
                    piece=[piece.get(k) for k in ('instrument','seed','key','meter','time_signature',
                                                  'expanded','bass','registration','cadential')],
                    allocation=[trace[k] for k in ('omit','allocation','school','florid','style')],
                    positions=[{k:v for k,v in s.items() if k!='voicing'} for s in slots],
                    grips=[s['voicing'] for s in slots if s['event']<=j],
                    all_grips=[s['voicing'] for s in slots],
                    prefix=[n for n in notes if n[0]<cut],
                    fingers=[r for r in fingers if r['tick']<cut],
                    left=[n for n in notes if n[3]!=2],
                    left_fingers=[r for r in fingers if r['track']!=2],
                    attacks=[(a,m) for a,b,m,h in notes if h==2 and cut<=a and (edge is None or a<edge)])
    a,b=map(snapshot,(base,p))
    changed=a['digest']!=b['digest']
    altered=a['attacks']!=b['attacks']
    checks={k:a[k]==b[k] for k in ('piece','allocation','positions','grips','prefix','fingers',
                                    'clock','left','left_fingers')}
    # A downstream retry may silently withdraw a proposed ornament. Do not certify an
    # altered performance when either side lacked the original optional entry.
    slot=next(i for i,s in enumerate(base['structure']) if s['event']==j)
    log=base['voicelines'][slot]
    checks['opportunity']=not changed or (evidence['status']=='offered' and
        not log.get('prior') and len(log.get('entry_probs',()))==3)
    checks['target']=not changed or altered
    return dict(passed=all(checks.values()),checks=checks,changed=changed,
                changed_attacks=altered,all_grips=a['all_grips']==b['all_grips'],
                source=a['digest'],candidate=b['digest'])
