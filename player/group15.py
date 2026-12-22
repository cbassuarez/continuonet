"""Use groups observed within integral half-pulse spans. Source fragments
covering e.g. five semiquavers are often extracts from a much longer run.
Their arbitrary endpoints do not define a five-in-the-time-of-four ratio."""
from collections import Counter
import json,math
from pathlib import Path
from functools import lru_cache
import division12
def train():
    groups=Counter();examples={};all_windows=equal=0
    for source,where,steps,gaps,phase in division12.extract():
        if len(gaps)!=5:continue
        all_windows+=1;equal+=min(gaps)==max(gaps)
        if phase!=0 or sum(gaps)%48 or min(gaps)==max(gaps):continue
        group=tuple(t//math.gcd(*gaps)for t in gaps)
        if sum(group) not in (6,8,12,16) or max(group)>min(group)*4:continue
        groups[group]+=1
        examples.setdefault(group,[source,where,steps,gaps])
    data=dict(total=all_windows,equal=equal,groups=[dict(ratio=k,support=n,example=examples[k])for k,n in groups.most_common()])
    Path('models/groups15.json').write_text(json.dumps(data,indent=1))
    print(len(groups),sum(groups.values()),all_windows,equal)
@lru_cache(1)
def groups():return json.loads(Path('models/groups15.json').read_text())['groups']
def regular(t,end):
    if len(t)!=5:return False
    # The fifth interval runs into the next pulse, also when that key
    # belongs to another harmony. An evenly played four plus arrival is fine.
    gaps=[b-a for a,b in zip(t,list(t[1:])+[end])]
    return min(gaps)>0 and max(gaps)<2.06*min(gaps)
def regroup(player,i,events):
    r=player.log[-1];s=player.env.sl[i];kb=player.kb
    if 'keys' not in r:return events
    ts=list(r['onsets']);bound=r['action']=='bind'
    if bound:ts.pop()
    end=player.b
    # Five slightly unequal durations can still place all five attacks
    # on a five-part grid. Inspect the complete figure, including its
    # last interval, before accepting a bound flourish.
    grid17=((hasattr(player,'v17') or getattr(player,'guard18',False)) and len(ts)==5 and bound and
            ts[0]-player.a<.08*(end-player.a) and even(ts,end))
    if not (regular(ts,end) or grid17):return events
    keys=r['keys'][:5];by={(p,t):j for j,(t,u,p,h,k,b)in enumerate(events) if h=='R'}
    ids=[by.get((p,t)) for p,t in zip(keys,ts)]
    if None in ids[1:] or len(set(ids))!=5:return None
    held=next((n for n in player.held if n['m']==keys[0] and n['u']>ts[0]),None)
    if ids[0] is None and not held:return None
    if 'handoff' in r or 'retrieved' in r:return None
    # A five-key ornament has four moving intervals plus a stop.
    # A longer written line can group as 2+2+short-short, etc.
    duration=end-ts[0];home=keys[0]
    preferred=r['type']!='diminution' or not bound
    candidates=[]
    for entry in groups():
        g=entry['ratio']
        starts=distribute(ts,end,g)
        durations=[b-a for a,b in zip(starts,starts[1:]+[end])]
        if even(starts,end) or min(durations)<kb.ticks(.081):continue
        if any(m%12 not in s.pcs and kb.sec(d)>.185 for m,d in zip(keys,durations)):continue
        if not bound and durations[-1]<kb.ticks(.118):continue
        if r.get('fork') and g[-1]<=g[0]:continue
        if r.get('fork') and r['fork']['prefix']<5:
            # Preserve the decision prefix. Arpeggiate or rest if the
            # existing opening leaves no space for a grouped exit.
            n=r['fork']['prefix']
            starts[:n]=ts[:n]
            if min(b-a for a,b in zip(starts,starts[1:]))<kb.ticks(.083) or even(starts,end):continue
        weight=.43*math.log(entry['support'])+.85*(g[-1]>g[-2])*preferred+.65*(g[0]>g[1])*bound
        weight+=.68*(sum(g)==8 and abs(s.d-round(s.d))<.001)
        candidates.append((weight,starts,entry))
    if not candidates:return None
    import numpy as np
    noise=np.random.default_rng([player.seed,i,15320]).gumbel(size=len(candidates))
    for j in np.argsort([-x[0]-z for x,z in zip(candidates,noise)]):
        _,new,src=candidates[j];out=list(events);first=None;ready={};ok=True;covered=0
        for l,(idx,t,p) in enumerate(zip(ids,new,keys)):
            if t<ready.get(p,-1):ok=False;break
            if idx is not None:old,release,m,h,k,b=events[idx]
            if l==4 and not bound:stop=release
            else:
                goal=new[l+1] if l<4 else end
                stop=goal-kb.ticks(.014 if player.env.organ else .019)
                if l==4:stop=max(stop,end-44)
            if stop-t<kb.ticks(.042):ok=False;break
            if p==home:covered+=stop-t
            ready[p]=max(t+kb.ticks(.15),stop+kb.ticks(.052))
            if idx is None:first=stop
            else:out[idx]=(t,stop,m,h,k,b)
        if not ok or (home%12 in s.must and covered<.202*(end-player.a)):continue
        if bound and ready.get(r['keys'][-1],0)>end:continue
        if first is not None:held.update(u=first,off=kb.abs(first))
        r['group15']=dict(before=ts,after=new,template=src['ratio'],support=src['support'])
        r['onsets']=new+([end]if bound else [])
        if 'fork'in r:r['fork']['ending_seconds']=kb.sec(end-new[-1])
        if player.pending is not None:
            player.pending['pairs']=[]
            player.pending['on']=[kb.sec(t-player.a)for t in r['onsets']]
        return out
    return None


def distribute(ts,end,ratio):
    # Retain a small part of the played spacing contour, with each
    # deviation centered around the duration of its new metrical unit.
    width=end-ts[0]
    before=[(b-a)*5/width for a,b in zip(ts,ts[1:]+[end])]
    pattern=[d*max(.93,min(1.07,x**.24)) for d,x in zip(ratio,before)]
    return [ts[0]+round(width*sum(pattern[:k])/sum(pattern)) for k in range(5)]

def embedded(player,s,t,on,gate,keys,tied):
    # The long-term soprano can be chosen before the ornament head and
    # can retain an arbitrary five-way subdivision from a rescaled phrase.
    kb=player.kb;end=player.b-t
    if tied or not regular(on,end) or on[0]>.075*end:return on,gate
    if max(b-a for a,b in zip(on,on[1:]+[end]))>.295*end:return on,gate
    slot=player.log[-1]['slot']
    import numpy as np
    noise=np.random.default_rng([player.seed,slot,15921]).gumbel(size=len(groups()))
    def score(j):
        src=groups()[j];g=src['ratio']
        return noise[j]+math.log(src['support'])+.94*(sum(g)==(6 if s.d%3==0 else 8))
    for j in sorted(range(len(groups())),key=score,reverse=True):
        ratio=groups()[j]['ratio']
        new=distribute(list(on),end,ratio)
        if even(new,end) or min(b-a for a,b in zip(new,new[1:]+[end]))<kb.ticks(.094):continue
        lifts=[];ok=True
        for k,(a,b,m,x,y) in enumerate(zip(on,on[1:]+[end],keys,new,new[1:]+[end])):
            if m%12 not in s.pcs and (x%960<10 or y-x>kb.ticks(.196)):ok=False;break
            if m in kb.keys and kb.abs(t+x)<max(kb.keys[m]['off']+51*960000,kb.keys[m]['onset']+150*960000):ok=False;break
            ratio_off=min(1.,max(.62,(gate[k]-a)/(b-a)))
            lifts.append(round(x+ratio_off*(y-x)))
        if ok:
            player.log[-1]['soprano15']=dict(before=list(on),after=new,template=ratio,keys=keys)
            return new,lifts
    return on,gate

def even(ts,end):
    width=end-ts[0]
    positions=[(x-ts[0])/width for x in ts]+[1.]
    return max(abs(x-j/5)for j,x in enumerate(positions))<.08

if __name__=='__main__':train()
