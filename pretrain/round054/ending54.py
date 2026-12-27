"""Give the last sounding harmony an interior, without moving the resolution."""
from . import flow54
MODES=('plain','spread','neighbor','flourish','combined')

def finish(p,i,events,skip):
    _,mode=flow54.intent.get()
    if skip or mode in (None,'plain') or i!=len(p.env.sl)-1:return events
    import poly10,cadence9,grips04
    e,kb=p.env,p.kb
    s=e.sl[i]
    if (s.part or s.role not in ('53','_') or getattr(s,'open_fifth',False) or
        len(e.parts[s.event])!=1 or i in p.omit or getattr(s,'hemi',0)):return events
    grip=tuple(e.path[i])
    fresh={m:(a,b,m,h,k,v) for a,b,m,h,k,v in events if h=='R'}
    if len(fresh)!=sum(h=='R' for a,b,m,h,k,v in events):return events
    if not fresh or set(fresh)-set(grip) or any(n[4] not in ('place','spread','resolution') for n in fresh.values()):
        return events
    held=[n for n in p.held if n['u']>p.a]
    if {n['m'] for n in held}|set(fresh)!=set(grip):return events
    first=max(n[0] for n in fresh.values())
    last=min([n[1] for n in fresh.values()]+[n['u'] for n in held]+
             [n[1] for n in events if n[4]=='bass'])
    if mode=='spread':
        from .spread54 import spread
        return spread(p,i,events,grip,fresh,held,last)
    space=kb.sec(last-first)
    if space<dict(neighbor=.51,flourish=.98,combined=1.63)[mode]:return events
    # Let the resolution itself speak, then leave the final grip to decay.
    tick=kb.ticks
    lead=min(.37,max(.215,space*.155))
    start=first+tick(lead)
    rank=2
    m=grip[rank]
    if m not in fresh:return events
    allowed=poly10.scale(s,m,1)
    for direction in (1,-1):
        aux=allowed.get(direction)
        if (not aux or aux<=grip[1] or aux>min(84,grip[0]+12) or abs(aux-m)>2
            or aux%12 in set(s.pcs)|set(cadence9.excluded(s))):continue
        if mode=='combined':
            if len(fresh)!=3:continue
            # The first descent starts at the middle voice after the opening chord.
            # A wave collects the two lower fingers under the closing shake.
            beats=10 if space>=2.48 else 6
            seq=[grip[k%4 if k%4<3 else 1] for k in range(3,3+beats)]
            if seq[-1]!=grip[0]:raise ValueError('Unclosed cycle')
            seq+=[grip[1],m,aux,m,aux,m]
            n=len(seq)-1
            dt=min(.144,(space-lead-.36)/n)
        else:
            n=1 if mode=='neighbor' else (7 if space>=1.6 else 5)
            seq=[aux if j%2==0 else m for j in range(n+1)]
            dt=min(.128 if mode=='neighbor' else .117,(space-lead-.26)/n)
        if dt<.088:continue
        times=[start+tick(dt*(j+.095*(j/n)**3)) for j in range(n+1)]
        if kb.sec(last-times[-1])<.175:continue
        moving=set(seq)&set(fresh)
        trial=[]
        for a,b,k,h,kind,v in events:
            if h=='R' and k in moving:
                b=min(b,start-tick(.063 if mode=='combined' else .016))
            trial.append((a,b,k,h,kind,v))
        for j,(t,k) in enumerate(zip(times,seq,strict=True)):
            nxt=next((u for x,u in zip(seq[j+1:],times[j+1:]) if x==k),None)
            if nxt is None and k in moving:
                u=fresh[k][1]
            else:
                ornament=mode!='combined' or j>=len(seq)-5
                u=times[j+1]-tick(.015) if ornament else t+tick(dt*1.68)
                if nxt:u=min(u,nxt-tick(.056))
            trial.append((t,u,k,'R','ornament',True))
        if (all(b>a for a,b,*_ in trial) and grips04.feasible(p,i,trial)):
            p.log[-1]['ending54']=dict(mode=mode,principal=m,aux=aux,times=times,pitches=seq,
                first=first,ring=last-times[-1],original=sorted([a,b,k] for a,b,k,*_ in fresh.values()))
            return trial
    return events
