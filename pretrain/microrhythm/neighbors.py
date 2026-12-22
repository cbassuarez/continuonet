"""MR03 conditional side for an unmarked, principal-first excursion."""
import json
import math
from pathlib import Path
import numpy as np


def read():
    data=json.loads(Path(__file__).with_name('neighbors.json').read_bytes())
    assert data['version']=='MR03'
    return data


def line(interval):
    if interval is None:
        return [0.]*6
    sign=int(interval>0)-int(interval<0)
    return [1.,float(interval==0),sign,sign*(abs(interval)<=2),
            sign*(abs(interval) in (3,4)),sign*min(abs(interval),7)/7]


def features(host,bass,before,after,mode='full'):
    # The four pitches exclude the unknown auxiliary. "after" is the planned
    # destination, never an attack borrowed from a later generated performance.
    rel=None if bass is None else (host-bass)%12
    chord=[float(rel==i) for i in range(12)]
    a=line(None if before is None else before-host)
    b=line(None if after is None else after-host)
    if mode=='harmony':return [1.,*chord]
    if mode=='incoming':return [1.,*chord,*a]
    return [1.,*chord,*a,*b,a[2]*b[1],a[1]*b[2],a[3]*abs(b[3]),b[3]*abs(a[3])]


def upper(model,host,bass,before,after):
    x=features(host,bass,before,after)
    logit=float(np.dot(model['return'],x))
    return 1./(1.+math.exp(-logit))


def adjust(model,player,i,rank,valid,dest):
    """Call only for the free mixed practice. Named realizations keep their own rules."""
    if not (-1 in valid and 1 in valid):
        return .65
    home=valid[0]
    candidates=getattr(player,'lastKeys',[]) if i else []
    before=min(candidates,key=lambda x:abs(x-home),default=None)
    if before is not None and sum(abs(x-home)==abs(before-home) for x in candidates)>1:
        before=None
    return upper(model,home,player.env.sl[i].b,before,dest)
