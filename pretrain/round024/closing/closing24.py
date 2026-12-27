"""Causal timing diagnostic. Inputs are the written bass and already closed intervals."""
from fractions import Fraction
from functools import lru_cache
import json
from math import exp, isclose, isfinite, log, log2
from pathlib import Path
from statistics import median

WIDTH=10
MIN_HISTORY=3
MAX_HISTORY=8


@lru_cache(maxsize=1)
def model():
    return json.loads(Path(__file__).with_name('clock.json').read_text())


def clip(x,bound=.23):
    return min(bound,max(-bound,x))


def pulse(n,d,beat):
    """Conventional grouping used by R022. The complete meter matters."""
    if n<=0 or d<=0 or d&(d-1):
        raise ValueError('Unknown meter')
    groups=3 if n>=6 and n%3==0 else 1
    length=groups*4/d
    phase=(beat%(4*n/d))/length
    return length,isclose(phase,0,abs_tol=1e-7),isclose(phase,round(phase),abs_tol=1e-7)


def features(previous,current,following,n,d,beat,periods):
    """Current and following refer only to written durations. Periods are seconds/quarter."""
    periods=periods[-MAX_HISTORY:]
    if len(periods)<MIN_HISTORY:
        raise ValueError('Need three preceding intervals')
    if not all(isfinite(v) and v>0 for v in (previous,current,following,*periods)):
        raise ValueError('Invalid duration')
    center=median(periods)
    x=[clip(log(v/center)) for v in periods]
    span,bar,accent=pulse(n,d,beat)
    _,next_bar,next_accent=pulse(n,d,beat+current)
    return center,(1.,*x[-3:],sum(x[-4:])/len(x[-4:]),
                   log2(previous),log2(current),log2(following),
                   previous==current,current==following,
                   bar,accent,next_bar,next_accent,log2(span),current>=span)


def score(p):
    """Use the planned bass only. R024 appends a separate finish to the last cycle."""
    sig=p.get('time_signature')
    source='explicit'
    if sig is None and '/' in str(p.get('meter')):
        sig=p['meter']
    if sig is None:
        bar=Fraction(str(p['meter']))
        source='quarter_count'
        sig=(bar.numerator,4*bar.denominator)
    n,d=map(int,sig.split('/') if isinstance(sig,str) else sig)
    pulse(n,d,0.)
    if '/' in str(p['meter']):
        if tuple(map(int,p['meter'].split('/')))!=(n,d):
            raise ValueError('Contradictory signature')
    elif not isclose(float(p['meter']),4*n/d):
        raise ValueError('Contradictory meter')
    first={s['event']:s for s in p['structure'] if not s.get('part',0)}
    return [dict(n=n,d=d,source=source,beat=first[i]['beat'],length=dur,cycle=first[i].get('cycle',0),start=t)
            for i,(_,t,dur,*_) in enumerate(p['bass'])]


def describe(plan,i):
    if not 0<=i<len(plan):
        raise ValueError('Unknown bass event')
    left=len(plan)-1-i
    for j in range(i,min(i+2,len(plan)-1)):
        if plan[j]['cycle']!=plan[j+1]['cycle']:
            return 'repeat'
        if not isclose(plan[j]['start']+plan[j]['length'],plan[j+1]['start'],abs_tol=1e-7):
            return 'rest'
    return {0:'arrival',1:'approach',2:'preparation'}.get(left,'body')


def predict(plan,i,periods):
    """Call just before timing event i, with one released period per earlier event.

    None indicates an unavailable interval. The correction is never stacked on the
    immediate approach, an arrival, a return or an unsupported score fragment.
    """
    if len(periods)!=i:
        raise ValueError('Provide exactly the committed prefix, excluding the current duration')
    phase=describe(plan,i)
    recent=[]
    for j in range(i-1,max(-1,i-MAX_HISTORY-1),-1):
        r=plan[j]
        if periods[j] is None or not isclose(r['start']+r['length'],plan[j+1]['start'],abs_tol=1e-7):
            break
        recent.append(periods[j])
    info=dict(phase=phase,prefix=len(recent),base=None,forecast=None,band=None,preparation_factor=1.)
    if len(recent)<MIN_HISTORY or phase in ('arrival','rest','repeat'):
        return info
    r=plan[i]
    center,x=features(plan[i-1]['length'],r['length'],plan[i+1]['length'],
                      r['n'],r['d'],r['beat'],recent[::-1])
    m=model()
    base=center*exp(clip(sum(a*b for a,b in zip(x,m['meter'],strict=True))))
    extra=m['offset'].get(phase,0.)
    value=base*exp(extra)
    width=exp(m['radius'][phase])
    info.update(base=base,forecast=value,band=(value/width,value*width))
    if phase=='preparation' and m['enabled']:
        info['preparation_factor']=exp(extra)
    return info
