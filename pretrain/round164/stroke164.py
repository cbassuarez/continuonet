"""Sweep through a compact grip, lift clear and answer with the same fingers free."""
from math import ceil
from r029.join29 import require

U=960000

def available(f,keys,mpb,a,b):
    if f['mode']!='wave' or f.get('brush69')or f.get('rest69')or f.get('ring160'):return
    t=f['times'];seq=f['pitches']
    if len(t)<18 or len(keys)!=3 or len(set(m%12 for m in keys))!=3:return
    if not 3<=min(y-x for x,y in zip(keys,keys[1:])) or keys[2]-keys[0]>9:return
    points=[a+int(q*(b-a))for q in (.18,.82,.84)]
    blocked={t0 for t0,*_ in f['draws62']+f['extra62']}
    saved={u for r in f['ring66']if 'edits'in r for u in t[r['index']-2:r['index']+1]}
    for n,lo,hi in ((9,602,790),(6,452,598)):
        for j in range(4,len(seq)-n-7):
            k=j+n
            width=(t[k-1]-t[j])*mpb/U
            if not lo<=width<=hi:continue
            if any(t[j]<=g<=t[k]for g in points)or any(u in saved for u in t[j:k]):continue
            if any(t[j-1]<=u<=t[k+(4 if n==9 else 1)]for u in blocked):continue
            if not set(seq[j:k])<=set(seq[:j]+list(keys)+seq[k:]):continue
            for which in (0,1):
                m=keys[-1]if which else keys[0]
                if not all(0<abs(m-s)<=9 for s in (seq[j-1],seq[k])):continue
                yield [j,n,which]

def original(f,j,n,mpb):
    # No inserted partners, interior register changes, earlier brushed
    # keys or longer spread edits here. The original gate is recoverable.
    t=f['times'];seq=f['pitches']
    for k in range(j,j+n):
        off=t[k]+round(f['gate']*(t[k+1]-t[k]))
        again=next((q for q in range(k+1,k+4)if seq[q]==seq[k]),None)
        if again is not None:off=min(off,t[again]-round(56*U/mpb))
        yield t[k],off,seq[k]

def figures(seed,event,window,times,keys,mpb):
    from r059.free59 import brush
    j,n,which=window
    order=list(keys)if not which else list(reversed(keys))
    start,stop=times[j],times[j+n-1]
    # Apportion the old elapsed interval between two audible spreads and
    # one or two complete lifts. Retain each stroke's internal asymmetry.
    pattern=brush(seed,event,order)
    count=2 if n==9 else 1
    gaps=[v[1]-u[1]for u,v in zip(pattern,pattern[1:])]
    widths=[sum(gaps[:2]),gaps[2]]+([gaps[5]]if count==2 else [])+[sum(gaps[3:5])]
    free=(stop-start)*mpb/U-150*len(widths)
    lengths=[150+free*w/sum(widths)for w in widths]
    ds=[]
    for i,d in enumerate(lengths):
        k=0 if i==0 else 3
        if 0<i<len(lengths)-1:ds.append(d)
        else:
            early=d*gaps[k]/widths[i]
            ds.extend([early,d-early])
    on=[start+round(sum(ds[:i])*U/mpb)for i in range(len(ds)+1)]
    if on[-1]!=stop:return
    ring=ceil(32*U/mpb)
    reset=ceil(56*U/mpb)
    lead=order+([order[-1]]if count==2 else [])+order[::-1]
    extra=[[on[3],m]for m in order[:2]]if count==2 else []
    notes=[]
    for i,m in enumerate(order):
        tail=pattern[i][2]-pattern[2][1]
        until=min(on[3]-reset,on[2]+round(tail*U/mpb))
        notes.append((on[i],until,m))
    if count==2:
        # A real block, with all three fingers off before starting back.
        for i,m in enumerate(order):
            tail=pattern[3+i][2]-pattern[5][1]
            notes.append((on[3],min(on[4]-reset,on[3]+round(tail*U/mpb)),m))
    return on,lead,extra,notes,ring,reset

def propose(seed,event,f,window,keys,mpb,notes,a,b):
    j,n,which=window
    xs=f['times'];lo=xs[j];hi=xs[j+n-1]
    orig=sorted(original(f,j,n,mpb))
    if sorted(z for z in notes if lo<=z[0]<=hi)!=orig:return
    pattern=figures(seed,event,window,xs,keys,mpb)
    if not pattern:return
    on,lead,extra,strokes,ring,reset=pattern
    # A return may ring longer than a measured lift between two strokes.
    for t,m in zip(on[-3:],lead[-3:],strict=True):
        again=min((u for u,v,x in notes if u>hi and x==m),default=b)
        end=min(hi+round(95*U/mpb),again-reset)
        strokes.append((t,end,m))
    if any(min(u for t,u,m in strokes[k:k+3])<strokes[k+2][0]+ring for k in range(0,n,3)):return
    for t,u,m in notes:
        if t<lo:
            if m in keys and u+reset>on[lead.index(m)]:return
            if u>on[2]:return
    # Check the two surrounding pairs of intervals as well as the new pulse.
    left=[xs[j-1]]+on+[xs[j+n]]
    gs=[(v-u)*mpb/U for u,v in zip(left,left[1:])]
    if min(gs)<=60 or max(gs)>236 or min(u+v for u,v in zip(gs,gs[1:]))<146:return
    pitches=f['pitches']
    live=xs[:j]+on+xs[j+n:]
    shape=pitches[:j]+lead+pitches[j+n:]
    fresh=sorted(f['extra62']+extra)
    if set(shape)!=set(pitches):return
    ranks=''.join(str(keys.index(m))if m in keys else '-'for m in shape)
    edited=dict(f,times=live,pitches=shape,extra62=fresh,ranks=ranks,tail64=shape[-17:],
                reply164=dict(window=window,before=xs[j:j+n],original=pitches[j:j+n]))
    after=sorted([z for z in notes if not lo<=z[0]<=hi]+strokes)
    def sounding(rows,at):return sorted(m for t,u,m in rows if t<=at<u)
    if any(sounding(notes,z)!=sounding(after,z)for z in (a+int(q*(b-a))for q in (.18,.82,.84))):return
    return edited,after

def undo(f,keys):
    mark=f['reply164']
    j,n,d=mark['window']
    k=7 if n==9 else 6
    require(type(j)is int and type(n)is int and type(d)is int and n in (6,9)and d in (0,1)
            and 4<=j<=len(f['times'])-k-8,'bad return location')
    require(len(mark['before'])==len(mark['original'])==n and
            f['times'][j]==mark['before'][0] and f['times'][j+k-1]==mark['before'][-1],'moved sweep edge')
    t=f['times'][:j]+mark['before']+f['times'][j+k:]
    seq=f['pitches'][:j]+mark['original']+f['pitches'][j+k:]
    require(all(x<y for x,y in zip(t,t[1:])),'unsorted sweeping gesture')
    extras=[row for row in f['extra62']if row[0]!=f['times'][j+3]]
    old=dict(f,times=t,pitches=seq,extra62=extras,tail64=seq[-17:],
             ranks=''.join(str(keys.index(m))if m in keys else '-'for m in seq))
    del old['reply164']
    return old

def audit(seed,event,f,notes,keys,mpb,a,b,repeats):
    before=undo(f,keys)
    mark=f['reply164']
    w=mark['window']
    require(w in available(before,keys,mpb,a,b),'unavailable return')
    j,n,d=w
    lo,hi=mark['before'][0],mark['before'][-1]
    now=sorted((t,u,m)for t,u,m,h in notes if h==2 and a<=t<b)
    old=sorted([z for z in now if not lo<=z[0]<=hi]+list(original(before,j,n,mpb)))
    require(propose(seed,event,before,w,keys,mpb,old,a,b)==(f,now),'unheard release or brush')
    for k in ([2,3]if n==9 else [2]):
        time=f['times'][j+k]
        nxt=f['times'][j+k+1]
        group=[z for z in now if time-236*U/mpb<=z[0]<=time]
        require((nxt-max(u for t,u,m in group))*mpb/U>=55,'incomplete lift')
        repeats.add((time,f['pitches'][j+k]))
    return before,[(t,u,m,2)for t,u,m in old]
