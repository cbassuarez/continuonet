"""Synthetic contact constraints. No score or MIDI export."""
from collections import Counter
from importlib.util import module_from_spec,spec_from_file_location
from itertools import product
from pathlib import Path
from types import SimpleNamespace as Box
import sys

HERE=Path(__file__).resolve().parent
spec=spec_from_file_location('checks25',HERE/'verify.py')
sys.modules['checks25']=module_from_spec(spec)
spec.loader.exec_module(sys.modules['checks25'])
from checks25 import api,lock,read,digest,save,substitution15
from r024.fixed24 import constrain


def hand(m,step,duration,bpm):
    ppq=960
    mpb=round(60000000/bpm)
    ticks=lambda seconds:round(seconds*ppq*1000000/mpb)
    sec=lambda width:width*mpb/(ppq*1000000)
    a=ppq
    b=a+round(duration*ppq)
    u=b+ppq
    attack=a+ticks(.040)
    # Two contacts are fixed before the new grip. The common pitch is above both moving lines.
    old=[(0,b,m+5,2),(0,a,m+8,2)]
    pinned=[dict(tick=x,end=y,pitch=p,track=h,hand='R',finger=f)
            for (x,y,p,h),f in zip(old,(3,5))]
    base=dict(fingering=dict(assignments=pinned))
    tempo=[(0,mpb)]
    assert substitution15.verify(old,tempo,ppq,pinned)
    k=Box(notes=[dict(a=attack,u=b,m=m,i=0,hand='R',kind='place')],ticks=ticks,sec=sec)
    e=Box(enter=[set(),set()],leave=[{m+7},set()],carry=[set(),{m+7}],
          path=[(m,m+5,m+7),(m-step,m+2,m+7)])
    r=Box(kb=k,a=a,b=b,log=[dict(action='base')],env=e,order15={})
    orders=api.orders(r,0,{})
    release=orders.get((0,attack,m),b)

    def solve(end):
        notes=sorted(old+[(a,u,m+7,2),(attack,end,m,2),(b,u,m-step,2),(b,u,m+2,2)])
        decoded=notes,tempo,ppq
        proposal=substitution15.solve(*decoded)
        if not proposal['passed']:
            return False
        witness=constrain(base,dict(fingering=proposal),decoded,a)
        if witness is None:
            return False
        assert substitution15.verify(*decoded,witness['assignments'])
        assert api.commitments(dict(fingering=witness),a)==api.commitments(base,a)
        return True

    before=solve(b)
    if before:
        return 'already'
    if release==b:
        return 'no_room'
    return 'repaired' if solve(release) else 'declined'


if __name__=='__main__':
    frozen=read(HERE/'frozen.json')
    assert all(frozen[k]==v for k,v in lock().items())
    by_time={}
    total=Counter()
    for duration,bpm in product((.25,.5,1.,2.),(56,106,140)):
        result=Counter(hand(m,step,duration,bpm) for m,step in product(range(60,72),(1,2)))
        by_time[str(duration),bpm]=result
        total.update(result)
    print(total)
    save(HERE/'geometry.json',dict(frozen=digest(HERE/'frozen.json'),spec=digest(HERE/'GEOMETRY.md'),
        code=digest(HERE/'geometry.py'),summary=total,contexts=[dict(q=q,bpm=bpm,summary=counts)
        for (q,bpm),counts in by_time.items()]))
