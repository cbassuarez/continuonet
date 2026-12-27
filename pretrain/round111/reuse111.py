"""Bound immutable calculations on an exact score, clock and finger constraints."""
from functools import lru_cache

@lru_cache(maxsize=256)
def hand(side,rows,tempo,ppq):
    import fingers15 as base,keyaudit
    result,err=base._hand(side,rows,keyaudit.clock(tempo),1000*int(ppq))
    if err:
        return None,(tuple(err['attack']),err['reason'],tuple(tuple(q)for q in err['notes']))
    return tuple(r['finger']for r in result),None

def witness(side,rows,tempo,ppq):
    from fingers15 import _failure
    fingers,bad=hand(side,tuple(rows),tempo,ppq)
    if bad:return [],_failure(side,*bad)
    return [dict(tick=a,end=b,pitch=p,track=h,hand=side,finger=f)
        for (a,b,p,h),f in zip(rows,fingers,strict=True)],None

@lru_cache(maxsize=192)
def releases(notes,tempo,ppq,protected,cut,minimum):
    from fingers15 import compute_releases
    out=compute_releases(notes,tempo,ppq,protected,cut,dict(minimum))
    if out is not None:return tuple(out)

@lru_cache(maxsize=4096)
def timing(ps,bound,actual,written,width,span,d,tempo,pcs,mpb):
    from keybed import P
    dur=width/d*span
    on=[0.]+[span-dur+u*dur/(tempo*width) for u in actual[1:]]
    total=sum(written)
    if total and len(written)==len(on)-int(bound):
        gaps=[dur*x/total for x in written]
        if min(gaps)>.090 and all(q%12 in pcs or z<(.198 if bound and j==len(gaps)-1 else .258)
                 for j,(q,z) in enumerate(zip(ps,gaps))):
            on=[0.]+[span-dur+sum(gaps[:j]) for j in range(1,len(on))]
    if bound:on[-1]=span
    return tuple(on),tuple(round(x*1000000*P/mpb)for x in on)
