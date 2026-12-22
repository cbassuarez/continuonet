"""Let a written part become a local, finger-checked continuation."""
import math
import numpy as np
import figures,cadence9,poly10,group15
from keybed import MS

def scale(s):
    letters=[(m+figures.accidental(name,s.sig))%12 for m,name in zip(figures.NAT,figures.LET)]
    j=figures.LET.index(s.bass[0]);letters[j]=s.b%12
    for n,pc in s.degrees.items():letters[(j+n-1)%7]=pc
    return tuple(sorted(set(letters)))

def admit(player,i,row,events,start,held,idx):
    e=player.env;s,t=e.sl[i:i+2];kb=player.kb
    a,b=player.a,player.b;d=b-a
    home=player.lead21
    path=row['pitches'];bind=row['kind']=='landing'
    played=path[:-1]if bind else path
    if len(played)<2 or played[0]!=home:return
    rank=e.path[i].index(home)
    positions=e.path[i+1]
    other=set(player.support21)-{home}
    reserved={t.b}
    if t.event in e.extra:reserved.add(t.b+12)
    if bind:
        dest=path[-1]
        # A prepared dissonance cannot simultaneously depart into a new
        # part. A cadential step may serve both purposes only if identical.
        if played[-1] in e.carry[i+1]:return
        if played[-1] in e.leave[i] and not any(
                (m,n)==(played[-1],dest) for role,r,m,n in player.promised21):return
        if (dest not in positions or dest in other or dest in reserved or dest in e.carry[i+1]
            or dest==played[-1] or getattr(t,'terminal',False)):return
        if any(m==dest and kb.down(m,a)for m in other):return
    width=kb.sec(d)
    # Keep the chosen attack or the already held finger. Subdivisions come
    # from the source. A small breath before the next key comes from the hand.
    ts=[a+round(d*f)for f in row['times']]
    ts[0]=start
    if group15.even(ts[:len(played)],b) or group15.regular(ts[:len(played)],b):return
    if min(y-x for x,y in zip(ts,ts[1:]))<kb.ticks(.083):return
    first=held
    banned=cadence9.excluded(s)
    need=e.enter[i+1]|reserved
    support=set(player.support21)
    if home in e.leave[i] and played[-1]!=home:return
    if any(x in other for x in played):return
    release=int(a+round(row.get('release',1.)*d))
    out=[];previous={};mass=0
    for j,m in enumerate(played):
        if m<=s.b+12*(s.event in e.extra)or m>84 or m%12 in banned:return
        if max(other|{m})-min(other|{m})>12:return
        if (m%12 not in s.pcs and
                (j==0 or j+1>=len(path) or max(abs(m-path[j-1]),abs(m-path[j+1]))>2)):return
        x=ts[j]
        if j+1<len(played):
            stop=ts[j+1]-kb.ticks(.014 if e.organ else .023)
        else:
            stop=min(b,release)
            if m in positions and m not in need and stop>=b-kb.ticks(.06):stop=b
            elif m in need or bind and m==path[-1]:stop=min(stop,b-kb.ticks(.061))
            elif stop>=b:stop=b-kb.ticks(.015 if e.organ else .034)
            if bind:
                if m in need:return
                stop=b-min(48,kb.ticks(.024))
            if home in e.leave[i]:stop=b
        if m%12 not in s.pcs:
            # A diminution may cross a weak beat by step, but never sit
            # on an opposing third or replace a written dissonance.
            if (m-s.b)%12 in (3,4)and (3 in s.degrees or 4 in s.degrees):return
            if kb.sec(stop-x)>.335:return
            if kb.sec(stop-x)>.19 and any((m-z)%12 in (1,11)for z in other|{s.b}):return
        if stop-x<kb.ticks(.048):return
        if home==m:mass+=stop-x
        old=kb.keys.get(m)
        if not(j==0 and first):
            if m in previous:
                q,u=previous[m]
                if x<max(q+kb.ticks(.149),u+kb.ticks(.051)):return
            elif old is not None and kb.abs(x)<max(old['onset']+147*MS,old['off']+50*MS):return
        previous[m]=(x,stop)
        out.append((x,stop,m,'R','period',True))
    if home%12 in s.must and mass<.207*d:return
    if bind and path[-1]in previous:
        x,u=previous[path[-1]]
        if b<max(x+kb.ticks(.15),u+kb.ticks(.052)):return
    return out,ts,rank

def realize(player,i,events,quiet):
    if quiet or i in player.omit or i+1>=len(player.env.sl):return
    e=player.env;s,t=e.sl[i:i+2];kb=player.kb
    u,v=e.path[i:i+2];m=player.lead21
    if m not in u or m in e.carry[i] or getattr(s,'hemi',0)or getattr(s,'terminal',False):return
    if any(h=='R'and k in ('strand','ornament','tremolo','head') for x,y,z,h,k,r in events):return
    if kb.sec(player.b-player.a)<.27:return
    active=next((x for x in player.held if x['m']==m and x['u']>player.a),None)
    idx=next((j for j,(x,y,z,h,k,r)in enumerate(events)if z==m and h=='R'),None)
    if active is None and idx is None:return
    start=player.a if active else events[idx][0]
    if start-player.a>kb.ticks(.17):return
    from period_lines import propose
    old=player.frame21
    src=old.line()if old else ()
    approved={}
    def admissible(q):
        info=admit(player,i,q,events,start,active,idx)
        if info:
            approved[q['template']]=info
            return True
        return False
    steps=propose(list(src),m,sorted(set(v)),seconds=kb.sec(player.b-player.a),
        limit=12,bass=s.b,next_bass=t.b,role=s.role,scale_pcs=scale(s),
        relative_duration=s.d/e.sl[i-1].d if i else None,admissible=admissible)
    candidates=[(q,approved.get(q.get('template')))for q in steps]
    if not candidates:return
    # Decide motion versus stillness first. More playable templates should
    # not, by their mere number, cause more movement.
    prob=np.array([row['mass'] for row,info in candidates],float)
    cue=player.detail21['move']
    for j,(q,ans)in enumerate(candidates):
        if ans is not None:
            prob[j]*=min(1.75,max(.6,math.sqrt(cue/.1)))
    if not prob.sum():return
    prob/=prob.sum()
    rng=np.random.default_rng([player.seed,i,21145,player.variant21])
    j=int(rng.choice(len(prob),p=prob))
    chosen,answer=candidates[j]
    player.log[-1]['period_offer']=dict(eligible=len(candidates)-1,
        mass=round(float(sum(p for p,(q,a)in zip(prob,candidates)if a)),6),selected=chosen['kind'])
    if answer is None:return
    out,on,rank=answer
    bound=chosen['kind']=='landing'
    result=list(events)
    if idx is not None:result.pop(idx)
    if active:
        _,stop,_,_,_,_=out.pop(0)
        active.update(u=stop,off=kb.abs(stop))
    result+=out
    path=chosen['pitches']
    if bound:player.due=(v.index(path[-1]),path[-1])
    player.log[-1].update(action='bind' if bound else 'period',rank=rank,type='period',keys=path,
              onsets=on,steps=poly10.contour(path),period=dict(template=chosen['template'],support=chosen['support'],
              kind=chosen['kind'],source_times=list(chosen['times'])))
    return result
