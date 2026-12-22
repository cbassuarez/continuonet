"""Historical line priors from separately encoded voices. Pure Python, no training files at runtime."""
from functools import lru_cache
from pathlib import Path
import json
import math

KINDS=('plain','inside','landing')
RADIUS=13
@lru_cache(None)
def model():
    return json.loads((Path(__file__).resolve().parent/'models'/'period_lines.json').read_text())

def _d(x):
    return max(-RADIUS,min(RADIUS,int(x)))
def _step(x):
    if x==0:return '0'
    return ('+' if x>0 else '-')+('s'if abs(x)<3 else 't'if abs(x)<5 else 'l')
def _phase_intervals(history,route):
    pitches=list(history[-4:])
    past=[_d(v-u)for u,v in zip(pitches,pitches[1:])]
    for j,v in enumerate(route):
        if pitches:
            y=_d(v-pitches[-1])
            yield ('b' if not j else 'i'),tuple(past[-3:]),y
            past.append(y)
        pitches.append(v)

def _keys(phase,hist,order):
    yield phase
    for length in range(1,min(len(hist),order)+1):
        yield phase+','.join(map(str,hist[-length:]))

def _distribution(tables,keys,shrink,n):
    d=[1./n]*n
    for key in keys:
        row=tables.get(key)
        if row is None:continue
        z=sum(row)+shrink
        d=[(q+shrink*p)/z for p,q in zip(d,row)]
    return d

@lru_cache(32768)
def _pitch(phase,hist):
    m=model()
    return tuple(math.log(p) for p in _distribution(m['pitch'],_keys(phase,hist,m['order']),m['pitch_shrink'],2*RADIUS+1))

def logp(history, route, *, bass=None, next_bass=None, role=None):
    """Mean natural log probability of the interval path in this figure.

    history contains the performed lead of just the previous figure. Include
    a sustained first pitch in route, even when no new strike is needed. A
    lone first note with no predecessor supplies no interval and scores 0.
    The melodic prior is relative. Bass context enters the activity and
    rhythm estimates in propose. No figure labels are inferred from a chord.
    """
    ll=0.;n=0
    for phase,past,y in _phase_intervals(history,route):
        ll+=_pitch(phase,past)[y+RADIUS];n+=1
    return ll/max(n,1)

def _context(history,start,bass,next_bass,relative_duration):
    v='x'
    # 0 octave, 3 third, 5 fifth group, 6 sixth, 7 seventh. Other
    # dissonances are segregated instead of guessed from the figure.
    if bass is not None:
        v={0:'0',3:'3',4:'3',7:'5',8:'6',9:'6',10:'7',11:'7'}.get((start-bass)%12,'d')
    b='?' if bass is None or next_bass is None else _step(next_bass-bass)
    t='?' if relative_duration is None else 'a' if relative_duration<.74 else 'c' if relative_duration>1.34 else 'b'
    if history:
        steps=[v-u for u,v in zip(history,history[1:])if u!=v]
        o=str(min(len(steps),2))
        r=_step(start-history[-1])
        a=_step(steps[-1])if steps else '0'
    else:o=r=a='?'
    return v,b,t,o,r,a

def _activity_keys(ctx,recent=True):
    v,b,t,o,r,a=ctx
    yield '*'
    if v!='x':yield 'v'+v
    if b!='?':yield 'b'+b
    if t!='?':
        yield 't'+t
        yield 'tv'+t+v
        yield 'tvb'+t+v+b
    if recent and o!='?':
        yield 'vo'+v+o
        yield 'to'+t+o
        yield 'tov'+t+o+v
        yield 'tor'+t+o+r
        yield 'torv'+t+o+r+v
        yield 'torva'+t+o+r+v+a
        yield 'torvab'+t+o+r+v+a+b

def _pulse(y):
    return max(1,min(11,round(12*y)))-1

@lru_cache(2048)
def _activity(ctx):
    m=model()
    return tuple(_distribution(m['activity'],_activity_keys(ctx,m['recent']),m['rate_shrink'],3))
@lru_cache(2048)
def _rhythm(ctx):
    m=model()
    return tuple(_distribution(m['rhythm'],_activity_keys(ctx,m['pulse_recent']),m['pulse_shrink'],11))

def activity(history,start,*,bass=None,next_bass=None,role=None,relative_duration=None):
    """Prior mass before the next chord, timing budget and hand filter the choices."""
    return dict(zip(KINDS,_activity(_context(history,start,bass,next_bass,relative_duration))))

def _map_notes(start,steps,offsets,scale):
    if not scale:return tuple(start+x for x in offsets)
    if len(scale)!=7 or start%12 not in scale:
        pts=tuple(start+x for x in offsets)
        if any(p%12 not in scale for p in pts[1:]):return ()
        return pts
    j=scale.index(start%12);origin=start-start%12
    return tuple(origin+12*((s+j)//len(scale))+scale[(s+j)%len(scale)] for s in steps)

def _fits(ps,times,seconds,release):
    # This is only a coarse filter. The player's real key-reset, live
    # support fingers and figure coverage checks retain final authority.
    if not ps or min(ps)<0 or max(ps)>127:return False
    last={}
    for p,t in zip(ps,times):
        if p in last and (t-last[p])*seconds<.146-1.e-8:return False
        last[p]=t
    if (release-times[-1])*seconds<.054-1.e-8 and times[-1]<1:return False
    return True

@lru_cache(256)
def _available(start,scale,goals):
    rows=[]
    for j,(kind,steps,offsets,times,stop,count,mass,firstgap) in enumerate(model()['templates']):
        if kind=='landing'and not goals:continue
        ps=_map_notes(start,steps,offsets,scale)
        if not ps or (kind=='landing' and ps[-1]not in goals):continue
        if any(not 0<abs(a-b)<=7 for a,b in zip(ps,ps[1:])):continue
        rows.append((j,ps))
    return rows

def propose(history,start,destinations,*,seconds,limit=8,bass=None,next_bass=None,
            role=None,scale_pcs=None,relative_duration=None,admissible=None):
    """Return concrete paths from a written voice, plus a single plain answer.

    Relative onset 1.0 reserves the final note for the NEXT figure. Exclude
    it from current playback and from logp. release is the written last
    off fraction of the current part. No adjacent repeated strikes are
    proposed. With a seven-note scale the observed diatonic steps transfer
    to that collection. Otherwise use the observed semitone offsets and
    restrict pitches to the supplied collection. mass sums to 1 over the
    returned shortlist, including the option to remain still. Musical priors
    and a sounding-history model must choose the way through the shortlist.
    Optional admissible(q) is a read-only test for motion candidates,
    evaluated once at most for each template considered. It receives kind,
    pitches, times, release, template, support and logp before final mass.
    The plain answer is always available. With limit >= 3 the first eligible
    interior and landing shapes each get a place whenever both are possible.
    """
    if limit<1:return []
    if not math.isfinite(seconds)or seconds<=0:raise ValueError('Positive duration required')
    scale=tuple(sorted({int(p)%12 for p in scale_pcs}))if scale_pcs is not None else ()
    goals=tuple(sorted(set(map(int,destinations))))if destinations is not None else ()
    start=int(start);history=tuple(map(int,history))
    ctx=_context(history,start,bass,next_bass,relative_duration)
    prior=dict(zip(KINDS,_activity(ctx)));pulses=_rhythm(ctx)
    plain=dict(kind='plain',pitches=[start],times=[0.],release=1.,logp=logp(history,[start]),mass=prior['plain'])
    if limit==1 or seconds<.115:plain['mass']=1.;return [plain]
    m=model();avail=_available(start,scale,goals)
    pools={'inside':[],'landing':[]};unique=set();likelihood={}
    for j,ps in avail:
        kind,_,_,times,stop,count,freq,firstgap=m['templates'][j]
        if firstgap*seconds<.062:continue
        if bass is not None and min(ps[:-1] if kind=='landing' else ps)<=bass:continue
        if kind=='landing'and next_bass is not None and ps[-1]<=next_bass:continue
        if not _fits(ps,times,seconds,stop):continue
        key=ps,tuple(times),stop
        if key in unique:continue
        unique.add(key)
        route=ps[:-1] if kind=='landing'else ps
        if route not in likelihood:likelihood[route]=logp(history,route)
        ll=likelihood[route]
        pulse=_pulse(times[1]);relative=max(.25,min(4.,pulses[pulse]/m['pulse_base'][pulse]))
        weight=freq*math.sqrt(relative)*math.exp(.5*ll)
        pools[kind].append((weight,dict(kind=kind,pitches=list(ps),times=times[:],release=stop,
                                  logp=ll,template=j,support=count)))
    # First preserve alternatives for a return inside the figure and a
    # continuation to an actual available next key. Multiple variants do
    # not themselves justify more ornamentation.
    candidates=[]
    for kind,rows in pools.items():
        z=sum(w for w,q in rows)
        if z:
            for w,q in rows:candidates.append((prior[kind]*w/z,w,q))
    candidates.sort(key=lambda r:-r[0])
    chosen=[];checked={}
    def allowed(row):
        if admissible is None:return True
        q=row[2];j=q['template']
        if j not in checked:checked[j]=bool(admissible(q))
        return checked[j]
    def reserve(match):
        if len(chosen)<limit-1:
            row=next((r for r in candidates if match(r[2])and r not in chosen and allowed(r)),None)
            if row:chosen.append(row)
    reserve(lambda q:True)
    if limit>=3:
        for k in ('landing','inside'):
            if not any(row[2]['kind']==k for row in chosen):reserve(lambda q:q['kind']==k)
    if limit>=5:
        reserve(lambda q:q['kind']=='inside'and q['pitches'][-1]==start)
        reserve(lambda q:len(q['pitches'])>=4 and all(abs(x-y)<=2 for x,y in zip(q['pitches'],q['pitches'][1:])))
    for r in candidates:
        if len(chosen)>=limit-1:break
        if r not in chosen and allowed(r):chosen.append(r)
    if not chosen and candidates and admissible is not None:
        plain['mass']=1.
        return [plain]
    result=[plain]
    for k in ('inside','landing'):
        rows=[r for r in chosen if r[-1]['kind']==k]
        if not rows:
            plain['mass']+=prior[k];continue
        z=sum(w for _,w,_ in rows)
        for _,w,q in rows:q['mass']=prior[k]*w/z;result.append(q)
    return sorted(result,key=lambda q:-q['mass'])
