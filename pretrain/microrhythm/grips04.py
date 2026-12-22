"""Experimental polyphonic touches in the private MR04 engine. No changes to shared player files.

Call perform instead of play.perform in a dedicated, single-threaded process.
The action goes through the original keyboard, finger solver and hearing loop.
"""
from copy import copy
import numpy as np


def feasible(p,i,events):
    from voice15 import parts
    import substitution15
    from keybed import MS
    kb=p.kb
    trial=copy(kb)
    trial.keys=kb.keys.copy()
    trial.groups=[(t,v.copy()) for t,v in kb.groups[-2:]]
    trial.notes=[]
    trial.count=kb.count.copy()
    try:
        trial.commit(events,i,p.b)
    except ValueError:
        return False
    planned=sorted((a,b,m) for a,b,m,h,k,x in events)
    if planned!=sorted((n['a'],n['u'],n['m']) for n in trial.notes):
        return False
    prior=[n for n in kb.notes if n['off']>=kb.abs(p.a)-380*MS]
    return substitution15.solve(parts(prior+trial.notes),p.tempo15,960)['passed']


def choose(p,i,events,quiet):
    """A chord is one opportunity, even if several fingers could move.

    No fitted probabilities. An explicitly added dissonance requires the
    prepared grip. Every other option works on a free chord only.
    """
    import poly10, grace_clock, grace_runtime
    e,kb,row=p.env,p.kb,p.log[-1]
    s=e.sl[i]
    if (i+1>=len(e.sl) or p.school!='continuo' or e.organ or i in p.forced or
        getattr(p,'reading21',False) or p.without_time or i in p.omit or i in p.level or
        p.clock=='off' or kb.memory.feel=='straight' or row.get('prior') or
        row['action']!='base' or 'mr04' in row or row.get('entry14')=='plain' or
        s.part or kb.sec(p.b-p.a)<.57 or any('grip04' in v for v in p.log[-2:-1])):
        return events
    group=sorted((m,j,a,b) for j,(a,b,m,h,k,x) in enumerate(events) if h=='R')
    if not 2<=len(group)<=3 or any((b-a)<kb.ticks(.34) or a-p.a>kb.ticks(.14)
                                   for m,j,a,b in group):
        return events
    held=[n['m'] for n in p.held if n['u']>p.a]
    keys=sorted(held+[x[0] for x in group])
    if len(keys)>3 or len(set(keys))!=len(keys) or keys[-1]-keys[0]>12:
        return events
    rng=np.random.default_rng([p.seed,i,40731])
    trials={}
    def add(uid,changes=(),touch=()):
        out=events.copy()
        for j,a,b in changes:
            out[j]=(a,b,*out[j][2:])
        out+= [(a,b,m,'R','grip04',True) for m,a,b in touch]
        trials[uid]=out
    # A seventh with major third. Only insert the actual fourth between
    # adjacent third and fifth, never interrupt the seventh or displace it.
    if s.role=='7' and (s.b+10)%12 in {m%12 for m in keys}:
        for m,j,a,b in group:
            if (m-s.b)%12==4 and m+3 in keys and m+1 not in keys:
                start=max(x[2] for x in group)
                add('it-gas-4',touch=[(m+1,start,start+kb.ticks(.104))])
    elif (not quiet and not held and row.get('entry14')=='free' and
          not (e.enter[i] or e.carry[i] or e.leave[i] or e.carry[i+1]) and
          i not in kb.cad.starts and i not in kb.cad.land and
          all(events[j][4] in ('place','spread') for m,j,a,b in group)):
        m,j,a,b=group[-1]
        # Spread by *delaying* fingers, never pulling them earlier than their preparation.
        for order,uid in ((group,'fr-a-305'),(group[::-1],'fr-a-306')):
            if len(group)!=3:continue
            cursor=p.a
            edits=[]
            for key,k,t,u in order:
                cursor=max(t,cursor)
                edits.append((k,cursor,u))
                cursor+=kb.ticks(float(rng.uniform(.036,.073)))
            if all(u-t>kb.ticks(.24) for k,t,u in edits):
                add(uid,changes=edits)
        if b-a>kb.ticks(.55):
            add('fr-c-asp',[(j,a,b-kb.ticks(float(rng.uniform(.105,.22))))])
            add('fr-c-sus',[(j,a+kb.ticks(float(rng.uniform(.096,.19))),b)])
        # A slide into a third. Keep the first key down past the third attack.
        for (lo,l,lt,lu),(hi,h,ht,hu) in zip(group,group[1:]):
            mid=poly10.scale(s,lo,2)
            if mid.get(2)!=hi or mid[1]%12 in s.pcs:continue
            for uid,on,k,t,u in [('fr-a-207',lt,h,ht,hu),('fr-a-208',ht,l,lt,lu)]:
                first=on+kb.ticks(float(rng.uniform(.061,.103)))
                end=max(t,first+kb.ticks(float(rng.uniform(.063,.106))))
                if min(lu,hu)-end>=kb.ticks(.17):
                    add(uid,[(k,end,u)],[(mid[1],first,end-kb.ticks(.012))])
        # F# against G in the transposed E-minor example.
        if s.role=='53':
            for key,k,t,u in group:
                if (key-s.b)%12==3 and key-3 in keys and key+4 in keys:
                    _,_,d=grace_clock.crushed(key-1,.16,rng,grace_runtime.read('gestures.json'),True)
                    start=max(x[2] for x in group)
                    add('it-gas-3',touch=[(key-1,start,start+kb.ticks(d))])
    if not trials:return events
    # Editorial touch rates. Most everyday grips are left alone. This is
    # conditioned on prior rests in this realization, never the next attacks.
    urgent=next((u for u in ('it-gas-4','it-gas-3') if u in trials),None)
    if rng.random()>(.74 if urgent else .35):
        return events
    recent={r['grip04']['id'] for r in p.log[-9:-1] if 'grip04' in r}
    options=[uid for uid in trials if uid not in recent]
    if not options:return events
    uid=urgent if urgent in options else options[int(rng.integers(len(options)))]
    out=trials[uid]
    if feasible(p,i,out):
        row['grip04']=dict(id=uid,choices=list(trials),original=events,
                           proposal=out,held=held)
        return out
    return events


def perform(**config):
    """Scoped override. The switches are restored even on a rejected performance."""
    import adapter, grace_runtime, voice20, play
    old=voice20.Player.project
    state=adapter.ARM,grace_runtime.enabled,grace_runtime.use_prior
    def project(self,i,events,quiet,mode):
        return choose(self,i,old(self,i,events,quiet,mode),quiet)
    try:
        adapter.ARM,grace_runtime.enabled,grace_runtime.use_prior='ornaments',True,False
        voice20.Player.project=project
        return play.perform(**config)
    finally:
        voice20.Player.project=old
        adapter.ARM,grace_runtime.enabled,grace_runtime.use_prior=state
