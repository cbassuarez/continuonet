"""One optional right-hand contact, after local retries and before hearing.

The sole player hook is observe(self, i) immediately before super().hear(i)
in voice15.Player.segment. Call verify on the emitted performance before
accepting any decision. No file writes, reader imports or process launches.
"""
from contextlib import contextmanager
from contextvars import ContextVar
import numpy as np

import boundary28
import carry28


_active = ContextVar('recall24', default=None)


@contextmanager
def policy(event=None, *, lag=8, hide=False, trace=False):
    """The decision precedes event+1. Lag counts bass attacks, not slots."""
    if event is not None and (type(event) is not int or event < 0):
        raise ValueError('Provide a nonnegative bass event')
    if lag not in (8,16) or type(lag) is not int:
        raise ValueError('Use an 8 or 16 attack delay')
    if type(hide) is not bool or type(trace) is not bool:
        raise ValueError('Use Boolean controls')
    token = _active.set((event,lag,hide,trace) if trace or event is not None else None)
    try:
        yield
    finally:
        _active.reset(token)


def _free(p,i,x,owners):
    """One pitch keeps the same index in two structural right-hand grips."""
    e = p.env
    origin,next_slot = e.sl[i:i+2]
    if (not e.guarded or getattr(origin,'arrival',None) or getattr(next_slot,'approach',None)
            or getattr(next_slot,'sixth19',None) or getattr(next_slot,'hemi',0)):
        return
    free = carry28.free_keys(p,i,x,owners)
    protected = e.enter[i] | e.carry[i+1] | e.leave[i+1]
    for k in reversed(range(min(len(e.path[i]),len(e.path[i+1])))):
        m = e.path[i][k]
        if (m!=e.path[i+1][k] or m not in free or m in protected
                or free[m]['kind'] not in ('place','spread')):
            continue
        return int(m), k, free[m]


def _hold(x,j,m,visible):
    raw = boundary28.law(carry28.weights()['memory'],x,j,visible)
    return float(carry28.project(raw,x['available'],[m])[1])


def _feasible(p,i):
    """Reserve the same compulsory attacks as the original sustain policy."""
    import substitution15
    from voice15 import parts
    notes = parts(p.kb.notes)
    entering = set(p.env.enter[i+1])
    if p.due:
        entering.add(p.due[1])
    tied = p.env.carry[i+1]
    stop = p.b+p.kb.ticks(.075)
    notes = [(a,stop if h==2 and b==p.b and m in tied else b,m,h)
             for a,b,m,h in notes]+[(p.b,stop,m,2) for m in sorted(entering)]
    return substitution15.solve(notes,p.tempo15,960)['passed']


def observe(p,i):
    request = _active.get()
    if not request:
        return
    event,lag,hide,trace = request
    j = p.env.sl[i].event
    if event is not None and j>event:
        return
    if not hasattr(p,'history28'):
        p.history28, p.ticket28 = (), None
    p.history28 = carry28.history(p)
    p.ticket28 = carry28.observation(p,i)
    if p.ticket28 is None or (event is not None and j!=event):
        return
    _,x,_,owners = p.ticket28
    choice = _free(p,i,x,owners)
    if not choice:
        return
    m,k,n = choice
    old = [r for r in p.history28 if 2<j-r[0]<=30][-8:]
    past = old+[r for r in p.history28 if 1<=j-r[0]<=2]
    available = {j-r[0] for r in old}
    # Restrict to the original memory capacity before the intervention.
    # Otherwise the oldest excluded record could silently replace the cue.
    if not trace and lag not in available:
        return
    visible = [r for r in past if not hide or r[0]!=j-lag]
    prob = _hold(x,j,m,visible)
    draw = float(np.random.default_rng([p.seed,i,28281]).random())
    keep = draw > 1-prob
    row = dict(event=int(j), slot=int(i), lag=lag, hidden=hide, note=m, voice=k,
               start=int(n['a']), original=int(n['u']), edge=int(p.b), x=x,
               past=past, visible=visible, probability=prob, draw=draw, hold=keep, trace=trace)
    p.log[-1]['recall24'] = row
    if trace:
        row['alternatives'] = {str(d):_hold(x,j,m,[r for r in past if r[0]!=j-d])
                               for d in (8,16) if d in available}
        return
    gap = min(p.kb.ticks(.144),round(.20*(p.b-p.a)))
    release = p.b if keep else min(n['u'],p.b-gap)
    if release-n['a']<p.kb.ticks(.105):
        row['refused']='short contact'
        return
    if release!=n['u']:
        prior = n['u'],n['off']
        n.update(u=release,off=p.kb.abs(release))
        if not _feasible(p,i):
            n['u'],n['off'] = prior
            row['refused']='finger reservation'
            return
    row['release'] = int(release)


def _evidence(p,notes,tick,ppq):
    """Read prior outcomes from final MIDI, including late solver repairs."""
    slots = {}
    for s in p['structure']:
        slots.setdefault(s['event'],[]).append(s)
    table = {}
    for j in range(len(p['bass'])-1):
        if len(slots[j])!=1 or len(slots[j+1])!=1:
            continue
        s,t = slots[j][0],slots[j+1][0]
        a,b = tick(round(s['t']*ppq)),tick(round(t['t']*ppq))
        u = tick(round((t['t']+t['d'])*ppq))
        span = (b-a)/carry28.SEC
        if not .24<=span<=4.:
            continue
        right = [(m,(tick(l)-a)/carry28.SEC,(tick(r)-a)/carry28.SEC)
                 for l,r,m,h in notes if h==2 and tick(l)<=b and tick(r)>a-boundary28.VISIBLE*carry28.SEC]
        x = boundary28.heard(s['b'],t['b'],s['pcs'],t['pcs'],s['d'],t['d'],
                             s['beat']==0,t['beat']==0,span,right)
        if not x:
            continue
        table[j] = (x,None)
        window = min(.21,.45*x['span'],(u-b)/carry28.SEC*.50)
        if window<.08:
            continue
        dawn = a+(b-a)*boundary28.POSITION
        held = []
        for m in x['available']:
            active = [(l,r) for l,r,key,h in notes if h==2 and key==m and tick(l)<=dawn<tick(r)]
            if len(active)!=1:
                break
            l,r = active[0]
            if tick(r)>=b+round(min(.09,window)*carry28.SEC):
                held.append(m)
            elif tick(r)>=b-.025*carry28.SEC and not any(
                    h==2 and key==m and on>l and tick(on)<=round(b+window*carry28.SEC)
                    for on,_,key,h in notes):
                break
        else:
            table[j] = x,boundary28.summary(j,x,held)
    return table


def verify(p,midi):
    """Reject a changed input, stale observation, or unheard target decision."""
    rows = [v['recall24'] for v in p['voicelines'] if 'recall24' in v]
    if not rows:
        return []
    import keyaudit
    notes,tempo,ppq = keyaudit.decode(midi)
    if ppq!=960:
        raise ValueError('Unexpected pulse resolution')
    tick = keyaudit.clock(tempo)
    table = _evidence(p,notes,tick,ppq)
    for row in rows:
        j,m = row['event'],row['note']
        if j not in table or table[j][0]!=row['x']:
            raise ValueError('Current contact changed before final export',j)
        for summary in row['past']:
            if summary[0] not in table or table[summary[0]][1]!=summary:
                raise ValueError('Earlier contact changed before final export',j,summary[0])
        if row['trace'] or 'refused' in row:
            continue
        ends = [b for a,b,key,h in notes if h==2 and a==row['start'] and key==m]
        if len(ends)!=1:
            raise ValueError('The original key contact did not survive',j,m)
        edge = row['edge']
        if row['hold']:
            if tick(ends[0])-tick(edge)<.09*carry28.SEC:
                raise ValueError('Hold was not sustained after the bass change',j,m)
        elif ends[0]!=row['release'] or ends[0]>=edge:
            raise ValueError('The intended release moved',j,m)
    return rows
