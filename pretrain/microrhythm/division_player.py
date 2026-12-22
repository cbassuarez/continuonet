"""Opt-in adjustment at the keyboard, after MR09 and before event commitment."""
from statistics import median
import numpy as np
from division_clock import shape


def windows(m,ts,w,sec,head):
    # Retain one maximal run. Both ends stay exactly where planned.
    for n in range(min(10,len(m)-1-head),3,-1):
        for j in range(head,len(m)-n):
            k=j+n;p=m[j:k+1]
            if len(set(w[j:k]))!=1 or k>len(w):continue
            d=[b-a for a,b in zip(p,p[1:])]
            if any(abs(x) not in (1,2) for x in d) or max(p)-min(p)<5:continue
            turns=[l for l in range(1,n) if d[l]*d[l-1]<0]
            if turns and (len(turns)>1 or not 2<=turns[0]<=n-2):continue
            gaps=[sec(b-a) for a,b in zip(ts[j:k],ts[j+1:k+1])]
            if min(gaps)<.05 or max(gaps)>.30 or median(gaps)>.185:continue
            yield j,k


def apply(player,i,events,*,model,feasible):
    r=player.log[-1]
    if r.get('type')!='diminution' or r.get('twice') or r.get('retrieved') or 'close07' in r:return events
    s=player.env.sl[i]
    if any(hasattr(s,k) for k in ('arrival','approach')):return events
    timing=r['timing']
    if timing.get('unequal') or player.kb.memory.feel in ('straight','inegal'):return events
    m=list(r['keys']);ts=list(r['onsets']);kb=player.kb
    head=timing.get('feather',{}).get('active_start',0)
    written=r['score']['written_ticks']
    where={(a,p):l for l,(a,b,p,h,kind,f) in enumerate(events) if h=='R' and kind.startswith('diminution')}
    for j,k in windows(m,ts,written,kb.sec,head):
        if any((ts[l],m[l]) not in where for l in range(j,k)):continue
        keys=m[j:k+1];span=kb.sec(ts[k]-ts[j])
        g=shape(model,keys,span)
        attacks=ts[:]
        for l in range(j+1,k):attacks[l]=ts[j]+kb.ticks(sum(g[:l-j]))
        if attacks==ts:continue
        out=events.copy();off=list(timing['off'])
        for l in range(j,k):
            idx=where[ts[l],m[l]]
            a,b,p,h,kind,f=events[idx]
            x=attacks[l];gap=attacks[l+1]-x
            if gap<kb.ticks(.084):break
            u=attacks[l+1]-(ts[l+1]-b)
            if p%12 not in s.pcs:
                if gap>kb.ticks(.27):break
                u=min(u,x+kb.ticks(.169))
                if l==k-1 and ts[k]==player.b and u<player.b-kb.ticks(.024):break
            if u-x<kb.ticks(.038):break
            out[idx]=(x,u,p,h,kind,f)
            off[l]=kb.sec(u-player.a)
        else:
            if not feasible(player,i,out):continue
            r['division10']=dict(slot=i,start=j,end=k,keys=keys,prior=ts[j:k+1],
                                played=attacks[j:k+1],mean_gaps=g)
            r['onsets']=attacks
            on=list(timing['on'])
            for l in range(j+1,k):on[l]=kb.sec(attacks[l]-player.a)
            if 'feather' in timing:
                timing['feather']['applied']=np.diff(on[head:]).tolist()
            if timing.get('pairs'):
                pair=timing['pairs'][-1];a=pair['i']
                frac=lambda t:(t[a+1]-t[a])/(t[a+2]-t[a])
                timing['state']['residual']+=frac(on)-frac(timing['on'])
            timing.update(on=on,off=off)
            return out
    return events
