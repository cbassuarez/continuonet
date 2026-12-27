"""Reserve a long sounding grip, then test selective re-attacks before committing any key."""
from contextvars import ContextVar
from functools import wraps
from math import isfinite
from random import Random

import grips04
from keybed import MS
from r034 import commit34
from r054 import flow54
from r083 import intent83
from r106 import section106
from r110 import prefix110
from r117 import renew117

_request=ContextVar('speak122',default=None)

def invite(read):
    @wraps(read)
    def call(*args,**kw):
        amount=kw.get('florid',1)
        state=None
        if (prefix110._context.get()is not None and kw.get('ending')is None
            and kw.get('instrument','harpsichord')=='harpsichord'
            and type(amount)in (int,float)and isfinite(amount)and 0<amount<=1):
            state=dict(level=float(amount),fixed=frozenset())
        token=_request.set(state)
        try:return read(*args,**kw)
        finally:_request.reset(token)
    return call

def respect(allocation):
    state=_request.get()
    if state is not None:state['fixed']=frozenset(allocation['fixed'])

def window(p,i,probe):
    state=_request.get()
    if not state or probe or i in state['fixed']:return
    e=p.env;s=e.sl[i]
    if (i+1>=len(e.sl)or not e.guarded or e.organ or i in p.deny15 or intent83.prior(i)
        or p.hold_bass_run(i) or p.forced.get(i) or getattr(s,'hemi',0)
        or getattr(s,'sixth19',None) or getattr(s,'terminal',False) or e.carry[i]
        or getattr(s,'to_end',False) or i in p.meter_mask or i in p.hide_rhythm
        or s.d<2 or not e.tag.get('time_signature') or s.part or e.score[s.event]['multi']
        or s.role not in ('_','53','6','63','64') or getattr(s,'arrival',None)=='phrygian'):
        return
    pedal=any(0<=j<len(e.sl)and e.sl[j].b==s.b and e.sl[j].cycle==s.cycle for j in (i-1,i+1))
    if p.kb.sec(p.b-p.a)<(1.24 if pedal else 2.10):return
    if not pedal and s.d<max(3,e.meter):return
    if not pedal and i in p.kb.cad.land:return
    if i in p.kb.cad.starts and getattr(s,'approach',None)!='half'and s.d<2*e.meter:return
    flow,_=flow54.intent.get()
    if flow:
        section=section106.locate(flow,s.event)
        if section and section['event']<=s.event<section['event']+section['count']:return
    # An invited, moving division may cross a long written value.
    if not pedal and i not in p.omit and p.log[-1].get('passage113'):return
    return min(.25,state['level'])if i in p.omit else state['level']

def before(p,i,events):
    if getattr(p,'window122',None) is not None:
        chosen=renew(p,i,events,p.window122)
        if chosen is not None:return chosen
    return renew117.renew(p,i,events)

def rhythm(p,i,amount,earliest,rng,remaining):
    """Small groups of rolled or separated plucks against the written pulse."""
    kb=p.kb
    n,d=p.env.tag['time_signature']
    pulse=(12 if n>=6 and n%3==0 else 4)*960//d
    while kb.sec(pulse)>1.46:pulse//=2
    while kb.sec(pulse)<.42:pulse*=2
    grain=max(1,pulse//(3 if n>=6 and n%3==0 else 4 if kb.sec(pulse)>.76 else 2))
    sl=p.env.sl[i]
    at=p.a-round(sl.beat*960)%pulse
    # Time for the chord to settle. A grip carried from an earlier event
    # may already have lost its attack when this bass note sounds.
    wait=min(earliest,kb.sec(p.b-p.a)*(.58-.34*amount))
    lo=p.a+kb.ticks(max(.18,wait))
    t=at+max(1,(lo-at+grain-1)//grain)*grain
    # A quick return can be followed by a held one. Do not lock a long
    # note into the same subdivision as soon as the control reaches florid.
    previous=None
    while t<p.b-kb.ticks(.32):
        yield t
        if rng.random()<max(0.,(amount-.20)*.77):
            # Reinforce one part of the grip just after another. A second
            # key is allowed only if the same hand can leave its anchor.
            after=t+kb.ticks(rng.choice((0.,rng.uniform(.036,.076),rng.uniform(.095,.18))))
            if after<p.b-kb.ticks(.29):yield after
        # Use the ternary subdivision inside compound pulses, and choose
        # wider gaps when the instrument still has time to ring.
        space=.56+2.64*(1-amount)**2.5
        hops=range(1,max(4,round(1.65*space/kb.sec(grain)))+1)
        def mass(n):
            duration=kb.sec(n*grain)
            if duration<max(.38,.50*space) or duration>1.90*space:return 0.
            pulse_weight=1.55 if (t+n*grain-at)%pulse==0 else 1.
            return pulse_weight*(.22 if n==previous else 1.)/(1+4*(duration/space-1)**2)
        choices=[mass(n) for n in hops]
        hop=rng.choices(hops,choices)[0] if any(choices) else max(1,round(space/kb.sec(grain)))
        # Listen again after the fingers were chosen. A return low on the
        # keyboard can carry a longer rest than the very same gesture high up.
        # Leave at least a short separation even if no fresh key was possible.
        limit=max(.56,remaining(t)-.09)
        while hop>1 and kb.sec(hop*grain)>limit and kb.sec((hop-1)*grain)>=.4:hop-=1
        previous=hop
        t+=hop*grain


def plan(p,i,events,amount):
    kb=p.kb
    e=p.env
    s=e.sl[i]
    row=p.log[-1]
    if (e.organ or row.get('simplified') or row.get('action')!='base' or
        getattr(s,'arrival',None)=='phrygian' or e.carry[i] or s.d<=0):
        return
    if i in kb.cad.starts and getattr(s,'approach',None)!='half' and s.d<2*e.meter:return
    prior=row.get('prior')
    protected=e.carry[i]|e.leave[i]|(set() if prior is None else {prior[1]})
    fixed=commit34.promises(p.log)
    ranks=set(e.path[i])
    held={n['m']:n for n in p.held if n['u']>p.a}
    contacts={m:(n['a'],n['u'],n['onset'],None) for m,n in held.items() if m in ranks}
    for j,(a,b,m,h,g,_) in enumerate(events):
        if h!='R':continue
        if m not in ranks or m in contacts or g not in ('place','resolution','spread','division'):return
        contacts[m]=(a,b,kb.abs(a),j)
    if len(contacts)<2:return
    # Do not lift a tied key, the end of a contrapuntal obligation, or a
    # non-chord tone. A voice arriving on a required key first has to speak.
    free=[m for m in sorted(contacts) if m not in protected and m%12 in s.pcs
          and m in renew117.levels() and fixed.get((contacts[m][0],m),0)<=p.a]
    if not free:return
    life=renew117.levels()
    rng=Random(f'grip/{e.seed}/{i}')
    clock=Random(f'speak/{e.seed}/{i}')
    recent=[n['m'] for n in kb.notes[-12:] if n['hand']=='R'][-2:]
    latest={m:contacts[m][2] for m in free}
    # The calibration comes from the measured harpsichord samples. Each
    # rank's elapsed time starts at the real onset, even across a bass change.
    left=min(life[m]*.001-(kb.abs(p.a)-latest[m])/(1000*MS) for m in free)
    keep=[]
    stop=p.b-kb.ticks(.30)
    if i in kb.cad.starts and s.d>=2*e.meter:stop-=kb.ticks(.94)
    def remaining(tick):
        return max(min(kb.sec(b-tick),life[m]/1000-(kb.abs(tick)-latest.get(m,on))/(1000*MS))
                   for m,(_,b,on,_) in contacts.items() if m in life)
    for tick in rhythm(p,i,amount,left*(.96-.49*amount),clock,remaining):
        if tick>=stop:break
        chance=[]
        for m in free:
            a,b,on,j=contacts[m]
            age=(kb.abs(tick)-latest[m])/MS
            if m in e.enter[i] and kb.sec(tick-p.a)<.52:continue
            if age<max(485,life[m]*(.50-.29*amount)) or kb.sec(b-tick)<.22:continue
            if kb.sec(tick-p.a)<.18 and m in held:continue
            weight=age/life[m]*(1.11 if m%12==s.degrees.get(3) else 1.)
            if recent and m==recent[-1]:weight*=.15
            if len(recent)>1 and m==recent[-2]:weight*=.68
            # Discourage another circuit of the same broken chord.
            if len(recent)>=5 and recent[-2:]==recent[-5:-3] and recent[-3]==m:weight*=.15
            chance.append((m,weight*rng.uniform(.53,1.54)))
        if not chance:continue
        m=max(chance,key=lambda x:x[1])[0]
        if keep and m==keep[-1][1] and kb.sec(tick-keep[-1][0])<1.25:continue
        # Require another finger still sounding when the plucking finger lifts.
        gap=kb.ticks(rng.uniform(.076,.140))
        if not any(n!=m and a<=tick-gap and b>tick and
                   latest.get(n,on)<=kb.abs(tick-gap) for n,(a,b,on,_) in contacts.items()):continue
        keep.append((tick,m,gap))
        recent=(recent+[m])[-5:]
        latest[m]=kb.abs(tick)
    if not keep:return
    return contacts,held,keep


def renew(p,i,events,amount):
    proposal=plan(p,i,events,amount)
    if not proposal:return
    contacts,held,keep=proposal
    kb=p.kb
    for gestures in (keep,keep[::2],keep[:1]):
        trial=events.copy()
        saved=[]
        success=False
        try:
            at={m:t[3] for m,t in contacts.items()}
            for tick,m,gap in gestures:
                j=at[m]
                if j is None:
                    n=held[m]
                    saved.append((n,n.copy()))
                    n.update(u=tick-gap,off=kb.abs(tick-gap))
                else:
                    trial[j]=(trial[j][0],tick-gap,*trial[j][2:])
                at[m]=len(trial)
                trial.append((tick,contacts[m][1],m,'R','place',True))
            if grips04.feasible(p,i,trial):
                p.log[-1]['speaking']=dict(level=amount,contacts=[(t,m)for t,m,_ in gestures],
                    lifts=[(t-gap,m)for t,m,gap in gestures])
                success=True
                return trial
        finally:
            if not success:
                for n,state in saved:n.update(state)
        if len(gestures)==1:break


def reconsider(env,denied,early,closing):
    """Keep a remote long grip eligible while a new cadence tries a later lift.

    The native retry can clear the three preceding hosts before replacing an
    infeasible cadential octave. Reconsider only the farthest independent
    long note on that new voicing, through its first release adjustment.
    The original sets and the full fingering checks are left in place.
    """
    state=_request.get()
    if not state or env.organ or not closing:return denied,early
    restore=set()
    for j in closing:
        i=j-3
        if i<0 or i in state['fixed'] or i not in denied or j in denied or j-1 in denied or j-1 in early:continue
        s=env.sl[i]
        if (s.d>env.meter and s.d>=4 and s.text in ('_','53','6','63')
            and not s.part and not env.score[s.event]['multi'] and
            not (env.enter[i] or env.leave[i] or env.carry[i])):
            restore.add(i)
    return set(denied)-restore,set(early)-restore
