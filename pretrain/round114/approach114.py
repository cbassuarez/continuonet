"""Preserve the leading voice already planned ahead of a retained seventh."""
from r044 import back44
from r046 import lead46

def destination(e,i):
    if i+2>=len(e.sl):return
    a,b,c=e.sl[i:i+3]
    if (a.part or b.part or a.event+1!=b.event or b.event+1!=c.event or
            set(a.degrees)!={7,6,3} or set(b.degrees)!={8,5,3} or
            len(a.must)!=3 or len(b.must)!=3 or (a.b-b.b)%12!=1):return
    root=b.b%12
    quality=(b.degrees[3]-root)%12
    if quality not in (3,4)or b.degrees[5]!=(root+7)%12 or b.degrees[8]!=root:return
    y,z=e.initial[i+1:i+3]
    if {(m-root)%12 for m in y}!={0,quality,7}:return
    import cadence9
    if not cadence9.motions(b,c,y,z):return
    return dict(local_pc=root,degree='V'if quality==4 else'v'),{i:(y,z)}

def prepare(p,k,protect):
    # Ordinary preparation only. A more specific promise under rehearsal
    # has already named the destinations that must survive this pass.
    if not getattr(p,'windows113',None) or back44._active.get():return
    e=p.env
    if not any(v.get('passage113')and v.get('type')=='diminution'for v in p.log[:-1]):return
    for i in (k+2,k+1,k):
        proposal=destination(e,i)
        if not proposal:continue
        row,targets=proposal
        if i>k:
            # Choose a preceding inversion before an outstanding gesture can bind it.
            if k==i-1 and (p.due or p.log[-1].get('prior')):continue
            lead46._lead(e,i-1,protect,targets)
        if i>k+1:continue
        if i==k and (p.due or p.log[-1].get('prior')):continue
        # Reassert after the grip posterior changes and before the next projection.
        token=back44._active.set((targets,[]))
        try:
            back44.plan(e,i,row,protect)
        except ValueError:
            # back44 does not write until the entire route is legal.
            continue
        finally:back44._active.reset(token)
        p.log[-1]['reserved114']=i
