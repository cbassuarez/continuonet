"""Carry realized upper activity into the next bar. Optional score-specific rhythm exercises."""
from contextvars import ContextVar
from contextlib import contextmanager
import math
import numpy as np

from r025.dances import dance25 as d

_current=ContextVar('bar25',default=None)


@contextmanager
def policy(request):
    if request is not None and request not in ('trace','meter','context',*d.exemplars()):
        raise ValueError('Unknown upper-part model or source')
    token=_current.set(request)
    try:
        yield
    finally:
        _current.reset(token)


def prior(signature,start,notes,time):
    """Use only completed bar information. Reconstruct attack groups before counting them."""
    _,count,unit,_=d.meter(signature)
    lo=start-round(count*unit*960)
    if lo<0:
        return None
    on=[]
    off=[]
    for a,b in notes:
        if a>=start or b<=lo:
            continue
        if a>=lo:
            on.append(a)
        off.append((min(b,start)-lo)/960)
    groups=[]
    for onset in sorted(on):
        if not groups or time(onset)-time(groups[-1])>60000*960:
            groups.append(onset)
    return d.previous(signature,[(t-lo)/960 for t in groups],off)


def odds(p):
    p=min(.975,max(.025,p))
    return math.log(p/(1-p))


def estimate(signature,previous,request):
    base=d.predict(signature)
    if request in ('trace','context','meter'):
        forecast=d.predict(signature,previous)
    else:
        forecast=d.exemplar(request,signature,previous)
    changes=[]
    for item in ('density','renew'):
        x,y=base[item],forecast[item]
        if x is None or y is None:
            continue
        if item=='density':
            x,y=sum(x[2:]),sum(y[2:])
        changes.append(odds(y)-odds(x))
    delta=max(-1.,min(1.,sum(changes)/len(changes))) if changes else 0.
    return dict(previous=previous,meter=signature,delta=delta,renew=forecast['renew'],
                density=forecast['density'],dotted=forecast['dotted'],used=forecast['used'])


def decide(p,i):
    import priority_runtime
    import keyaudit
    sig=priority_runtime.signature(p.env)
    s=p.env.sl[i]
    start=round((s.t-s.beat)*960)
    time=keyaudit.clock(p.tempo15)
    notes=((n['a'],n['u']) for n in p.kb.notes if n['hand']=='R')
    last=prior(sig,start,notes,time)
    return estimate(sig,last,_current.get())


def free(p,i):
    e=p.env
    s=e.sl[i]
    return (i not in p.omit and i not in p.forced and not p.without_time and
        not s.part and len(e.parts[s.event])==1 and not getattr(s,'hemi',0)
        and not (getattr(s,'approach',None) or getattr(s,'arrival',None))
        and i+2<len(e.sl) and not p.log[-1].get('prior'))


def adjust(p,i,head,z):
    request=_current.get()
    if not request or head!=1 or len(z)!=3 or not free(p,i):
        return z
    plan=decide(p,i)
    delta=plan['delta'] if request not in ('trace','meter') else 0.
    p.log[-1]['bar25']=dict(plan,applied=delta)
    return [z[0],z[1]-.5*delta,z[2]+.5*delta]


def lead(p,i,bass,quiet):
    """A long unbound sonority can take the place of a line before its first attack."""
    request=_current.get()
    if not request or request in ('trace','meter','context') or quiet or not free(p,i):
        return None
    import priority_runtime
    e,kb,row=p.env,p.kb,p.log[-1]
    s=e.sl[i]
    if (s.d<2*d.meter(priority_runtime.signature(e))[2] or s.beat or
            s.role not in ('_', '53') or e.organ or p.due or p.pending or
            i in kb.cad.starts or i in kb.cad.land or p.hold_bass_run(i)
            or getattr(s,'sixth19',None) or getattr(p,'support21',None)
            or any(n['u']>p.a for n in p.held)
            or any(v.get('bar25',{}).get('early') for v in p.log[:-1]
                   if e.sl[v['slot']].cycle==s.cycle)):
        return None
    keys=e.path[i]
    if len(keys)!=3 or any(kb.down(m,p.a) for m in keys):
        return None
    lift=min(p.a+round(.86*(p.b-p.a)),p.b-kb.ticks(.092))
    chord=bass+[(p.a,lift,m,'R','place',True) for m in keys]
    offer=project(p,i,chord,False)
    if offer is chord:
        return None
    row['bar25']['early']=True
    return p.project(i,offer,True,'hold')


def project(p,i,events,quiet):
    request=_current.get()
    if not request or request in ('trace','meter','context') or quiet or not free(p,i):
        return events
    import grips04
    e,kb,row=p.env,p.kb,p.log[-1]
    s=e.sl[i]
    if (row['action']!='base' or row.get('grip04') or row.get('mr04') or
            e.enter[i] or e.carry[i] or e.leave[i] or e.carry[i+1]):
        return events
    forecast=row.get('bar25') or decide(p,i)
    sig=forecast['meter']
    _,n,unit,compound=d.meter(sig)
    if (forecast['renew'] is None or forecast['dotted'] is None or s.d<unit
            or abs(s.beat/unit-round(s.beat/unit))>1.e-6):
        return events
    chord=sorted((m,j,a,b) for j,(a,b,m,h,k,v) in enumerate(events) if h=='R')
    if (len(chord)<(3 if compound else 2) or len(chord)>3
        or any(events[j][4] not in ('spread','place') or kb.sec(a-p.a)>.14 for _,j,a,b in chord)):
        return events
    # Keep existing onset of the first entering key. No written pitches are added.
    first=min(n[2] for n in chord)
    chosen=sorted(chord,key=lambda n:(n[2],n[0]))
    trial=events.copy()
    roll,dotted=np.random.default_rng([e.seed,i,25100]).random(2).tolist()
    if roll>=forecast['renew']:
        return events
    uneven=dotted<forecast['dotted']
    if compound:
        grid=[0.,.5 if uneven else 1/3,2/3]
    else:
        grid=[0.]*(len(chord)-1)+[.75 if uneven else .5]
    for (m,j,a,b),phase in zip(chosen,grid,strict=True):
        t=max(a,first+round(phase*unit*960))
        if kb.sec(b-t)<.10 or (b-t)<.21*(p.b-p.a):
            return events
        trial[j]=(t,b,m,'R','spread',events[j][5])
    landed=[(a,b,m) for a,b,m,h,k,v in trial if h=='R']
    if kb.sec(min(b for a,b,m in landed)-max(a for a,b,m in landed))<.055:
        return events
    if not grips04.feasible(p,i,trial):
        return events
    row['bar25']=dict(forecast,applied=forecast.get('applied',0.),
                      sweep=dict(draw=roll,shape_draw=dotted,dotted=uneven,
                                 attacks=sorted([t,m] for t,b,m in landed)))
    return trial


def verify(p,request):
    import keyaudit,assess10
    notes,tempo,ppq=keyaudit.decode(assess10.encode(p))
    if ppq!=960:
        raise ValueError('Expected native timebase')
    time=keyaudit.clock(tempo)
    right=[(a,b) for a,b,m,h in notes if h==2]
    sweeps=[]
    active=[]
    for r in p['voicelines']:
        if 'bar25' not in r:
            continue
        i=r['slot']
        e=p['structure'][i]
        row=r['bar25']
        a=round(e['t']*ppq)
        b=round((e['t']+e['d'])*ppq)
        last=prior(row['meter'],a-round(e['beat']*ppq),right,time)
        if any(row[k]!=v for k,v in estimate(row['meter'],last,request).items()):
            raise ValueError('Prior upper bar changed in final realization')
        if row['applied']:
            active.append(i)
        if 'sweep' in row:
            observed=sorted([u,m] for u,v,m,h in notes if h==2 and a<=u<b)
            if observed!=row['sweep']['attacks']:
                raise ValueError('Upper rhythm did not reach the keys')
            sweeps.append(i)
    return dict(source=request,applied=active,sweeps=sweeps)
