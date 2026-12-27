"""Score an already chosen three-key rise. All durations in seconds except written quarters."""
from pathlib import Path
from functools import lru_cache
import json,math

@lru_cache(maxsize=1)
def fitted():return json.loads(Path(__file__).with_name('roll48.json').read_bytes())


def inputs(keys,bass,duration,pulse,strong,history=()):
    a,b,c=sorted(keys)
    if not (0<=bass<=127 and max(48,bass+3)<=a<b<c<=127 and c-a<=12
            and all(type(x) is int for x in (a,b,c,bass))):raise ValueError('Unmeasured upper grip')
    if not all(math.isfinite(x) and x>0 for x in (duration,pulse)):raise ValueError('Invalid clock')
    last=list(history)
    if any(not(.048<=x<=.2400001 and x*min(y,1-y)>=.008-1e-10) for x,y in last):
        raise ValueError('Invalid earlier rise')
    clock=[math.log(duration),math.log(pulse),int(bool(strong))]
    grip=clock+[a,a-bass,b-a,c-b]
    n=len(last)+3
    prior=[sum(x-.125261 for x,y in last)/n,sum(y-.5 for x,y in last)/n]
    return dict(clock=clock,grip=grip,prior=prior,full=grip+prior)


def timing(x,law):
    z=[(v-c)/s for v,c,s in zip(x,law['center'],law['scale'],strict=True)]
    a,b=[c+sum(v*w for v,w in zip(z,row,strict=True))
         for c,row in zip(law['intercept'],law['coef'],strict=True)]
    width=max(.048,min(.24,a))
    return width,max(.008/width,min(1-.008/width,b))


def proposal(width,ratio):
    return dict(width=width,ratio=ratio,offsets=(0.,width*ratio,width))


def predict(keys,bass,duration,pulse,strong,history=(),*,direction='up',held=False,arm='full'):
    """Experimental point estimate or median. Never decides whether to play."""
    if direction!='up' or held:return None
    try:values=inputs(keys,bass,duration,pulse,strong,history)
    except (TypeError,ValueError):return None
    model=fitted()
    if arm=='median':return proposal(*model['median'])
    return proposal(*timing(values[arm],model['models'][arm]))


def distribution(*,direction='up',held=False):
    """Unconditional joint distribution given an eligible fresh rising sweep."""
    if direction!='up' or held:return ()
    return tuple(dict(proposal(w,r),mass=p) for p,w,r in fitted()['atoms'])


def draw(u,*,direction='up',held=False):
    """Caller supplies a reproducible unit draw. Requires original R025 guards."""
    if not 0<=u<1:raise ValueError('Use a unit draw in [0,1)')
    rows=distribution(direction=direction,held=held)
    for r in rows:
        u-=r['mass']
        if u<0:return r
    return rows[-1] if rows else None
