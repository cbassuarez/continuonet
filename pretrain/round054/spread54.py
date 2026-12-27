"""Spread still-free closing fingers. Keep every required landing on the bass."""
import numpy as np
from .closing54 import model


def spread(p,i,events,grip,fresh,held,last):
    import grips04
    kb=p.kb
    draw=int(np.random.default_rng([p.env.seed,i,54111]).integers(4))
    g,h=model()['gaps'][draw]
    # A tied pitch remains down, a cadential step lands exactly on the bass.
    # The observed two gaps fit the remaining free entries in ascending order.
    locked=set(p.env.enter[i])|{m for m,n in fresh.items() if n[4]=='resolution'}
    a=min(n[0] for n in fresh.values())
    if not any(fresh[m][0]==a for m in locked if m in fresh):
        locked.add(min(m for m,n in fresh.items() if n[0]==a))
    free=sorted(set(fresh)-locked)
    if not free:return events
    targets=[a+kb.ticks(g/1000),a+kb.ticks((g+h)/1000)]
    times=dict(zip(free,targets[-len(free):],strict=True))
    if (kb.sec(last-max(times.values()))<.32 or
        kb.sec(max(times.values())-max(n[0] for n in fresh.values()))<.055):return events
    trial=[(times.get(m,t) if h=='R' else t,u,m,h,k,v) for t,u,m,h,k,v in events]
    if grips04.feasible(p,i,trial):
        upper=sorted((t,m) for t,u,m,h,k,v in trial if h=='R')
        p.log[-1]['ending54']=dict(mode='spread',cell=draw,times=[t for t,m in upper],
            pitches=[m for t,m in upper],locked=sorted(locked),carried=[n['m'] for n in held],
            original=sorted([t,b,k] for t,b,k,*_ in fresh.values()),ring=last-upper[-1][0])
        return trial
    return events
