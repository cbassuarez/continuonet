"""A returned bass informs one free choice. Read the past from keys, never a future voicing."""
from contextvars import ContextVar
from functools import lru_cache,wraps
from pathlib import Path
import json
import meter12
from r025.returns import echo25
from r031 import commit31

Q=960
BAR=3*Q
_state=ContextVar('heard70',default=((),(),frozenset()))

@lru_cache(None)
def weights():
    spec=json.loads(Path(__file__).with_name('phrase70.json').read_bytes())
    return spec['scale'],tuple(spec['weights'])

def prefix(after):
    """Recover up to sixteen fully observed bass events from the existing checked hand."""
    from r029 import join29
    from r030 import measured30
    body=join29.state_of(after)
    if not body:return (),(),frozenset()
    phys=body['physical']
    end=phys['cut']
    down=frozenset((r['tick']-end,r['pitch'])for r in phys['rows']if r['track']==0)
    edge=0
    events=[]
    for r in reversed(measured30.checked(body)):
        if not r:break
        w=r['written']
        start=edge-round(w[6]*Q)
        if w[0]!='3/4' or w[6]<=0 or start%BAR!=round(w[7]*Q) or (start,w[2])not in down:break
        events.append((start,edge,w[2]))
        edge=start
    keys=tuple((r['tick']-end,r['end']-end)for r in phys['rows']
               if r['track']==2 and r['end']>end+edge and r['tick']<end)
    return tuple(reversed(events)),keys,down

def bearing(read):
    @wraps(read)
    def call(*args,continuation=None,**kw):
        after=continuation.get('after')if type(continuation)is dict else None
        token=_state.set(prefix(after))
        try:return read(*args,continuation=continuation,**kw)
        finally:_state.reset(token)
    return call

def phrase(bass,t):
    """Two complete measures, normalized to the first written pitch."""
    group=[(x-t,y-x,m)for x,y,m in bass if t<=x<t+2*BAR]
    if not group or group[0][0] or sum(d for x,d,m in group)!=2*BAR:return None
    root=group[0][2]
    if not any(m!=root for x,d,m in group):return None
    return tuple((x,d,m-root)for x,d,m in group),root

def returning(bass,now):
    if now%Q:return
    t=now-now%BAR
    target=phrase(bass,t)
    if not target or t-4*BAR<bass[0][0]:return
    for k in range(t-4*BAR,bass[0][0]-1,-BAR):
        p=phrase(bass,k)
        if p and p[0]==target[0]:
            return k,t,p[1]==target[1]

def pulse(notes,a):
    # The established grouping counts a rolled entry once. Attack rate inside
    # a running ornament remains independent of the metrical observer.
    pos=meter12.positions((t for t,u in notes if a<=t<a+Q),a,Q)
    n=sum(x>1 for x in pos)
    return [int(bool(pos)and pos[0]<=1),int(n>0),int(n>1),int(any(t<a<u for t,u in notes))]

def features(bass,notes,now,match):
    k,t,exact=match
    earlier=k+now-t
    j=(now-t)//Q
    n=sum(1 for x,y,m in bass if k<=x<t)
    x=[1,j==1,j==2,any(a==now for a,b,m in bass),
       any(now<a<now+Q for a,b,m in bass),t-k>=8*BAR,n>=8,exact]
    for a in (now-3*Q,now-2*Q,now-Q,earlier):
        x.extend(pulse(notes,a))
    return list(map(int,x))

def contrast(x):
    scale,w=weights()
    return float(scale*sum(a*b for a,b in zip(x,w,strict=True)))

def problem(player,i):
    e=player.env
    now=player.a
    s=e.sl[i]
    if (player.depth!=2 or i in player.meter_mask or i in player.hide_rhythm
            or now%Q or s.beat*Q!=now%BAR or s.d<1 or s.event>=e.n*e.cycles
            or echo25._meter(e.tag,e.meter)!='3/4' or commit31.preview(s.event)
            or not echo25._free(player,i)):
        return
    past,held,down=_state.get()
    if now-now%BAR-4*BAR<(past[0][0]if past else 0):return
    edge=now-now%BAR+2*BAR
    bass=list(past)
    for sl in e.sl:
        x=round(sl.t*Q)
        if x>=edge or sl.event>=e.n*e.cycles:break
        y=round((sl.t+sl.d)*Q)
        # A short bar or an uncertain division breaks continuity, including
        # at a continuation boundary. Future *keys* are never considered.
        if (sl.part or len(e.parts[sl.event])!=1 or round(sl.beat*Q)!=x%BAR or
                not x<y<=x-x%BAR+BAR or type(sl.b)is not int):
            bass=[]
            continue
        if bass and bass[-1][1]!=x:bass=[]
        bass.append((x,y,sl.b))
    if not bass:return
    match=returning(bass,now)
    if not match:return
    k,t,exact=match
    played=player.kb.notes[:player.initial]
    onsets=down.union((n['a'],n['m'])for n in played if n['bass'] and n['a']<now)
    if any((x,m)not in onsets for x,y,m in bass if k<=x<now):return
    notes=[*held,*((n['a'],n['u'])for n in played if n['hand']=='R'and n['a']<now)]
    x=features(bass,notes,now,match)
    return dict(reference=k+now-t,at=now,events=sum(k<=a<t for a,b,m in bass),
                external=k<0,input=x,delta=contrast(x))

def bias(player,i,z):
    v=problem(player,i)
    if v is None:return z
    player.log[-1]['return70']=v
    move=v['delta']/2
    return [z[0],z[1]+move,z[2]-move]
