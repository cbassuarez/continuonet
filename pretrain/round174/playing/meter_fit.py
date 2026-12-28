"""Written diminution timing. Units are quarters. No performance-clock or hand edits."""
from functools import lru_cache
from itertools import accumulate,combinations
from math import exp,gcd,isfinite,log,log2
from pathlib import Path
import json

@lru_cache(1)
def model():
    return json.loads(Path(__file__).with_name('meter_weights.json').read_bytes())

def pulse(signature):
    n,d=signature
    return (12 if n in (6,9,12)else 4)/d

def unit(x):
    return abs(x-round(x))<1e-7

def power(x):
    return x>0 and unit(log2(x))

def normalized(g):
    s=gcd(*g)
    return tuple(k//s for k in g)

def binary(duration,count):
    # Adjacent simple values must sum exactly, including the last unbound key.
    if not 2<=count<=20:return ()
    q=2.**int((log2(duration/count))//1)
    x=duration/q-count
    if not unit(x)or not 0<round(x)<count:return ()
    n=round(x)
    if count<=9:
        return tuple(tuple(1+int(j in pos)for j in range(count))for pos in combinations(range(count),n))
    # Bounded family for long lines. Include both edges and displaced even spacings.
    vals=set()
    for offset in range(count):
        vals.add(tuple(1+int((i+offset)%count<n)for i in range(count)))
        vals.add(tuple(1+int((i*n+offset)%count<n)for i in range(count)))
    return tuple(sorted(vals))

def palette(priors,duration,count):
    out=set(priors)
    out.add((1,)*count)
    out.update(binary(duration,count))
    return sorted(out)

def values(s,b,d,g,priors):
    n=len(g);z=sum(g);k=max(1,n-1)
    ratio=d/z
    steps=[ratio*x for x in g]
    starts=[0.,*(ratio*t for t in tuple(accumulate(g))[:-1])]
    on=[b+x for x in starts];gaps=[x*n/z for x in g]
    distinct=len(set(g))
    simple=sum(power(x)for x in steps)/n
    dot=sum(power(x/3.)for x in steps)/n
    trip=sum(power(x*3.)and not power(x)for x in steps)/n
    other=1.-simple-dot-trip
    # Same host length and shape evidence available to the rhythm-only baseline.
    base=[log(1+priors.get(g,0.)),int(distinct==1),int(distinct==2),min(3,distinct-1),
          sum(x==y for x,y in zip(g,g[1:]))/k,
          min(3.,gaps[0]),min(3.,gaps[-1]),int(g[0]==g[-1]),max(gaps)/n,
          simple,dot,trip,other,int(simple>.999),
          sum(unit(x/y)for x,y in zip(starts,steps))/n]
    width=pulse(s);compound=int(s[0]in (6,9,12));unitq=width/(3 if compound else 2)
    # Quantize only the written categories. The player retains its own attack clock.
    def align(q):
        return sum(unit(t/q)for t in on[1:])/k
    def reach(q):
        first=round(b/q)if unit(b/q)else int(b//q)
        stop=round((b+d)/q)if unit((b+d)/q)else int((b+d)//q)+1
        return sum(unit(t/q)for t in on[1:])/max(1,stop-first-1)
    phase=b/width;end=(b+d)/width
    strong=int(unit(phase));last=int(unit(end))
    onset=int(abs(b)<1e-7)
    multiple=log2(d/width)
    hits=reach(width);grid=align(unitq)
    metrical=[hits,reach(unitq),align(width),grid,align(unitq/2),
              sum(unit(t/y)for t,y in zip(on,steps))/n,
              sum(unit((t-b)/width)for t in on[1:])/k,
              sum(x<=width+1e-6 for x in steps)/n,
              int(distinct==1)*compound,compound*grid,compound*dot,
              compound*hits,compound*trip,compound*simple,
              multiple*max(gaps)/n,multiple*int(distinct==1),multiple*trip,multiple*dot]
    phase_shape=[min(3.,gaps[0])*(1-strong),min(3.,gaps[-1])*(1-last),
                 onset*(gaps[0]-gaps[-1])/n,grid*onset,hits*onset,
                 int(distinct==1)*onset,trip*onset,dot*onset,
                 min(3.,gaps[0])*(phase%1),min(3.,gaps[-1])*(end%1)]
    return base,metrical,phase_shape

def valid(signature,beat,duration):
    if not isinstance(signature,(tuple,list))or len(signature)!=2:return False
    n,d=signature
    return n in (2,3,4,6,9,12) and d in (2,4,8,16) and isfinite(beat) and isfinite(duration) and duration>0

@lru_cache(24)
def prior(n):
    return {tuple(g):v for g,v in model()['carriers'].get(str(n),())}

def features(signature,beat,duration,g,priors,variant):
    base,meter,phase=values(signature,beat,duration,g,priors)
    return base if variant=='rhythm' else base+meter if variant=='meter'else base+meter+phase

def utility(s,b,d,g,priors):
    m=model()
    x=features(s,b,d,g,priors,m['variant'])
    return sum(a*w for a,w in zip(x,m['weights'],strict=True))

@lru_cache(512)
def _rank(s,b,d,n):
    priors=prior(n)
    rows=[(utility(s,b,d,g,priors),g)for g in palette(priors,d,n)]
    return tuple(sorted(rows,key=lambda y:(-y[0],y[1])))

def written(g,d,bound):
    ticks=tuple(accumulate(g))
    return (0.,*(d*x/ticks[-1]for x in (ticks if bound else ticks[:-1])))

def options(signature,beat,duration,count,*,bound=False,limit=6):
    """Rank written onset tuples. Count includes the next chord key only if bound."""
    n=count-int(bound)
    if not valid(signature,beat,duration)or not 2<=n<=20 or limit<=0:return ()
    rows=_rank(tuple(signature),float(beat),float(duration),n)
    return tuple(written(g,duration,bound)for value,g in rows[:limit])

def explain(signature,beat,duration,onsets,*,bound=False):
    """Log utility relative to the best written carrier at the same attack count."""
    n=len(onsets)-int(bound)
    if not valid(signature,beat,duration)or not 2<=n<=20:return dict(score=0.,valid=False)
    t=tuple(float(x)for x in onsets)
    if (any(not isfinite(x)for x in t)or abs(t[0])>1e-5 or
        (abs(t[-1]-duration)>1e-5 if bound else t[-1]>=duration)or
        any(x>=y for x,y in zip(t,t[1:]))):return dict(score=0.,valid=False)
    s=tuple(signature);ranked=_rank(s,float(beat),float(duration),n)
    def distance(g):
        return max(abs(a-b)for a,b in zip(t,written(g,duration,bound),strict=True))
    err,idx=min((distance(g),j)for j,(_,g)in enumerate(ranked))
    if err<=max(.0011,1.e-5*duration):
        val,g=ranked[idx]
    else:
        ticks=tuple(round(x*3840)for x in (*t[:n],duration))
        if any(a>=b for a,b in zip(ticks,ticks[1:])):return dict(score=0.,valid=False)
        g=normalized(tuple(y-x for x,y in zip(ticks,ticks[1:])))
        val=utility(s,beat,duration,g,prior(n));idx=-1
    top=ranked[0][0];q=sum(exp(x-top)for x,_ in ranked)
    return dict(score=min(0.,val-top),valid=True,ratio=g,rank=idx+1,
        pulse=pulse(s),count=n,log_probability=val-top-log(q+(exp(val-top)if idx<0 else 0.)),
        observed=prior(n).get(g,0),mixed=len(set(g))>1)
def score(signature,beat,duration,onsets,*,bound=False):
    return explain(signature,beat,duration,onsets,bound=bound)['score']
