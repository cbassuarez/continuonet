"""Pass one moving figure through several unplayed grips on the native keybed."""
from contextvars import ContextVar
from contextlib import contextmanager
from . import change54,pattern54

MODES=('wave','circle','fan','arc')
intent=ContextVar('continuo54',default=(None,None))

@contextmanager
def plan(flow,ending):
    token=intent.set((flow,ending))
    try:yield
    finally:intent.reset(token)


def candidates(keys,mode):
    # The wave takes an extra octave when the hand can reach the roof.
    # No two temporally adjacent notes double the turning point.
    if mode=='arc':
        top=keys[0]+12
        if keys[-1]<top<=84:
            yield tuple(keys)+(top,)+tuple(keys[:0:-1])
        yield (keys[0],keys[1],keys[2],keys[1])
    if mode=='circle':
        yield tuple(keys)
    if mode=='fan':
        a,b,c=keys
        yield (b,a,c,a,b,c)


def link(order,prior):
    if not prior:return order
    last=prior[-1]
    direction=last-prior[-2]
    def distance(k):
        d=order[k]-last
        # Continue the current motion into the nearest distinct chord tone.
        return 100*(d==0)+abs(d)+2.25*(d*direction<0),k
    k=min(range(len(order)),key=distance)
    return order[k:]+order[:k]


def grid(a,b,rate):
    n=round((b-a)*rate/960)
    if n<6:return []
    # Gentle paired inequality, anchored again at every metrical subdivision.
    return [a+round((j+(.055 if j%2 else 0))*(b-a)/n) for j in range(n)]


def articulate(times,end,pitches,kb,kind='tremolo',gate=1.73):
    """Overhold successive different tones. Leave room to reset and move hands."""
    out=[]
    for j,(a,m) in enumerate(zip(times,pitches,strict=True)):
        step=(times[j+1] if j+1<len(times) else end)-a
        again=next((t for t,x in zip(times[j+1:j+4],pitches[j+1:j+4]) if x==m),end)
        u=min(a+round(gate*step),again-kb.ticks(.056),end-kb.ticks(.058))
        if kb.sec(u-a)<.033:return []
        out.append((a,u,m,'R',kind,True))
    return out


def offer(p,i,bass,quiet):
    request,_=intent.get()
    if not request or request['mode']=='elide' or quiet:return
    e,kb=p.env,p.kb
    s=e.sl[i]
    j=s.event
    start=request['event']
    if not start<=j<start+request['count']:return
    if (s.part or len(e.parts[j])!=1 or s.role not in ('_','53','6')
        or i in kb.cad.starts or i in kb.cad.land or i in p.omit
        or getattr(s,'hemi',0) or getattr(s,'sixth19',None)
        or i in p.forced or p.log[-1].get('prior') or p.log[-1]['action']!='base'
        or p.due or p.pending or getattr(p,'support21',None) or p.hold_bass_run(i)
        or e.carry[i] or e.leave[i] or e.enter[i] or e.carry[i+1]
        or any(n['u']>p.a for n in p.held)):return
    previous=p.log[-2].get('flow54') if j>start and len(p.log)>1 else None
    if j>start and not previous:return
    keys=e.path[i]
    if len(set(keys))!=3 or keys[0]<max(48,s.b+3) or keys[-1]-keys[0]>12:return
    grid0=grid(p.a,p.b,request['rate'])
    if not grid0 or not .092<=kb.sec((p.b-p.a)/len(grid0))<=.212:return
    import grips04
    incoming=previous.get('outgoing') if previous else None
    proposal=None
    if request['mode']=='wave':
        order,proposal=pattern54.cycle(keys,previous,e.seed,j)
        orders=[order]
    else:
        orders=candidates(keys,request['mode'])
    for order in orders:
        times=grid0.copy()
        cycle=(order if proposal else link(order,previous['pitches'] if previous else None))
        if incoming:
            cycle=change54.arrival(p,cycle,times,incoming)
            if not cycle:continue
        pitches=[cycle[k%len(cycle)] for k in range(len(times))]
        if not incoming and previous and pitches[0]==previous['pitches'][-1]:continue
        outgoing=None
        if request.get('bridge') and j==start:
            outgoing=change54.departure(p,i,times,pitches,request['bridge'])
            if not outgoing:continue
        for gate in (1.92,1.37):
            part=articulate(times,p.b,pitches,kb,gate=gate)
            if not part:continue
            change54.shape(p,part,outgoing)
            if not grips04.feasible(p,i,bass+part):continue
            if incoming and incoming['kind']=='neighbor':
                x=incoming['leftPitch']
                if not kb.down(x,p.a):continue
                kb.extend(x,p.a,times[0]-kb.ticks(.016))
            ranks=''.join(str(keys.index(m)) if m in keys else '-' for m in pitches)
            p.log[-1]['flow54']=dict(**request,times=times,pitches=pitches,gate=gate,
                cycle=list(cycle),from_pitch=previous['pitches'][-1] if previous else None,
                ranks=ranks,proposal=proposal,incoming=incoming,outgoing=outgoing)
            return bass+part
