"""Joint realization of an explicitly marked close on a supplied figured bass.

One row per vertical change. Bass reattacks and the ordinal of the first
arrival are independent inputs. All durations are in quarters. A completion
is an editorial voicing instruction, never a replacement for a written figure.
"""
from dataclasses import dataclass
from itertools import combinations, product
from math import inf
from schulenberg import (Q, assess10, figures, item, keyaudit, notes, organize,
                         record)
from plates import fingers
import closing_roles


@dataclass(frozen=True)
class Stage:
    bass: int
    sign: str
    stack: str
    duration: float
    attack: bool = True
    # An optional written realization overrides the voicing search, not the audit.
    upper: tuple = ()
    octave: bool = False
    rise: bool = False
    # Promised note motions in semitones, as (source pitch class, displacement).
    moves: tuple = ()


def pcs(s, text, sig):
    name=figures.note_for(s.bass,sig)
    return {figures.interval(name,d,acc,sig) for d,acc in figures.stack(text)}


def grips(s,sig):
    required=pcs(s,s.sign,sig)
    complete=pcs(s,s.stack,sig)
    if not required<=complete or not 2<=len(complete)<=5:
        raise ValueError(('incomplete figure',s))
    if s.upper:
        if (set(m%12 for m in s.upper)!=complete or s.upper[0]<=s.bass or
                tuple(sorted(set(s.upper)))!=s.upper):
            raise ValueError(('wrong written realization',s))
        return [s.upper]
    keys=[range(48+m,80,12) for m in sorted(complete)]
    return [tuple(sorted(v)) for v in product(*keys)
            if min(v)>=max(53,s.bass+3) and max(v)-min(v)<=12
            and ('9' not in s.stack or any(m-s.bass>=13 and (m-s.bass)%12 in (1,2,3) for m in v))]


def matching(a,b):
    """Best ordered pairing. An added or removed voice need not displace its neighbors."""
    n=min(len(a),len(b))
    return min((tuple(zip(x,y)) for x in combinations(a,n) for y in combinations(b,n)),
               key=lambda pairs:sum(abs(i-j)**1.5 for i,j in pairs))


def leading(a,b,tonic):
    return [(x,x+1) for x in a if (x+1)%12==tonic%12 and x+1 in b]


def transition(left,right,a,b,cross):
    if cross and not leading(a,b,right.bass):return inf
    if right.rise and b[-1]<=a[-1]:return inf
    for pc,delta in left.moves:
        if not any(x%12==pc and x+delta in b for x in a):return inf
    pairs=matching(a,b)
    # Favor a stepwise 4–3, 7–6, 9–8 or 6–5 if both figures call for it.
    links=0
    if left.bass==right.bass:
        for k in (4,7,9,6):
            if str(k) in left.sign and str(k-1) in right.sign and str(k) not in right.stack:
                if any((m-left.bass)%12 in {4:(5,),7:(10,11),9:(1,2,3),6:(8,9)}[k]
                       and m-n in (1,2) for m,n in pairs):links+=1
    cost=sum(abs(m-n)**1.5 for m,n in pairs)-2*len(set(a)&set(b))-2*links
    # Perfect parallel fifths and octaves carry a cost. Sixths are free.
    for (x,y),(u,v) in combinations(((left.bass,right.bass),*pairs),2):
        if (u-x)%12==(v-y)%12 in (0,7) and (v-u)*(y-x)>0:cost+=80
    return cost


def plan(rows,key,arrival):
    """Return a path through the whole phrase, including any tonic extension."""
    sig=figures.keyinfo(key)[0]
    if not 2<=arrival<=len(rows) or not rows[0].attack:raise ValueError('unmarked close')
    if (rows[arrival-1].bass-rows[arrival-2].bass)%12!=5:raise ValueError('expected V to I')
    costs={}
    back=[]
    for j,s in enumerate(rows):
        if not s.attack and s.bass!=rows[j-1].bass:raise ValueError('changed a sustained bass')
        if s.duration<=0 or round(s.duration*Q)!=s.duration*Q:raise ValueError('unspecified stage time')
        here={};prev={}
        for b in grips(s,sig):
            local=.035*(sum(b)/len(b)-65)**2+.14*max(0,b[-1]-b[0]-8)**2
            v,a=(min((v+transition(rows[j-1],s,a,b,j==arrival-1),a)
                     for a,v in costs.items()) if j else (0,None))
            if v<inf:here[b]=v+local;prev[b]=a
        if not here:raise ValueError(('no connected path',j+1))
        back.append(prev);costs=here
    b=min(costs,key=costs.get)
    path=[]
    for prev in reversed(back):
        path.append(b)
        b=prev[b]
    return path[::-1]


def routes(rows,path,arrival,beat):
    """MR09 book routes end exactly on the key owed to the next sonority."""
    j=arrival-2
    s=rows[j]
    for src,dst in leading(path[j],path[j+1],rows[j+1].bass):
        if dst in path[j] or src in path[j+1]:continue
        # Try the entire value first. A shorter formula after a sustained
        # principal can still work if the full-length version is too slow.
        for span in dict.fromkeys((s.duration*beat,min(1.15,s.duration*beat))):
            occupied=set(path[j])-{src}
            for opt in closing_roles.options('close',dst,-1,span,trill=True):
                ps=opt['pitches']
                if opt['after'] or ps[0]!=src or ps[-2:]!=[src,dst]:continue
                if min(ps)<=s.bass or occupied.intersection(ps):continue
                if any((x-dst)%12 in (3,4) and x%12 not in {y%12 for y in path[j+1]} for x in ps):continue
                if any(y-x>.200 and m%12 not in {z%12 for z in path[j]}
                       for m,x,y in zip(ps,opt['seconds'],opt['seconds'][1:])):continue
                delay=s.duration*beat-span
                yield dict(opt,principal_extension=delay,seconds=[0.]+[delay+x for x in opt['seconds'][1:]])


def contacts(rows,path,key,arrival,mpb,route,lift,repeat):
    beat=mpb/1e6
    p=dict(instrument='harpsichord',key=key,sig=figures.keyinfo(key)[0],meter=4,
           time_signature=[4,4],actions=[],plans=[],bass=[],trajectory=[],length=0)
    starts=[]
    for s in rows:
        starts.append(p['length'])
        if s.attack:
            p['bass'].append([s.bass,p['length'],s.duration,1])
            p['trajectory'].append(dict(mpb=mpb))
        else:p['bass'][-1][2]+=s.duration
        p['length']+=s.duration
    attacks=[s for s in rows if s.attack]
    for j,(m,t,d,_) in enumerate(p['bass']):
        repeated=j+1<len(p['bass']) and p['bass'][j+1][0]==m
        end=t+d-(.070/beat if repeated else 0)
        item(p,m,t,end,True)
        if attacks[j].octave:
            item(p,m+12,t,end)
            p['actions'][-1]['hand']='L'
    # Compress ties across as many rows as required. Keep every written attack
    # in the articulated reading. At the arrival, the leading note reaches
    # the actual bar line even when another voice needs an earlier lift.
    held={}
    for j,(s,grip,t) in enumerate(zip(rows,path,starts,strict=True)):
        next_g=path[j+1] if j+1<len(path) else ()
        for m in grip:
            onset=held.pop(m,t)
            if route and j==arrival-2 and m==route['pitches'][0]:
                at=[t+x/beat for x in route['seconds']]
                at[0]=onset
                for k,(x,y,q) in enumerate(zip(at,at[1:],route['pitches'])):
                    item(p,q,x,y-(.014/beat if k<len(at)-2 else 0))
            elif m in next_g and not repeat and not rows[j+1].rise:
                held[m]=onset
            else:
                join=(j==arrival-2 and (m,m+1) in leading(grip,next_g,rows[j+1].bass))
                gap=0 if not next_g or join else max(lift,.065 if m in next_g else 0)
                item(p,m,onset,t+s.duration-gap/beat)
    assert not held
    organize(p)
    return p,starts


def audit(p,data,rows,path,arrival,starts,route,repeat):
    ns,tm,q=keyaudit.decode(data)
    assert q==Q and sorted(map(tuple,ns))==notes(p)
    assert [(a,m) for a,b,m,h in sorted(ns) if h==0]==[
        (round(t*q),s.bass) for s,t in zip(rows,starts) if s.attack]
    sec=record.clock(p)[1]
    points=[]
    for j,(s,t,grip) in enumerate(zip(rows,starts,path,strict=True)):
        tick=round(t*q)
        right=sorted(m for a,b,m,h in ns if h==2 and a<=tick<b)
        assert tuple(right)==grip and [m for a,b,m,h in ns if h==0 and a<=tick<b]==[s.bass]
        assert [m for a,b,m,h in ns if h==1 and a<=tick<b]==([s.bass+12] if s.octave else [])
        for pc,delta in s.moves:
            assert any(x%12==pc and x+delta in path[j+1] for x in right)
        assert pcs(s,s.sign,p['sig'])<={m%12 for m in right}
        tied=sorted(m for a,b,m,h in ns if h==2 and a<tick<b)
        assert tied==([] if repeat or not j or s.rise else sorted(set(grip)&set(path[j-1])))
        points.append(dict(stage=j+1,quarter=t,start=round(.13+sec(t),6),bass=s.bass,
                           duration=s.duration,octave=s.octave,moves=s.moves,
                           attack=s.attack,sign=s.sign,upper=right,held=tied))
    t=round(starts[arrival-1]*q)
    links=[(x,y) for x,y in leading(path[arrival-2],path[arrival-1],rows[arrival-1].bass)
           if any(b==t and m==x and h==2 for a,b,m,h in ns)
           and any(a==t and m==y and h==2 for a,b,m,h in ns)]
    assert links and any(a==t and h==0 for a,b,m,h in ns)
    if route:
        assert tuple(route['pitches'][-2:]) in links
        assert all(any(a==round((starts[arrival-2]+dt*1e6/p['trajectory'][0]['mpb'])*q)
                       and m==x and h==2 for a,b,m,h in ns)
                   for x,dt in list(zip(route['pitches'],route['seconds']))[1:])
    assignment=fingers(data)
    return dict(through_arrival=arrival,points=points,attacks=len(ns),bass_attacks=len(p['bass']),
                leading_notes=links,route=route,fingering_verified=True,assignments=assignment['assignments'])


def play(rows,key,arrival,bpm,*,decorate=False,repeat=False):
    path=plan(rows,key,arrival)
    mpb=round(60e6/bpm)
    refused=[]
    for route in [*(routes(rows,path,arrival,mpb/1e6) if decorate else ()),None]:
        for lift in (.018,.040,.065,.085):
            p,starts=contacts(rows,path,key,arrival,mpb,route,lift,repeat)
            data=assess10.encode(p)
            try:proof=audit(p,data,rows,path,arrival,starts,route,repeat)
            except ValueError as e:
                refused.append([route and route['id'],lift,str(e)])
                continue
            proof.update(lift=lift,refused=refused)
            return p,data,proof
    raise ValueError(('no physical realization',refused[:2],refused[-1:]))
