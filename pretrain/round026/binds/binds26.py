"""Respect prior releases when considering one terminal retained-seventh proposal.

Call plan once immediately after anticipate25.plan, inside the same reader lock.
The inherited player remains responsible for the score, contacts, feedback and
acceptance. A failed proposal never changes the baseline.
"""
from contextlib import contextmanager
from itertools import combinations
from unittest.mock import patch

import fingers15
import keyaudit
import keybed
import legacy06
import voice15
from r024 import arrival24
from r025.anticipate import anticipate25


def opportunity(base):
    trace=base.get('round022',{})
    prior=trace.get('arrival24',{})
    if (trace.get('mode')!='cadence' or prior.get('declined')!='Changed earlier attack'
            or prior.get('source')!=trace.get('sha256')):
        return None
    for row in trace['details']['approaches']:
        if (row['family']=='retained-seventh' and row['slot']+2==len(base['structure'])
                and 'held seventh' in row['faults'] and row['event']==prior['event']):
            return row


def segments(pinned):
    """The existing witness may include two fingers on one sounding key."""
    for n in pinned.values():
        if n['track']!=2:
            continue
        tr=n.get('transfer')
        if tr:
            yield n['tick'],tr['end'],n['pitch'],tr['fingers'][0]
            yield tr['start'],n['end'],n['pitch'],tr['fingers'][1]
        else:
            yield n['tick'],n['end'],n['pitch'],n['finger']


def delay(chord,fixed,prior,time,mpb):
    """Minimum uniform delay of free supports in one compact grip.

    prior consists of released right-hand finger segments. Require the native
    same-finger flight and onset interval, crossing allowance and reset. All
    three notes sound simultaneously after entry. No exchanges during entry.
    """
    unit=keybed.MS
    if not prior or len(chord)!=3 or len({p for a,u,p in chord})!=3:
        return
    ordered=sorted(chord,key=lambda n:n[2])
    first=min(a for a,u,p in ordered)
    if max(u for a,u,p,f in prior)>first:
        return
    onset=time(first)
    best=None
    for fingers in combinations(fingers15.FINGERS,3):
        pairs=list(zip(ordered,fingers))
        if any(fingers15._overlap(y[2]-x[2])[f][g]<0
               for (x,f),(y,g) in combinations(pairs,2)):
            continue
        ticks=0
        valid=True
        for (a,u,p),f in pairs:
            ready=time(a)
            for x,y,q,g in prior:
                off=time(y)
                if f==g:
                    flight=24+abs(fingers15.pos(p)-fingers15.pos(q))
                    ready=max(ready,time(x)+120*unit,off+flight*unit)
                else:
                    lo,hi=sorted((f,g))
                    span=(p-q)*(1 if f>g else -1)
                    cross=(0,0,5,4,3,1)[hi] if lo==1 else 2
                    shift=max(0,-cross-span,span-fingers15.MAX[lo][hi]-1)
                    ready=max(ready,off+8*shift*unit)
                if p==q:
                    ready=max(ready,time(x)+146*unit,off+49*unit)
            if p in fixed and ready>time(a):
                valid=False
                break
            ticks=max(ticks,(ready-time(a)+mpb-1)//mpb)
        if not valid:
            continue
        if not ticks:
            return 0
        moved=[(a if p in fixed else a+ticks,u,p) for a,u,p in ordered]
        # Preserve order and the native 60 ms attack group. Keep ample dwell.
        if (max(time(a) for a,u,p in moved)-onset>60*unit or
                any(time(u)-time(a)<120*unit for a,u,p in moved) or
                any((a-b)*(c-d)<0 for (a,_,_),(c,_,_) in zip(ordered,moved)
                    for (b,_,_),(d,_,_) in zip(ordered,moved))):
            continue
        best=ticks if best is None else min(best,ticks)
    return best


def replay_orders(base,row,pinned):
    """Replay only prior releases already in the accepted log and assignment."""
    out={}
    for i,voice in enumerate(base['voicelines'][:row['slot']]):
        for m,a,_,u in voice.get('earlier15',()):
            old=pinned.get((a,2,m))
            if old and old['end']==u and u<=row['start']:
                out[i,a,m]=u
    return out


def carried(r,i,pinned):
    """An optional support could otherwise be lengthened by a new ending."""
    if r.log[-1].get('action')=='bind' or r.log[-1].get('handoff'):
        return
    fixed=r.env.enter[i]|r.env.leave[i]|r.env.carry[i]
    for n in r.held:
        a,m=n['a'],n['m']
        if n['hand']!='R' or m in fixed or n['u']!=r.b or a>=r.a:
            continue
        old=pinned.get((a,2,m))
        if old and r.a<old['end']<r.b and old['end']-r.a>=.21*(r.b-r.a):
            yield (i,a,m),old['end']


@contextmanager
def schedule(base,row,pinned):
    rank,cut,join=row['slot'],row['start'],row['join']
    orders=replay_orders(base,row,pinned)
    native=voice15.Player.finger
    commit=keybed.Bed.commit

    def preserve(r,i):
        if i>rank:
            return native(r,i)
        keep=dict(r.order15)
        def cap(key,end):
            keep[key]=min(end,keep.get(key,end))
        if i<rank:
            for key,end in orders.items():
                if key[0]==i:
                    cap(key,end)
        elif r.a==cut and r.b==join:
            for key,end in carried(r,i,pinned):
                cap(key,end)
        with patch.object(r,'order15',keep):
            return native(r,i)

    def onset(bed,events,i,end):
        r=getattr(bed,'right',None)
        if (i!=rank or not r or end!=join or r.a!=cut or r.b!=join
                or r.log[-1].get('action')=='bind' or r.log[-1].get('handoff')):
            return commit(bed,events,i,end)
        seq=list(events)
        group=[(a,u,m,k) for a,u,m,h,k,_ in seq if h=='R']
        fixed=r.env.enter[i]|r.env.carry[i]|r.env.leave[i]
        if (len(group)==3 and {m for a,u,m,k in group}==set(r.env.path[i]) and
                all(a>=cut and u<=join and k in ('place','spread','resolution') and
                    (m in fixed or k!='resolution') for a,u,m,k in group) and
                any(m in fixed and a==cut for a,u,m,k in group)):
            prior=list(segments(pinned))
            if prior:
                chord=[(a,u,m) for a,u,m,k in group]
                ticks=delay(chord,fixed,prior,keyaudit.clock(r.tempo15),bed.mpb)
                if ticks and all(m in fixed or u-a-ticks>=.21*(join-cut) for a,u,m in chord):
                    r.log[-1]['delayed26']=sorted((m,a,a+ticks) for a,u,m in chord if m not in fixed)
                    seq=[(a+ticks if h=='R' and m not in fixed else a,u,m,h,k,v)
                         for a,u,m,h,k,v in seq]
        return commit(bed,seq,i,end)

    with patch.object(voice15.Player,'finger',preserve),patch.object(keybed.Bed,'commit',onset):
        yield


def check(base,offer,row,pinned,omit):
    anticipate25.validate(base,offer,row,omit)
    cut=row['start']
    def committed(p):
        return [n for n in p['actions'] if n['hand']!='R' or round(n['on']*960)<cut]
    if committed(base)!=committed(offer):
        raise ValueError('Changed an earlier action or hand')
    before=row['slot']
    if any(base['voicelines'][i].get(k)!=offer['voicelines'][i].get(k)
           for i in range(before) for k in ('strikes','voices','heard13','heard20')):
        raise ValueError('Changed earlier feedback')
    prior=replay_orders(base,row,pinned)
    used=[]
    for i,v in enumerate(offer['voicelines'][:row['slot']+1]):
        for m,a,_,u in v.get('earlier15',()):
            old=pinned.get((a,2,m))
            if old and old['end']==u and (prior.get((i,a,m))==u or i==row['slot']):
                used.append([i,m,a,u])
    new={(n['pitch'],n['tick']) for n in offer['fingering']['assignments']
         if n['track']==2 and n['tick']>=cut}
    moved=offer['voicelines'][before].get('delayed26',[])
    if (not moved and not used) or not all((m,b) in new for m,a,b in moved):
        raise ValueError('No matching commitment witness')
    return used,moved


def plan(base,packet,respond,*,report=None):
    row=opportunity(base)
    if row is None:
        return base
    trace=base['round022']
    prior=trace['arrival24']
    pinned=anticipate25.commitments(base,row['start'])
    try:
        with arrival24.retained(base,row),schedule(base,row,pinned):
            offer=arrival24.handle(packet,respond)
        orders,moved=check(base,offer,row,pinned,packet['config']['rh_options']['omit'])
    except (ValueError,AssertionError,legacy06.Rejected) as exc:
        if report is not None:
            report.append(dict(selected=False,reason=str(exc)[:160]))
        return base
    now=offer['round022']
    now['changed']=True
    now['arrival24']=dict({k:v for k,v in prior.items() if k!='declined'},
                          selected=offer['structure'][-1]['voicing'],suppressed=[],reach=False)
    if 'coverage24' in trace:
        now['coverage24']=trace['coverage24']
    now['binds26']=decision=dict(selected=True,source=trace['sha256'],before=prior['declined'],
        event=row['event'],cut=row['start'],pinned=len(pinned),replayed=orders,shifted=moved)
    if report is not None:
        report.append(decision)
    return offer
