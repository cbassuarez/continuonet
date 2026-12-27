"""Attribute a complete recovered figure by hearing the played parts separately."""
from collections import Counter
from itertools import accumulate

import ornament11


def heard(row,keys,grip,begin,end):
    # Reconstruct from observed voice tracks and key contacts. Do not take the
    # pitch, rank, family, timing or length from the requested gesture.
    if row.get('type')!='return40':
        return
    strikes=row.get('strikes',())
    moving=[r for r,part in enumerate(strikes) if len(part)>1]
    if len(strikes)!=len(grip) or len(moving)!=1:return
    parts=sorted(map(len,strikes))
    if parts[:2]!=[0,1] or parts[-1]<3:return
    entered=Counter((n['m'],n['a'],min(n['u'],end)) for n in keys
                    if n['hand']=='R' and begin<=n['a']<end)
    if entered!=Counter(tuple(n) for part in strikes for n in part):return
    rank=moving[0]
    path=strikes[rank]
    pitches=[p for p,_,_ in path]
    if pitches[0]!=pitches[-1] or pitches[0]!=grip[rank]:return
    if any(not (begin<=x<y<=end) for m,x,y in path):return
    if any(y>a or abs(k-m) not in (1,2)
           for (m,x,y),(k,a,b) in zip(path,path[1:])):return
    steps=list(accumulate((1 if k>m else -1 for m,k in zip(pitches,pitches[1:])),initial=0))
    if steps[-1]!=0:return
    # Same sign taxonomy and closed-line convention as choice20.detected.
    shape=ornament11.family(steps)
    family={'trill':1,'upper':2,'lower':2,'turn':3,'line':3}[shape]
    return dict(rank=rank,family=family,shape=shape,steps=steps)
