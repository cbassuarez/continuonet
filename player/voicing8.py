"""Condition the grip posterior of one unplayed variation on its upper line."""
import numpy as np
from keybed import tick
import decisions as dc,voices

def refine(env,kb,j,line,seed,protect,window=None):
    if getattr(env,'reading',False):return
    if not kb.memory.enabled or not line:return
    first=env.parts[j*env.n][0]
    last=env.parts[(j+1)*env.n-1][-1]
    if window:first,last,bar=window
    if getattr(kb,'right',None) and kb.right.due:
        # A pickup in the previous bar has already committed the first landing.
        return
    base=env.qlen*j
    grips,edges,initial=env.graph
    plan=kb.memory.log[j]
    choices=plan['choices']
    alphas=[]
    # The preceding grip is committed. Condition on the planned first grip
    # after this variation too, to preserve a feasible boundary on both sides.
    if first:
        z=edges[first-1][grips[first-1].index(env.path[first-1])].copy()
    else:z=initial.copy()
    for i in range(first,last+1):
        s=env.sl[i];a=s.t-base
        if i>first:z=alphas[-1]@edges[i-1]
        phrase=[p for t,u,p in line if a-1e-6<=t<a+s.d-1e-6]
        choice=next(c for c in choices if c['end']>a+1e-6)
        remembered=choice['source_notes']
        m=next((p for p,t,b in remembered if a-1.e-6<=choice['start']+t<a+s.d),None)
        if choice['action'] not in ('retain','contour','vary'):m=None
        cost=[]
        old=env.path[i]
        # A broad preference for the previous sampled path keeps the
        # learned register and inner motion. Match an exposed memory where
        # possible and price how much of a new contour the hand would lose.
        anchor=phrase[0] if phrase else 0
        if i+1<len(env.sl) and voices.targets(s,env.sl[i+1]) and phrase:anchor=phrase[-1]
        up=min(6,max(phrase)-anchor) if phrase else 0
        down=min(6,anchor-min(phrase)) if phrase else 0
        for v in grips[i]:
            lo,mid,top=v
            c=.088*sum(abs(a-b) for a,b in zip(old,v))+.32*(v!=old)
            if len(phrase)>1:
                c+=.40*(max(0,top+up-lo-12)+max(0,mid+1-top+down))
                c+=.26*max(0,6-(lo+12-mid))
            if m is not None:c+=.48*min(9,abs(top-m))
            if i==first and first:
                # A key that must arrive on the boundary must be free.
                for p,q in voices.targets(env.sl[i-1],s):
                    if any(x%12==q and kb.down(x,tick(s.t)) for x in v):c+=40
            if hasattr(kb.right,'price18'):c+=kb.right.price18(i,v,choice,first)
            cost.append(c)
        z=z*np.exp(-np.asarray(cost))
        alphas.append(z/z.sum())
    z=alphas[-1]
    if last+1<len(env.sl):z=z*edges[last][:,grips[last+1].index(env.path[last+1])]
    rng=np.random.default_rng(np.random.SeedSequence([seed,j,216]+([bar] if window else [])))
    k=dc.draw(z,rng)
    proposal=[grips[last][k]]
    for i in range(last-1,first-1,-1):
        k=dc.draw(alphas[i-first]*edges[i][:,k],rng)
        proposal.append(grips[i][k])
    proposal.reverse()
    # Recompute obligations in the short affected neighbourhood. Reject
    # any change that would require editing an already played note.
    a=max(0,first-3);b=min(last+4,len(env.sl))
    path=env.path[a:first]+proposal+env.path[last+1:b]
    enter,leave,carry,audit=protect(env.sl[a:b],path)
    if (audit['parallels'] or audit['unprepared'] or
        any(r[-1] is None for r in audit['required_motion'])):return
    if first and leave[first-1-a]!=env.leave[first-1]:return
    if first>1 and leave[first-2-a]!=env.leave[first-2]:return
    if any(not kb.down(m,tick(env.sl[first].t)) for m in carry[first-a]):return
    plan['revoiced']=plan.get('revoiced',0)+sum(u!=v for u,v in zip(env.path[first:last+1],proposal))
    env.path[first:last+1]=proposal
    for i in range(first,min(last+2,len(env.sl))):
        env.enter[i]=enter[i-a];env.leave[i]=leave[i-a];env.carry[i]=carry[i-a]
