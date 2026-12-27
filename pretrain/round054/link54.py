"""Bridge one changing bar with the same finger's pitch amid sustained parts."""
from . import flow54,change54

def offer(p,i,events,skip):
    request,_=flow54.intent.get()
    if not request or request['mode']!='elide' or skip:return events
    e,kb=p.env,p.kb
    s=e.sl[i]
    j=s.event
    start=request['event']
    if j not in (start,start+1) or s.part or len(e.parts[j])!=1:return events
    if i in p.omit or getattr(s,'hemi',0) or getattr(s,'sixth19',None):return events
    import grips04
    def locate(m):
        ids=[k for k,r in enumerate(events) if r[3]=='R' and r[2]==m]
        if len(ids)==1 and events[ids[0]][4] in ('place','spread') and m not in e.leave[i]|e.enter[i]|e.carry[i]:
            return ids[0]
    if j==start:
        t=e.sl[i+1]
        if not (s.b!=t.b and t.beat==0) or s.d<.75:return events
        left,right=e.path[i:i+2]
        pitches=sorted(set(left)&set(right),reverse=True)
        candidates=(change54.common(left,right,s,t) if request['bridge']=='neighbor'
                    else ((m,m) for m in pitches))
        for m,x in candidates:
            n=locate(m)
            if n is None or m in e.enter[i+1]|e.carry[i+1]:continue
            rank=left.index(m)
            if right.index(m)!=rank:continue
            if x!=m and (x<=max(s.b,t.b) or
                    any(max(x-m,m-x)>abs(m-z) for z in set(left+right)-{m})):continue
            a,b,m,h,k,r=events[n]
            aux=x!=m
            strike=p.b-kb.ticks(.097 if aux else .120)
            off=strike-kb.ticks(.018 if aux else .070)
            if kb.sec(off-a)<.24 or b<off-kb.ticks(.18):continue
            trial=events.copy()
            trial[n]=(a,off,m,h,k,r)
            trial.append((strike,p.b if aux else p.b-kb.ticks(.037),x,'R','ornament',True))
            if not grips04.feasible(p,i,trial):continue
            p.log[-1]['departure54']=dict(kind=request['bridge'],host=a,m=m,leftPitch=x,
                                         left=strike,rank=rank,bar=p.b)
            return trial
    else:
        link=p.log[-2].get('departure54')
        if not link:return events
        m,x=link['m'],link['leftPitch']
        n=locate(m)
        if n is None:return events
        a,b,m,h,k,r=events[n]
        t=p.a+kb.ticks(.062)
        if kb.sec(b-t)<.24 or a>t+kb.ticks(.09):return events
        trial=events.copy()
        trial[n]=(t,b,m,h,k,r)
        if not grips04.feasible(p,i,trial):return events
        if x!=m:
            if not kb.down(x,p.a):return events
            kb.extend(x,p.a,t-kb.ticks(.016))
        p.log[-1]['arrival54']=dict(link,returned=t)
        return trial
    return events


def verify(p,notes,ms,physical):
    from r029.join29 import require
    left=[r for r in p['voicelines'] if 'departure54' in r]
    right=[r for r in p['voicelines'] if 'arrival54' in r]
    require(len(left)==len(right)==1 and right[0]['slot']==left[0]['slot']+1,'no two-sided elision')
    s=right[0]['arrival54']
    t,u,a,m,x=s['left'],s['returned'],s['bar'],s['m'],s['leftPitch']
    down={(t,m):b for t,b,m,h in notes if h==2}
    z=down.get((t,x))
    require(z is not None and s['host']<t<a<u and (u,m) in down and (s['host'],m) in down,'missing crossing')
    require(ms(t,u)<=260 and (a<z<u if x!=m else z<a and ms(z,u)>=49),'no link')
    require(not any(t<k<u and q in (x,m) for k,q in down),'intervening key')
    require(any(k==a and h==0 for k,b,q,h in notes),'no new bass')
    if physical is not None:
        require(all((k,down[k,q],q) in physical for k,q in ((s['host'],m),(t,x),(u,m))),'projected out')
    return dict(s,off=z,lead_ms=ms(z,u),post_ms=ms(a,u))
