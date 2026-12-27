"""Offer free openings before key-down. Observe actual overlap after projection and local repair."""
from contextvars import ContextVar
from contextlib import contextmanager
from statistics import median
import numpy as np
from r022.gesture.gesture22 import opening
from . import touch25 as law

_active=ContextVar('opening',default=None)


@contextmanager
def policy(request):
    cfg=None
    if request is not None:
        cfg=dict(request)
        if set(cfg)-{'mode','event','hide'}:
            raise ValueError('Unknown opening option')
        if cfg.setdefault('mode','long') not in ('trace','clock','recent','last','long'):
            raise ValueError('Choose an opening context')
        event=cfg.get('event')
        if 'event' in cfg and (type(event)!=int or event<0):
            raise ValueError('Expected nonnegative event index')
        hide=cfg.get('hide')
        if 'hide' in cfg and (type(hide)!=int or hide not in (8,16) or event is None or event<hide):
            raise ValueError('Only an identified older observation can be hidden')
    token=_active.set(cfg)
    try:
        yield
    finally:
        _active.reset(token)


def observed(bass,seconds,rows):
    # Fresh keys only. Continuations across this bass are not new onsets.
    hits=sorted((t,m,u) for m,t,u in rows if m>=max(48,bass+3) and 0<=t<=min(.24,seconds-.061))
    if len(hits)!=3:
        return None
    t,keys,off=zip(*hits)
    if len(set(keys))!=3 or max(keys)-min(keys)>12 or min(off)<t[-1]+.032:
        return None
    return opening(keys,t)[:2]


def context(history,periods,quarters,strong,event,cfg,seed):
    x=law.clock(quarters,median(periods[-6:]) if periods else .7,strong)
    hide=event-cfg['hide'] if cfg.get('event')==event and 'hide' in cfg else None
    visible=[r for r in history if r[0]!=hide]
    probabilities={name:law.predict(x,event,visible,name)['up'] for name in ('clock','last','recent','long')}
    draw=float(np.random.default_rng([seed,event,25051]).random())
    return dict(event=event,prior=len(history),visible=len(visible),draw=draw,up=probabilities,
                cue=hide,removed=len(history)!=len(visible))


def respond(p,i,events,quiet):
    cfg=_active.get()
    if cfg is None or p.env.organ:
        return events
    import grips04
    e=p.env
    s=e.sl[i]
    j=s.event
    row=p.log[-1]
    row.pop('opening25',None)
    if (quiet or i in p.omit or i in p.forced or p.without_time or s.part or len(e.parts[j])!=1
        or row.get('action')!='base' or row.get('prior') or row.get('grip04') or row.get('mr04')
        or hasattr(s,'approach') or hasattr(s,'arrival') or getattr(s,'hemi',0)
        or i+2>=len(e.sl) or e.carry[i] or e.enter[i] or e.leave[i]
        or any(n['u']>p.a for n in p.held) or p.kb.sec(p.b-p.a)<.45):
        return events
    fresh=sorted((m,a,u,h,k,v) for a,u,m,h,k,v in events if h=='R')
    if (len(fresh)!=3 or tuple(m for m,*_ in fresh)!=tuple(e.path[i]) or
            any(k not in ('place','spread') for m,a,u,h,k,v in fresh)):
        return events
    kb=p.kb
    actual=observed(s.b,kb.sec(p.b-p.a),[(m,kb.sec(a-p.a),kb.sec(u-p.a)) for m,a,u,*_ in fresh])
    if not actual or actual[0] not in ('compact','up'):
        return events
    decision=context(getattr(kb,'heard25',[]),getattr(kb,'periods25',[]),s.d,s.beat==0,j,cfg,e.seed)
    row['opening25']=decision
    decision.update(current=actual[0],status='observe')
    mode=cfg['mode']
    if mode=='trace' or j!=cfg.get('event',j):
        return events
    wanted='up' if decision['draw']<decision['up'][mode] else 'compact'
    decision.update(wanted=wanted,status='keep')
    if wanted==actual[0]:
        return events
    start=min(a for _,a,*_ in fresh)
    step=kb.ticks(law.fitted()['width']/2) if wanted=='up' else 0
    attacks=[start+k*step for k in range(3)]
    if kb.sec(attacks[-1]-p.a)>.24 or kb.sec(min(n[2] for n in fresh)-attacks[-1])<.055:
        decision['status']='time'
        return events
    proposal=[n for n in events if n[3]!='R']
    proposal.extend((a,u,m,h,'spread' if step else 'place',v)
                    for a,(m,_,u,h,k,v) in zip(attacks,fresh,strict=True))
    if not grips04.feasible(p,i,proposal):
        decision['status']='hand'
        return events
    decision.update(status='offer',attacks=attacks)
    return proposal


def listen(kb,env,event):
    if _active.get() is None or env.organ:
        return
    if not hasattr(kb,'heard25'):
        kb.heard25,kb.periods25=[],[]
    chord=kb.e
    s=env.sl[env.parts[event][0]]
    measured=observed(s.b,kb.sec(kb.stop-kb.start),
        [(n['m'],kb.sec(n['a']-kb.start),kb.sec(n['u']-kb.start))
         for n in kb.notes[kb.first:] if n['hand']=='R'])
    if measured:
        x=law.clock(chord['d'],median(kb.periods25[-6:]) if kb.periods25 else .7,s.beat==0)
        kb.heard25.append(law.observation(event,*measured,x,law.fitted()))
    kb.periods25.append(kb.mpb/1.e6)


def verify(p,cfg):
    """Rebuild prior observations from encoded contacts, including their actual key-up times."""
    if cfg is None:
        return
    import assess10,keyaudit
    if 'event' in cfg and cfg['event']>=len(p['bass']):
        raise ValueError('Opening event exceeds the written bass')
    notes,tempo,ppq=keyaudit.decode(assess10.encode(p))
    seconds=keyaudit.clock(tempo)
    history,periods=[],[]
    decisions={r['slot']:r['opening25'] for r in p['voicelines'] if 'opening25' in r}
    starts={s['event']:i for i,s in enumerate(p['structure']) if not s['part']}
    for j,(m,t,d,_) in enumerate(p['bass']):
        i=starts[j]
        a,b=round(t*ppq),round((t+d)*ppq)
        sec=lambda u:(seconds(u)-seconds(a))/(1.e6*ppq)
        raw=[(k,on,u) for on,u,k,h in notes if h==2 and a<=on<b]
        measured=observed(m,sec(b),[(k,sec(on),sec(u)) for k,on,u in raw])
        strong=p['structure'][i]['beat']==0
        if i in decisions:
            r=decisions[i]
            check=context(history,periods,d,strong,j,cfg,p['seed'])
            if any(r[k]!=v for k,v in check.items() if k!='up') or any(
                    abs(r['up'][k]-v)>1.e-10 for k,v in check['up'].items()):
                raise ValueError('Opening history does not match final contacts')
            if r['status']=='offer' and (not measured or measured[0]!=r['wanted'] or
                    sorted(on for k,on,u in raw)!=r['attacks']):
                raise ValueError('Projected gesture did not reach the keys')
        if measured:
            x=law.clock(d,median(periods[-6:]) if periods else .7,strong)
            history.append(law.observation(j,*measured,x,law.fitted()))
        periods.append(sec(b)/d)
    return dict(request=cfg,heard=len(history),eligible=len(decisions),
                changed=sum(r['status']=='offer' for r in decisions.values()))
