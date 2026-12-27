"""Cross a bar without restarting a running texture. One bridge in a playing span."""
import cadence9,poly10

def common(left,right,s,t):
    for m in sorted(set(left)&set(right),reverse=True):
        # Seek an upper neighbor first. Neither slot may hear a false third.
        for direction in (1,-1):
            x=poly10.scale(s,m,1).get(direction)
            if (x is None or poly10.scale(t,m,1).get(direction)!=x or
                x in left or x in right or x>84 or x<48 or abs(x-m)>2 or
                any(x%12 in cadence9.excluded(a) or x%12 in a.pcs for a in (s,t))):continue
            yield m,x

def departure(p,i,times,pitches,mode):
    s,t=p.env.sl[i:i+2]
    if t.beat or s.b==t.b:return
    before,after=p.env.path[i:i+2]
    def ok(m,k):
        return (pitches[-k-1]!=m and abs(pitches[-k-1]-m)<=9 and set(before)<=set(pitches[:-k]))
    if mode=='repeat':
        for m in sorted(set(before)&set(after),key=lambda n:abs(n-pitches[-1])):
            if not ok(m,1):continue
            t0=p.b-p.kb.ticks(.120)
            if p.kb.sec(t0-times[-2])<.079:continue
            pitches[-1],times[-1]=m,t0
            return dict(kind=mode,m=m,left=times[-1],leftPitch=m)
    if mode=='neighbor':
        for m,x in common(before,after,s,t):
            if not ok(m,2):continue
            t0=p.b-p.kb.ticks(.218)
            if p.kb.sec(t0-times[-3])<.079:continue
            pitches[-2:]=[m,x]
            times[-2:]=[t0,p.b-p.kb.ticks(.097)]
            return dict(kind=mode,m=m,left=times[-1],leftPitch=x,host=times[-2])

def shape(p,part,outgoing):
    kb=p.kb
    if outgoing:
        if outgoing['kind']=='neighbor':
            a,_,m,h,k,b=part[-2]
            part[-2]=(a,part[-1][0]-kb.ticks(.015),m,h,k,b)
            t,_,x,h,k,b=part[-1]
            part[-1]=(t,p.b,x,h,'ornament',b)
        else:
            a,_,m,h,k,b=part[-1]
            part[-1]=(a,p.b-kb.ticks(.037),m,h,k,b)
    return part

def arrival(p,cycle,times,link):
    m=link['m']
    candidates=[cycle[k:]+cycle[:k] for k,v in enumerate(cycle) if v==m]
    if not candidates:return
    # Avoid immediately vaulting over the repeated note on its way home.
    k=min(candidates,key=lambda row:abs(row[1]-m))
    # Absorb the phase difference across the whole cell, never through a rush
    # of compressed attacks at the first note after the bass.
    for j in range(min(5,len(times))):
        times[j]+=p.kb.ticks(.062*(1-j/5))
    return k
