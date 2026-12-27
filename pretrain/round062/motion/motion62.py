"""Group changing upper strokes in one continuous passage. No metrical subdivision."""
from collections import defaultdict
from r062 import law62
import numpy as np

def turns(keys,wide,seed,event,final):
    """Break a long span with a partial sweep and a return. Keep the original fallback."""
    # Wind back into the full traversal for the last grip. A changed
    # partial return can displace the line prepared on leaving this passage.
    if final:
        yield from wide
        return
    for idx,seq in enumerate(wide):
        if len(seq)<10:
            yield seq
            continue
        rng=np.random.default_rng([seed,event,62127,idx])
        series=list(seq)
        # A rising (falling) run of four can turn after three, touch the previous
        # key, then continue over it. Avoid the reserved seam at either end.
        pivots=[k for k in range(3,len(seq)-3)
                if (seq[k]-seq[k-1])*(seq[k-1]-seq[k-2])>0
                and (seq[k]-seq[k-1])*(seq[k+1]-seq[k])>0]
        changed=0
        if pivots:
            start=int(rng.integers(min(3,len(pivots))))
            end=-1
            for k in pivots[start:]:
                if k<end:continue
                # Replace two strikes by an early return and an overstep.
                a,b,c,d=series[k-2:k+2]
                if abs(c-a)>9 or abs(b-d)>9:continue
                series[k-1:k+1]=[c,b]
                end=k+int(rng.integers(6,12))
                changed+=1
        if changed and set(keys)<=set(series) and all(0<abs(a-b)<=9 for a,b in zip(series,series[1:])):
            yield tuple(series)
        yield seq

def recalled(kb,previous):
    """Read only a just-committed predecessor. The previous bar can have another tempo."""
    if not previous:return []
    first=previous['times'][0]
    played=defaultdict(list)
    for n in reversed(kb.notes):
        if n['a']<first:break
        if n['hand']=='R':played[n['a']].append(int(n['m']))
    times=sorted(played)
    if times!=previous['times']:raise ValueError('lost upper group during hand change')
    heard=[sorted(played[t])for t in times]
    before=previous.get('history62',[])
    return (before+heard)[-8:]

def neighbors(lead,keys,scale,left,right,low,high):
    # Smallest vertical reach first. No repeated pitch or octave doubling.
    avoid=set(left)|{lead,right}
    return sorted((m for m in scale if m not in avoid and low<=m<=high
                  and 3<=abs(m-lead)<=8 and m%12!=lead%12),
                  key=lambda m:(m not in keys,abs(m-lead),-m))

def add(kb,part,t,m,lead):
    # The moving voice and a simultaneous partner lift together unless another
    # contact needs the same key sooner. A key released for the addition must
    # itself have sounded for at least 34 ms.
    future=next((a for a,u,x,*_ in part if x==m and a>t),None)
    stop=next(u for a,u,x,*_ in part if a==t and x==lead)
    reset=kb.ticks(.056)
    minimum=kb.ticks(.034)
    if future is not None:stop=min(stop,future-reset)
    if stop-t<minimum:return None
    revised=[]
    for row in part:
        a,u,x,h,kind,must=row
        if x==m and a<t and u>t-reset:
            u=t-reset
            if u-a<minimum:return None
            row=(a,u,x,h,kind,must)
        revised.append(row)
    revised.append((t,stop,m,'R','tremolo',True))
    revised.sort()
    return revised

def play(p,i,keys,bass,times,pitches,part,previous,outgoing):
    """Use independent draws at committed attacks. No draw for opening a passage."""
    import grips04
    kb=p.kb
    history=recalled(kb,previous)
    accepted=history.copy()
    extra=[]
    choices=[]
    seed,event=p.env.seed,p.env.sl[i].event
    draws=np.random.default_rng([seed,event,62236]).random(len(times))
    low=min(keys)
    high=min(84,max(pitches)+5,low+19)
    scale=sorted(set(keys)|{m+12 for m in keys if m+12<=high})
    for j,(t,m)in enumerate(zip(times,pitches,strict=True)):
        partners=[]
        # Never thicken a key that is about to cross the harmony, or the answer.
        permitted=(len(accepted)>=3 and j>0 and j<len(times)-(3 if outgoing else 1))
        if permitted:
            prev=accepted[-8:]
            bits=''.join(str(int(len(g)>1))for g in prev)
            moved=max(prev[-1])!=max(prev[-2])
            prob=law62.forecast(bits,moved)
            draw=float(draws[j])
            if draw<prob:
                choices.append([int(t),bits,int(moved),prob,draw])
                for x in neighbors(m,keys,scale,prev[-1],pitches[j+1],low,high):
                    trial=add(kb,part,t,x,m)
                    if trial and grips04.feasible(p,i,bass+trial):
                        part=trial
                        partners=[x]
                        extra.append([int(t),int(x)])
                        break
        accepted.append(sorted([int(m)]+partners))
    return part,dict(history62=history,extra62=extra,draws62=choices)

def check(f,actual,measured):
    """Verify every proposed addition and history against the decoded performance."""
    from r029.join29 import require
    by_time=defaultdict(list)
    for t,m in actual:by_time[t].append(m)
    leads=list(zip(f['times'],f['pitches'],strict=True))
    extra=[tuple(x)for x in f['extra62']]
    require(sorted(actual)==sorted(leads+extra),'lost grouped key')
    require(f['history62']==measured[-8:],'unplayed grouping context')
    choices={t:(bits,moved,prob,r)for t,bits,moved,prob,r in f['draws62']}
    require(len(choices)==len(f['draws62']),'duplicated group decision')
    for j,(t,m)in enumerate(leads):
        group=sorted(by_time[t])
        require(m in group and len(group)==len(set(group))<=2,'invalid lead or chord')
        if len(group)>1:
            require(t in choices and 3<=group[1]-group[0]<=8,'unsupported vertical stroke')
            require(not set(group).intersection(measured[-1]) and f['pitches'][j+1]not in group,'immediate repeat')
        if t in choices:
            bits,moved,prob,draw=choices.pop(t)
            require(len(measured)>=3 and j>0 and j<len(leads)-(3 if f['outgoing']else 1),'group on bridge')
            require(''.join(str(int(len(g)>1))for g in measured[-8:])==bits and
                  moved==int(max(measured[-1])!=max(measured[-2])),'stale group decision')
            require(0<=draw<prob<1 and abs(law62.forecast(bits,moved)-prob)<1e-12,'invalid probability')
        measured.append(group)
    require(not choices,'unheard decision')
    return leads
