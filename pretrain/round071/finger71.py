"""Find one neighbor-and-return on a free upper key before committing this grip."""
import numpy as np

def route(r,i,events):
    import cadence9,poly10
    from r059 import free59
    from r063.motor63 import clear_bass
    import grips04
    s=r.env.sl[i]
    keys=list(r.env.path[i])
    kb=r.kb
    if not 2<=len(keys)<=3 or s.role not in ('_','53','6'):return
    fresh=sorted((m,j,t,u)for j,(t,u,m,h,k,v)in enumerate(events)if h=='R'and k in ('place','spread'))
    if [m for m,j,t,u in fresh]!=keys or sum(h=='R'for t,u,m,h,k,v in events)!=len(keys):return
    if any(t<r.a or u>r.b for m,j,t,u in fresh):return
    low=[(t,u)for t,u,m,h,k,v in events if h=='L'and m==s.b]
    if len(low)!=1 or low[0][0]!=r.a:return
    school='couperin'if r.school=='couperin'else'continuo'
    rng=np.random.default_rng([r.env.seed,i,71077])
    first=max(t for m,j,t,u in fresh)
    wait=float(rng.uniform(.167,.247))
    enter=first+kb.ticks(wait)
    interval=free59.shake((free59.rates()[school]['ms'][0]+rng.normal(0,10))/1000,school,1)
    last=enter+kb.ticks(interval)
    if (last>=r.a+960 or min(low[0][1],*(u for m,j,t,u in fresh))<last+kb.ticks(.101)):return
    candidates=[]
    for rank,(home,j,t,u) in enumerate(fresh):
        if home in r.env.enter[i+1]or home in r.env.carry[i+1]:continue
        for step in (-1,1):
            aux=poly10.scale(s,home,1).get(step)
            if not aux or not 1<=abs(home-aux)<=2 or aux%12 in s.pcs or aux%12 in cadence9.excluded(s):continue
            if (aux-s.b)%12 in (3,4)and (3 in s.degrees or 4 in s.degrees):continue
            chord=keys.copy()
            chord[rank]=aux
            if chord!=sorted(set(chord)) or chord[-1]-chord[0]>12 or min(chord)<=s.b or max(chord)>84:continue
            gaps=kb.ticks(.012)
            strokes=[(t,enter-gaps,home),(enter,last-gaps,aux),(last,u,home)]
            trial=events[:j]+events[j+1:]+[(a,b,m,'R','diminution-'+'TAS'[rank],True)for a,b,m in strokes]
            if not clear_bass(r,i,trial) or not grips04.feasible(r,i,trial):continue
            target=r.env.path[i+1]
            follows=rank<len(target) and step*(target[rank]-home)<0
            candidates.append((float(rng.gumbel())+.45*follows+.22*(rank==len(keys)-1),rank,step,strokes,trial))
    if not candidates:return
    _,rank,step,strokes,trial=max(candidates,key=lambda v:v[0])
    r.log[-1].update(action='line',rank=rank,type='response71',family='neighbor',steps=[0,step,0],
        keys=tuple(m for t,u,m in strokes),onsets=[t for t,u,m in strokes])
    kb.count['divided']+=1
    return trial
