from contextlib import contextmanager, nullcontext
from functools import wraps
from collections import Counter
from . import policy

from contextvars import ContextVar
from . import notes as old
_current=ContextVar("arrival", default=None)

def carried(p,i,events):
    """Additional plain common tones on a multi-note pickup only."""
    from r122 import speak122
    from r083 import intent83
    from r034 import commit34
    from keyaudit import clock
    state=speak122._request.get()
    if not state or i<2 or not p.kb.cad:return
    e=p.env
    if e.organ or not e.guarded or i+1>=len(e.sl):return
    s,z,y=e.sl[i-1:i+2]
    sig=e.tag.get('time_signature')
    if not sig or not e.sl[0].beat or z.beat or not s.beat:return
    n,d=sig
    bar=n*4/d
    if abs(s.beat+s.d-bar)>1e-6 or abs(z.t+e.sl[0].beat-bar)>1e-6:return
    if state['keep'] is not None and y.event>=state['keep']:return
    if (s.event==z.event or s.b!=z.b or s.role!=z.role or s.role not in ('_','53','6')
            or e.path[i-1]!=e.path[i] or len(set(e.path[i]))!=3):return
    if any(h=='R' and p.kb.sec(a-p.a)<.100 for a,u,m,h,k,f in events):return
    grip=sorted(e.path[i])
    live=[r for r in p.held if r['hand']=='R' and r['a']<p.a<r['u']]
    if not 2<=len(live)<=3 or not {r['m'] for r in live}<=set(grip):return
    if len(set(r['m'] for r in live))!=len(live):return
    def reserved(j):
        slot=e.sl[j]
        r=p.log[j]
        return (slot.cycle!=z.cycle or slot.part or j in state['fixed'] or
                j in p.kb.cad.starts or j in p.kb.cad.land or intent83.prior(j) or
                e.score[slot.event]['multi'] or e.enter[j] or e.leave[j] or e.carry[j] or
                getattr(slot,'to_end',False) or getattr(slot,'hemi',0) or
                r.get('prior') or r.get('simplified') or r.get('action')!='base' or
                any(k in r for k in ('inside107','flow54','open_passage','clausula09','grip04',
                                      'dance119','touch119','return70','speaking')))
    if reserved(i) or reserved(i-1):return
    scale=960*1e6
    at=clock(p.tempo15)
    start=round(960*s.t)
    seconds=(at(p.a)-at(start))/scale
    compound=n>3 and n%3==0 and d==8
    pulse=(3 if compound else 1)*4/d
    gap=max(.065,min(.115,.18*seconds))
    end=p.a-round((p.a-start)*gap/seconds)
    if end<=start:return
    fixed=commit34.promises(p.log)
    for r in live:
        a,u,m,j=r['a'],r['u'],r['m'],r['i']
        if j==i-1 and len(live)==3:continue
        if j<0 or j>=i or r['kind'] not in ('place','spread'):continue
        if any(reserved(k) or m not in e.path[k] or m%12 not in e.sl[k].pcs for k in range(j,i+1)):continue
        if fixed.get((a,m),0)>end or m in e.carry[i+1] or any(w==m for t,v,w,*_ in events):continue
        if (at(end)-at(a))/scale<.15 or p.kb.sec(u-p.a)<.12:continue
        top=int(m==grip[-1])
        late=max(0,(a-start)/(p.a-start))
        fast=max(0,1-seconds)
        feats=[1,s.d,s.d/pulse,int(compound),int(n==3),seconds,gap,late,
               (m-s.b)/12,int((m-s.b)%12 in (3,4)),int(m%12==s.b%12),top,int(m==grip[0]),
               int(r['kind']=='spread'),int(m in e.path[i+1]),abs(y.b-z.b)/12,z.d/pulse,state['level'],
               top*fast,late*fast,p.kb.sec(u-p.a),late*s.d/pulse,top*z.d/pulse]
        yield dict(rank=grip.index(m),m=m,end=end,edge=p.a,at=a,x=list(map(float,feats)),
                   extra='through' if j<i-1 else 'pair')


def options(p,i,events):
    for row in (*old.options(p,i,events),*carried(p,i,events)):
        yield dict(row,slot=i)


def next_support(p,i,events,base):
    """Hold one endpoint of a corresponding plain support to its plan."""
    from r122 import speak122
    from r083 import intent83
    import grips04
    state=speak122._request.get()
    e=p.env
    if (not state or i in state['fixed'] or intent83.prior(i) or e.sl[i].part or
        e.score[e.sl[i].event]['multi'] or p.log[-1].get('prior') or
        i>=len(base['structure']) or list(e.path[i])!=list(base['structure'][i]['voicing'])):
        return events
    original=[r for r in base['actions'] if r['i']==i and r['hand']=='R']
    if sorted((r['m'],r['kind']) for r in original)!=sorted((m,k) for a,b,m,h,k,f in events if h=='R'):
        return events
    trial=list(events)
    changed=0
    for j,(a,b,m,h,k,f) in enumerate(events):
        if h!='R' or k not in ('spread','place') or m in e.carry[i]|e.enter[i]|e.leave[i]:continue
        keys=[r for r in original if r['m']==m and r['kind']==k]
        if len(keys)!=1 or m not in e.path[i]:continue
        x,y=[round(keys[0][name]*960) for name in ('on','end')]
        if not p.a<=x<y<=p.b or (a==x)==(b==y):continue
        if max(p.kb.sec(abs(t)) for t in (x-a,y-b))>.125:continue
        if p.kb.sec(y-x)<.070:continue
        changed+=1
        trial[j]=(x,y,m,h,k,f)
    if changed==1 and grips04.feasible(p,i,trial):return trial
    return events


@policy.dispatch
def prepare(p,i,events):
    state=_current.get()
    if state is None:return events
    selected=state.get('pick')
    if selected is None:
        opts=list(options(p,i,events))
        if opts:state['offers']=opts
        return events
    if i==selected['slot']+1 and getattr(p,'practiceLanding',None)==selected and state['reserve']:
        trial=next_support(p,i,events,state['base'])
        if trial is not events:state['reserved']=True
        return trial
    if i!=selected['slot'] or selected not in options(p,i,events):return events
    from keyaudit import clock
    import grips04
    note=next(r for r in p.held if r['m']==selected['m'] and r['a']==selected['at'])
    saved=note.copy()
    trial=[*events,(p.a,saved['u'],note['m'],'R','place',True)]
    ok=False
    try:
        note.update(through=p.env.sl[i-1].event,u=selected['end'],off=clock(p.tempo15)(selected['end']))
        ok=grips04.feasible(p,i,trial)
        if ok:p.practiceLanding=selected
    finally:
        if not ok:
            note.clear()
            note.update(saved)
    return trial if ok else events


@contextmanager
def stage(plan):
    token=_current.set(plan)
    try:yield
    finally:_current.reset(token)


def first(read,args,kw):
    record={}
    with stage(record):base=read(*args,**kw)
    return base,record.get('offers',[])


def second(read,args,kw,base,pick,reserve=True):
    import voice15
    state=dict(base=base,pick=pick,reserve=reserve)
    try:
        with stage(state),policy.constrain(base):
            trial=read(*args,**kw)
        if old.stable(base,trial,pick):return trial,'reserved' if state.get('reserved') else 'ordinary'
    except (ValueError,voice15.Blocked,AssertionError):
        return base,'refused'
    return base,'unchanged'
