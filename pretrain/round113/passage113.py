"""A formal invitation to the existing measured division player."""
from contextvars import ContextVar
from functools import wraps
from math import isfinite
import numpy as np
import inflect13
import keyaudit
from r110 import prefix110
from r106 import form106
from r083 import intent83
from . import activity112,span112

_request=ContextVar('passage113',default=None)

def invite(read):
    @wraps(read)
    def call(*args,**kw):
        req=None
        if prefix110._context.get() is not None and kw.get('ending') is None:
            f=kw.get('florid',1)
            if type(f)in (int,float)and isfinite(f)and .5<=f<=1:
                req=(float(f),kw.get('continuation')or {})
        token=_request.set(req)
        try:return read(*args,**kw)
        finally:_request.reset(token)
    return call

def shape(e):
    # Use the same metrical identity as the completed-statement memory.
    return dict(time_signature=e.tag['time_signature'],meter=e.meter,length=e.score[-1]['on']+e.score[-1]['d'],
        bass=[(x['b'],x['on'],x['d'],None)for x in e.score],
        structure=[dict(event=s.event,local=s.local,part=s.part,role=s.role,
                        d=s.d,pcs=s.pcs,b=s.b)for s in e.sl],plans=range(e.cycles))

def options(p):
    req=_request.get()
    if not req:return {}
    f,continuation=req
    e=p.env
    sig=e.tag.get('time_signature')
    if not prefix110.size(sig)or len(e.score)<4:return {}
    t=shape(e)
    pairs=form106.statements(t,continuation.get('keep'))
    if not pairs:return {}
    seq=form106.words(t)
    t['cadential']=dict(cadences=list(p.kb.cad.land.values()))
    state=form106.past(continuation)
    out={}
    # The roll draw belongs to each statement. Never take its place or the elision.
    for n,(a,b)in enumerate(pairs):
        seed=[e.seed,10603,n]if n else[e.seed,540054]
        u=np.random.default_rng(seed).random()
        if not .40<=u<.40+.29*f or b-a<4:continue
        past=state.get('past',[])if state.get('score')==form106.identity(t,a,b,seq)else[]
        if not n and past and past[-1][2]>=330 and u>.47:continue
        cuts=form106.bounds(t,a,b,seq)
        available=[]
        for first,end in zip(cuts,cuts[1:]):
            # A medial close can release the figure before the return of the head.
            # The actual arrival and terminal bass are always the cadence player's.
            stop=end-1 if end==b or any(e.sl[r].event==end-1 for r in p.kb.cad.land)else end
            if stop-first<2 or form106.at(t,stop)-form106.at(t,first)<1.5*form106.ticks(e.meter):continue
            if len({x['b']for x in e.score[first:stop]})<2:continue
            available.append((first,stop))
        if not available:continue
        rng=np.random.default_rng([e.seed,11301,n])
        first,stop=available[int(rng.integers(len(available)))]
        # A longer statement may slip into a different figure after a local arrival.
        falls=[e.sl[i].event for i,r in p.kb.cad.land.items()
              if first+3<=e.sl[i].event<stop-1 and r['kind']in ('half','phrygian','authentic')]
        if falls and rng.random()<.63:stop=falls[0]
        out[n]=(a,b,first,stop)
    return out

def bass(score,j,period,unit,compound):
    s=score[j]
    return span112.lower(period,compound,(round(s['on']*960)%(period*unit))/unit,
        round(s['d']*960)/unit,s['b']-score[j-1]['b'] if j else None,
        score[j+1]['b']-s['b'] if j+1<len(score)else None)

def forecast(p,j):
    sig=p.env.tag['time_signature']
    period,w=prefix110.size(sig)
    score=p.env.score
    def lower(k):return bass(score,k,period,w,sig[0]in (6,9,12))
    start=max(0,j-4)
    lo=round(score[start]['on']*960)
    notes=[(n['a'],n['u'],n['m'],None)for n in p.kb.notes
          if n['hand']=='R'and n['a']<p.a and n['u']>lo]
    time=keyaudit.clock(p.tempo15)
    hist=[]
    for k in range(start,j):
        x=round(score[k]['on']*960)
        end=round(score[k+1]['on']*960)
        # A compact spread registers as one attack, as in the pulse reader.
        grouping=.060*(end-x)*960000000/(time(end)-time(x))
        hist.append((lower(k),span112.upper(notes,x,end,w,grouping)))
    return lower(j),hist

def chance(base,hist):
    return activity112.probability(base,hist)

def mark(p,i):
    if not _request.get():return
    if not hasattr(p,'windows113'):p.windows113=options(p)
    if not p.windows113:return
    e=p.env;s=e.sl[i];j=s.event
    area=p.windows113.get(s.cycle)
    if not area:return
    a,b,first,stop=area
    if (not first<=j<stop or i+1>=len(e.sl) or i in p.kb.cad.starts or i in p.kb.cad.land
            or s.part or e.score[j]['multi'] or e.carry[i] or s.role not in ('_','6','53')
            or p.kb.sec(p.b-p.a)<.58 or i in p.block_scale or intent83.prior(i)
            or getattr(s,'sixth19',None) or i in p.meter_mask or i in p.hide_rhythm):return
    base,hist=forecast(p,j)
    prob=chance(base,hist)
    f,_=_request.get()
    prev=next((r for r in reversed(p.log[:-1])if r.get('slot')==i-1),{})
    follows=prev.get('passage113')and prev.get('type')=='diminution' and prev.get('rank')is not None
    recent=prev['rank'] if follows else None
    start=j==first or (j<=first+2 and not any(v.get('passage113')for v in p.log[:-1]))
    gain=f*(.22+.74*prob+.16*start+.08*bool(follows))
    row=dict(first=first,stop=stop,p=round(prob,6),input=[y[0]for _,y in hist],rank=recent,
             opening=start,gain=round(gain,6),target=prev['keys'][-1]if follows else None)
    p.log[-1]['passage113']=row
    return row

def space_for_hand(p,i,line,probe):
    if (probe or i in p.omit or i in p.deny15 or p.hold_bass_run(i)
        or getattr(p.env.sl[i],'hemi',0) or not _request.get()):return False
    r=mark(p,i)
    if not r or not line:return False
    if np.random.default_rng([p.seed,11302,i]).random()<.25+r['gain']:
        r['room']=True
        return True
    return False

def entry(p,i,z,scale):
    r=p.log[-1].get('passage113')
    if r:z[0]+=r['gain']*(2.1 if scale else 1.4)
    return z

def space(p,value):
    r=p.log[-1].get('passage113')
    return value if not r else value+(1.-value)*min(.98,r['gain'])

def length(c):
    return inflect13.run(tuple(c['source']['steps']))

def divide(p,z,cands):
    r=p.log[-1].get('passage113')
    if r and any(length(c)>=3 for c in cands):
        z[1]+=3.45*r['gain']
    return z

def line(p,values,cands):
    r=p.log[-1].get('passage113')
    if not r:return values
    # At a resolution give the next gesture a running start. The pulse
    # determines the scale, and the stored realization supplies the notes.
    pace=min(.55,max(.27,.60*p.kb.mpb/1e6))
    def wait(t):
        return min(1.8,max(0.,t/pace-.87))
    for k,c in enumerate(cands):
        n=length(c)
        if n<3 or values[k]<-1e5:continue
        f=c['rank']==r['rank']
        # Preserve the moving part and reward real steps into a promised key.
        bound=c['bind']and 0<abs(c['keys'][-1]-c['keys'][-2])<=2
        head=wait(c['on'][1])
        tail=wait(c['span']-c['on'][-1-int(c['bind'])])
        lag=max(wait(b-a)for a,b in zip(c['on'],c['on'][1:]))
        goal=r['target']
        near=goal is not None and abs(goal-c['m'])<=2
        through=1.55*f+1.85*near+1.15*(goal==c['m'])+1.63*bound
        length_bonus=.51*(n>=4)+.34*(n>=5)
        space=(2.35 if goal is not None else .80)*head+1.38*tail+.84*lag
        gain=2.1+length_bonus+through-space
        values[k]+=r['gain']*gain
    return values
