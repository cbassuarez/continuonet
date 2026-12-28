"""Development comparison of conditional choices versus a full score change."""
from math import log
import placement169 as bar169
def review(p,i,options,count,hist,j,w,sig,stay,f,before,best,full):
    if (tuple(sig)!=(3,4)or w!=960 or p.b-p.a!=len(before)*w or
          (best and not full)or i in p.meter_mask or i in p.hide_rhythm or not p.depth):
        return best,set()
    prior=bar169.earlier(p,j,w,len(before))
    if not prior:return best,set()
    old=bar169.adjustment(j,hist,prior,before)
    new=[];added=set()
    for score,trial,edits,family,off,after,gain in options:
        net=score-log(count[family,off])-stay-1.08+.38*f
        if not full and (any(a<p.a for m,a,out,t,u in edits)
                or not any(z[1]and old!=now and (z[1]==now[1]or z[0]==now[0])
                      for z,old,now in zip(prior,before,after,strict=True))):continue
        support=bar169.adjustment(j,hist,prior,after)
        effective=net+.83*(support-old)
        if effective>0:
            new.append((effective,trial,edits,family,after,gain))
            if net<=0:added.add(id(trial))
    return new,added
