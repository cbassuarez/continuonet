"""Place a stationary seventh while the bass and its other voices still meet."""
def prepare(p,i,events):
    from .plan69 import choice
    plan=choice.get()
    selected=plan.get('prepare')
    if not selected:return events
    if i==selected[0]+1 and plan.get('spread'):
        # A slightly earlier contact can round the shared lag of the next
        # spread to an adjacent tick. Keep the attacks already planned for
        # that grip if the player can still reach every one.
        positions=sorted((m,j,t) for j,(t,u,m,h,k,v)in enumerate(events)if h=='R'and k=='spread')
        wanted=sorted(plan['spread'])
        if len(positions)!=len(wanted):return events
        trial=events.copy()
        for (m,j,t),(key,scheduled) in zip(positions,wanted,strict=True):
            if m!=key or abs(t-scheduled)>1:return events
            trial[j]=(scheduled,*events[j][1:])
        if trial==events:return events
        import grips04
        return trial if grips04.feasible(p,i,trial)else events
    if selected[0]!=i:return events
    sl=p.env.sl
    if i+1>=len(sl):return events
    s,b=sl[i:i+2]
    if (s.part or b.part or s.b!=b.b+1 or s.role!='7' or
            set(s.degrees)!={7,6,3} or set(b.degrees)!={8,5,3} or
            s.degrees[7]!=b.b%12 or b.degrees[8]!=b.b%12):return events
    path=p.env.path
    keys=path[i]
    common=[m for m in keys if m%12==b.b%12 and m in path[i+1]]
    if len(common)!=1 or len(set(keys))!=3:return events
    m=common[0]
    if any(n['u']>p.a for n in p.held):return events
    bass=[u for a,u,x,h,k,v in events if h=='L'and k=='bass'and x==s.b and a==p.a]
    hits=[(j,a,u,k)for j,(a,u,x,h,k,v) in enumerate(events) if h=='R'and x==m]
    if len(bass)!=1 or len(hits)!=1:return events
    idx,t,u,k=hits[0]
    # Advance a single late division. Keep turns, spreads, suspensions,
    # held notes and an earlier complete voicing exactly where they are.
    if k!='division' or u!=p.b or t<bass[0] or t!=selected[1]:return events
    kb=p.kb
    upper=[(a,y,x)for a,y,x,h,kind,v in events if h=='R'and x!=m]
    bound=bass[0]
    need=kb.ticks(.081)+1
    new=bound-need
    if new<=p.a or t-new>kb.ticks(.300):return events
    if sorted(x for a,y,x in upper if a<=new and y>=bound)!=sorted(set(keys)-{m}):return events
    if any(new<a<bound or new<y<bound for a,y,x in upper):return events
    if any(new<=p.a+int(phase*(p.b-p.a))<t for phase in (.18,.82,.84)):return events
    import grips04
    trial=events.copy()
    trial[idx]=(new,*events[idx][1:])
    if not grips04.feasible(p,i,trial):return events
    p.log[-1]['meet69']=dict(pitch=m,original=t,played=new,release=bound)
    return trial
