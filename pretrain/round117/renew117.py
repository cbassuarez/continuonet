"""Let one or two free fingers return on a depleted, otherwise static pedal."""
from pathlib import Path
from functools import lru_cache
import json
import numpy as np
import grips04
from keybed import MS
from r110 import prefix110
from r034 import commit34

@lru_cache(maxsize=1)
def levels():
    return {int(k):int(d)for k,d in json.loads(Path(__file__).with_name('ring.json').read_bytes()).items()}

def depleted(p,i,events):
    e=p.env;kb=p.kb
    if not i or e.organ or prefix110._context.get()is None:return
    now=e.sl[i];then=e.sl[i-1]
    if (now.b!=then.b or now.part or then.part or now.cycle!=then.cycle
        or now.role not in ('_','53') or then.role!=now.role or now.pcs!=then.pcs
        or e.path[i]!=e.path[i-1] or len(e.parts[now.event])!=1
        or any(h=='R'for a,u,m,h,k,r in events)
        or e.enter[i] or e.leave[i] or e.carry[i] or e.leave[i-1] or e.carry[i-1]
        or not kb.cad or i in kb.cad.starts or i in kb.cad.land or getattr(now,'hemi',0)
        or getattr(then,'arrival',None) or getattr(now,'sixth19',None)
        or kb.sec(p.b-p.a)<.55):return
    line=p.log[-1]
    if line.get('action')!='base' or line.get('prior') or line.get('simplified'):return
    held=[r for r in p.held if r['u']>p.a]
    if len(held)<2:return
    # A key first placed as a resolution may since have become an ordinary
    # support. Preserve actual obligations rather than its old job title.
    earliest=commit34.promises(p.log)
    if any(r['m'] not in e.path[i] or r['kind']not in ('place','spread','resolution','division','strand')
                          or earliest.get((r['a'],r['m']),0)>p.a
                          or kb.sec(r['u']-p.a)<.50 for r in held):return
    # Do not put another layer over recent figuration, even when the keys
    # making it have already been released.
    t=kb.abs(p.a)
    for r in reversed(kb.notes):
        if t-r['onset']>=2550*MS:break
        if r['hand']=='R':return
    guards=levels()
    for r in held:
        if r['m']not in guards or t-r['onset']<guards[r['m']]*MS:return
    return held

def renew(p,i,events):
    held=depleted(p,i,events)
    if not held:return events
    kb=p.kb;s=p.env.sl[i]
    # Prefer the oldest key. For equally old keys prefer the defining third.
    # A second contact can reinforce a three-note grip, leaving a pivot.
    def order(r):
        age=(kb.abs(p.a)-r['onset'])/MS
        return (round(age/180),r['m']%12==s.degrees.get(3),-r['m'])
    ranked=sorted(held,key=order,reverse=True)
    rng=np.random.default_rng([p.env.seed,i,11702])
    count=2 if len(held)>=3 and rng.random()<.68 else 1
    moving=ranked[:count]
    if count==2 and rng.random()<.5:moving.reverse()
    offset=0 if count==1 else int(rng.integers(3))
    gap=float(rng.uniform(.074,.110))
    delay=(0.,float(rng.uniform(.025,.054)),float(rng.uniform(.086,.158)))[offset]
    added=[];lifts=[]
    for j,n in enumerate(moving):
        on=gap+j*delay
        down=p.a+kb.ticks(on)
        up=p.a+kb.ticks(max(0.,on-gap))
        if kb.sec(n['u']-down)<.22:return events
        added.append((down,n['u'],n['m'],'R','spread' if offset else 'place',True))
        lifts.append((n,n.copy(),up))
    # Only a prospective release in the current span can change. A local
    # fingering failure restores every old contact, including its elapsed end.
    accepted=False
    try:
        for n,old,up in lifts:
            n.update(u=up,off=kb.abs(up))
            if up==p.a:n['through']=s.event-1
        trial=events+added
        if not grips04.feasible(p,i,trial):return events
        p.log[-1]['renew117']=dict(pivots=sorted(n['m']for n in ranked[count:]),
            keys=[[n['m'],n['a'],up,a] for (n,old,up),(a,*_)in zip(lifts,added,strict=True)])
        accepted=True
        return trial
    finally:
        if not accepted:
            for n,old,_ in lifts:n.update(old)
