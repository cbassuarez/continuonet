"""Break one unconstrained grip with this pulse's empirical rhythm, before key commitment."""
from contextvars import ContextVar
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
import json
import numpy as np
from . import pulse33 as net

_current=ContextVar('dance33',default=None)
STUDIES={'dance':'full','dance8':'i8','pulse':'history'}

def select(upper,style,meter):
    if upper not in tuple(STUDIES):return None,upper
    sig='3/4' if meter==3 else str(meter)
    name=net.canonical(style,sig)
    if name is None:return None,None
    return (sig,name,STUDIES[upper]),None

@contextmanager
def policy(selection):
    token=_current.set(selection)
    try:yield
    finally:_current.reset(token)

@lru_cache(None)
def weights():
    return json.loads(Path(__file__).with_name('pulse33.json').read_bytes())

def prior(a,width,onsets,clock):
    if a<width:return -1
    anchors=[]
    for tick in sorted(t for t in onsets if a-width<=t<a):
        if not anchors or clock(tick)-clock(anchors[-1])>60000*960:
            anchors.append(tick)
    return min(3,len(anchors))

def forecast(selection,seed,i,j,past):
    sig,c,model=selection
    p,q=net.predict(weights()[net.family(sig)][model],sig,j,past,c)
    u,v=np.random.default_rng([seed,i,33033]).random(2).tolist()
    phase=min(3,sum(u>=sum(p[:k]) for k in (1,2,3)))
    return dict(previous=past,position=j,probabilities=p,conditional=q,draw=[u,v],
                phase=phase,third=v<q[phase])

def eligible(p,i,quiet):
    if quiet or _current.get() is None:return False
    from r025 import bar25
    import priority_runtime
    e,kb=p.env,p.kb
    s=e.sl[i]
    if not bar25.free(p,i) or priority_runtime.signature(e)!=_current.get()[0]:return False
    unit=1 if _current.get()[0]=='3/4' else 1.5
    j=s.beat/unit
    r=p.log[-1]
    return (s.role in ('_','53','6') and s.d>=unit and abs(j-round(j))<1.e-6
        and 0<=round(j)<net.PULSES[_current.get()[0]] and r['action']=='base'
        and not (p.due or p.pending or getattr(p,'support21',None) or p.hold_bass_run(i)
          or getattr(s,'sixth19',None) or r.get('grip04') or r.get('mr04')
          or i in kb.cad.starts or i in kb.cad.land or e.enter[i] or e.carry[i]
          or e.leave[i] or e.carry[i+1] or any(n['u']>p.a for n in p.held)
          or any('pulse33' in old and e.sl[old['slot']].t>=s.t-s.beat for old in p.log[:-1])))

def lead(p,i,bass,quiet):
    """Leave at least one slot between early chord offers, open to the natural line."""
    if not eligible(p,i,quiet):return None
    e,kb=p.env,p.kb
    s=e.sl[i]
    if s.d<2*(1 if _current.get()[0]=='3/4' else 1.5) or s.beat:return None
    if len(p.log)>1 and p.log[-2].get('pulse33',{}).get('long'):return None
    keys=e.path[i]
    if len(keys)!=3 or any(kb.down(m,p.a) for m in keys):return None
    lift=min(p.a+round(.86*(p.b-p.a)),p.b-kb.ticks(.092))
    chord=bass+[(p.a,lift,m,'R','place',True) for m in keys]
    import grips04
    if not grips04.feasible(p,i,chord):return None
    proposed=p.project(i,chord,True,'hold')
    return project(p,i,proposed,False,long=True)

def project(p,i,events,quiet,long=False):
    if not eligible(p,i,quiet):return events
    import keyaudit,grips04
    e,kb,row=p.env,p.kb,p.log[-1]
    s=e.sl[i]
    selection=_current.get()
    compound=selection[0]!='3/4'
    width=1440 if compound else 960
    chord=sorted((a,m,b,k) for k,(a,b,m,h,_,_) in enumerate(events) if h=='R')
    bass=[(a,b) for a,b,m,h,kind,_ in events if h=='L' and kind=='bass']
    if (len(bass)!=1 or len(chord) not in (2,3) or len({m for a,m,b,k in chord})!=len(chord)
        or any(events[k][4] not in ('spread','place') or kb.down(m,p.a) or
               a<p.a or kb.sec(a-p.a)>.06 for a,m,b,k in chord)):return events
    last=prior(p.a,width,(n['a'] for n in kb.notes if n['hand']=='R'),keyaudit.clock(p.tempo15))
    plan=forecast(selection,e.seed,i,round(s.beat*960/width),last)
    phase=plan['phase']
    # A later third must fit in this pulse. Do not squeeze it into a two-key grip.
    second=((0,1/3,.5,2/3) if compound else (0,.25,.5,.75))[phase]
    third=((0,2/3,2/3,5/6) if compound else (0,.5,.75,0))[phase]
    triple=bool(plan['third'] and third and len(chord)==3)
    grid=[0,second,third] if triple else [0]*(len(chord)-1)+[second]
    trial=events.copy()
    for (a,m,b,k),offset in zip(chord,grid,strict=True):
        if not offset:continue
        t=chord[0][0]+round(width*offset)
        if (t<=a or t>=p.a+width or kb.sec(b-t)<.1 or b-t<.21*(p.b-p.a)):return events
        trial[k]=(t,b,m,'R','spread',events[k][5])
    def keys(values):return sorted([t,m,b] for t,b,m,h,_,_ in values if h=='R')
    earned=keys(trial)
    if kb.sec(min([bass[0][1]]+[b for t,m,b in earned])-earned[-1][0])<.055:return events
    if not grips04.feasible(p,i,trial):return events
    row['pulse33']=dict(plan,long=long,before=keys(events),proposed=earned,triple=triple)
    return trial

def verify(p,selection):
    """Attribute a change only to the exact contacts retained after every retry."""
    import assess10,keyaudit
    notes,tempo,ppq=keyaudit.decode(assess10.encode(p))
    if ppq!=960:raise ValueError('Expected 960 ticks')
    sig,c,model=selection
    width=960 if sig=='3/4' else 1440
    right=[(a,m,b) for a,b,m,h in notes if h==2]
    clock=keyaudit.clock(tempo)
    result=dict(meter=sig,label=c,model=model,compact=[],opened=[],triples=[],unconfirmed=[])
    for row in p['voicelines']:
        if 'pulse33' not in row:continue
        site=row['pulse33']
        i=row['slot']
        s=p['structure'][i]
        a=round(s['t']*ppq)
        end=a+round(s['d']*ppq)
        past=prior(a,width,(t for t,m,b in right),clock)
        plan=forecast(selection,p['seed'],i,round(s['beat']*ppq/width),past)
        actual=sorted([t,m,b] for t,m,b in right if a<=t<end)
        if any(site[k]!=v for k,v in plan.items()) or actual!=site['proposed']:
            result['unconfirmed'].append(i)
            continue
        result['opened' if plan['phase'] else 'compact'].append(i)
        if site['triple']:result['triples'].append(i)
    return result
