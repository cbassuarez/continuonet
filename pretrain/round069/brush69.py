"""A reversing three-stroke brush within a continuing figure, on the native keybed."""
from r059 import free59
from r029.join29 import require

MS=960000

def windows(times,seq,contacts,mpb,a,b):
    # Preserve the opening, the entire clock history for the next group,
    # any gesture at the bar, and every attack protected by the learned hand.
    marks=[a+int(q*(b-a))for q in (.18,.82,.84)]
    avoid=[row[0]for k in ('draws62','extra62')for row in contacts[k]]
    for j in range(3,len(times)-11):
        x,y,z=seq[j:j+3]
        if (not (x<y<z or x>y>z) or min(abs(y-x),abs(z-y))<3 or
                abs(z-x)>=12 or seq[j+8]!=z):continue
        span=(times[j+8]-times[j])*mpb/MS
        if not 750<=span<=920:continue
        if any(times[j-2]<=t<=times[j+10]for t in avoid):continue
        if any(times[j]<=t<times[j+9]for t in marks):continue
        order=seq[j:j+3]
        if not set(seq[j:j+9])<=set(seq[:j]+order+seq[j+9:]):continue
        yield j

def fit(seed,event,j,times,seq,mpb):
    """Keep both edges. Share the available time between attacks and actual key resets."""
    template=free59.brush(seed,event,seq[j:j+3])
    group=[int(v[0]) for v in template]
    raw=[v[1] for v in template]
    first=times[j]
    width=(times[j+8]-first)*mpb/MS
    bases=[149.,150.,149.,150.,149.]
    shares=[raw[v]-raw[u]for u,v in ((0,2),(2,3),(3,5),(5,6),(6,8))]
    extra=width-sum(bases)
    if extra<0:return
    spans=[base+extra*w/sum(shares) for base,w in zip(bases,shares,strict=True)]
    gaps=[]
    for k in range(3):
        if k:gaps.append(spans[k*2-1])
        length=spans[k*2]
        off=raw[3*k+1]-raw[3*k]
        one=length*off/shares[2*k]
        gaps.extend((one,length-one))
    def ticks(d):return round(d*MS/mpb)
    on=[first+ticks(sum(gaps[:k])) for k in range(9)]
    if on[-1]!=times[j+8]:return
    intervals=[(v-u)*mpb/MS for u,v in zip(on,on[1:])]
    if (min(intervals)<=60 or max(intervals)>236 or
        any(x+y<146 for x,y in zip(intervals,intervals[1:]))):return
    off=[]
    for k in (0,3):
        # Carry the original stagger of the three releases. The last
        # finger clears before it has to start the reversed sweep.
        for m in range(3):
            elapsed=template[k+m][2]-raw[k+2]
            end=min(on[k+2]+ticks(elapsed),on[k+3]-ticks(56.))
            off.append(end)
    # The last sweep can ring until the following attack needs the same key.
    for m in group[-3:]:
        next_at=next((t for t,v in zip(times[j+9:],seq[j+9:])if v==m),None)
        end=on[-1]+ticks(91.)
        if next_at is not None:end=min(end,next_at-ticks(55.))
        off.append(end)
    if any((v-on[k+2])*mpb/MS<32 for k in (0,3,6)for v in off[k:k+3]):return
    return on,off,group

def place(p,i,bass,f,part):
    """Try the brush before the keys are committed. Leave the original motion available."""
    from .plan69 import choice
    selection=choice.get().get('sweep')
    if not selection or selection[0]!=i or f['mode']!='wave' or f.get('rest69'):return part
    import grips04
    from r063.motor63 import clear_bass
    from r064.guide64 import voices
    mpb=p.kb.mpb
    event=p.env.sl[i].event
    times,seq=f['times'],f['pitches']
    for j in windows(times,seq,f,mpb,p.a,p.b):
        if j!=selection[1]:continue
        candidate=fit(p.env.seed,event,j,times,seq,mpb)
        if not candidate:continue
        on,off,group=candidate
        sl=slice(j,j+9)
        slots={t:k for k,t in enumerate(times[sl])}
        trial=[(on[slots[t]],off[slots[t]],group[slots[t]],h,kind,req)if t in slots else (t,u,m,h,kind,req)
               for t,u,m,h,kind,req in part]
        keys=p.env.path[i]
        if (voices(trial,keys,p.a,p.b)!=f['parts64']or not clear_bass(p,i,trial)or
                not grips04.feasible(p,i,bass+trial)):continue
        f['brush69']=dict(index=j,original=seq[sl],before=times[sl],release=off)
        f['pitches']=seq[:j]+group+seq[j+9:]
        f['times']=times[:j]+on+times[j+9:]
        f['tail64']=(f['tail64'][:-len(seq)]+f['pitches'])[-17:]
        f['ranks']=''.join(str(keys.index(m))if m in keys else '-' for m in f['pitches'])
        return trial
    return part

def verify(seed,event,f,earlier,notes,mpb,a,b,repeats):
    """Check both the musical plan and the exact nine contacts that realize the three strokes."""
    from r064 import guide64
    from r066 import hold66
    seq=f['pitches'];times=f['times']
    proposal=f
    mark=f.get('brush69')
    if mark:
        j=mark['index']
        require(not repeats and f['mode']=='wave' and not f.get('rest69') and 3<=j<=len(seq)-12,
                'unexpected repeated stroke')
        before=times[:j]+mark['before']+times[j+9:]
        shape=seq[:j]+mark['original']+seq[j+9:]
        require(len(shape)==len(before)==len(seq)==len(times)and
                j in windows(before,shape,f,mpb,a,b),'unplanned brush')
        expected=fit(seed,event,j,before,shape,mpb)
        require(expected is not None,'unreachable brush')
        on,off,group=expected
        require(times[j:j+9]==on and seq[j:j+9]==group and mark['release']==off,'wrong reversal')
        actual=sorted((t,u,m)for t,u,m,h in notes if h==2 and on[0]<=t<=on[-1])
        require(actual==list(zip(on,off,group,strict=True)),'lost brush')
        for k in (3,6):
            require((on[k]-on[k-1])*mpb/MS>=146 and
                    (on[k]-max(off[k-3:k]))*mpb/MS>=50,'incomplete lift')
            repeats.add((on[k-1],group[k-1]))
        old=[m for _,m in earlier[-17:]]
        require(f['tail64']==(old+seq)[-17:],'unheard brush memory')
        proposal=dict(f,times=before,pitches=shape,tail64=(old+shape)[-17:])
    guide64.verify(seed,event,proposal,earlier)
    hold66.verify(seed,event,f,notes,mpb,a,b)
