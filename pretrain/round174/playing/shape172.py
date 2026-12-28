"""Only move the middle of a complete equal pair. Units are quarter notes.

Place pairs172.json beside this file. No model import, pitch generation,
tempo changes, random state or schedulers. Do not apply to rendered timing.
"""
import json
import math
from functools import lru_cache
from pathlib import Path

@lru_cache(maxsize=1)
def _model():
    m=json.loads(Path(__file__).with_name('pairs172.json').read_text())
    if m['version']!=1 or any(m['tempo']):
        raise ValueError('unexpected timing fit')
    return m

def _meter(meter):
    # Three quarters and 6/8 have different internal boundaries. A plain
    # number is a count of quarters. Pass the signature for compound time.
    if isinstance(meter,str) and '/' in meter:
        meter=tuple(int(x) for x in meter.split('/'))
    if isinstance(meter,(list,tuple)):
        n,d=meter
        if n<=0 or d<=0:raise ValueError('meter')
        bar=4.*n/d
        compound=d==8 and n%3==0
    else:
        bar=float(meter)
        compound=bar in (1.5,4.5)
    if not math.isfinite(bar) or bar<=0:raise ValueError('meter')
    return bar,1.5 if compound else bar

def _int(x):
    return abs(x-round(x))<=1.e-7

def _fraction(width,phase,bar,group,bpm,transfer):
    # No unconstrained meter classifier. Only the four-position gavotte
    # setting has sources for explicit, long-first, stepwise inequality.
    direct=width==1. and bar==4. and group==bar and 80<=bpm<=160
    if not direct and not transfer:return None
    m=_model()
    base=m['ratio_level']
    def delta(a):return a/(1.+a)-.5
    if direct:
        return .5+delta(base+m['phase'][round(phase)%4]),'gavotte'
    # Opt-in rehearsal hypothesis. Map only local strong versus weak
    # positions. Do not alternate across a barline or a compound pulse.
    if width==1. or group==1.5 and width==.5:
        strong=_int(phase/group)
    else:
        strong=_int((phase%group)/(2.*width))
    positions=(0,2) if strong else (1,3)
    contrast=sum(m['phase'][j] for j in positions)/2.
    proportion=delta(base+contrast)/delta(base)
    return .5+m['scale']*proportion,'transfer' if width!=.25 else 'extrapolation'

def shape(times,keys,*,meter,bpm,beat=0.,timing='micro',feel=False,locked=(),
          min_ms=81.,transfer=False,ppq=None,allowed=None,trace=None):
    """Return a tuple with the original objects at all unchanged positions.

    times and keys are equally long, including a real final attack if one
    exists. A terminal None pitch protects any pair needing that pitch.
    beat locates times[0] in the bar, in quarter notes. bpm is quarter bpm.
    A meter number counts quarters in simple time. Pass '6/8' for compound.
    locked lists indices whose onset cannot move. allowed optionally lists
    start indices explicitly labeled by the caller as simple-value pairs.
    ppq rounds only moved attack positions to an absolute tick grid and
    preserves the two neighboring attacks exactly. The caller retains its
    original note-off, hand and release checks after translating to ticks.
    trace optionally receives one dictionary per changed pair.

    Only explicit 'inegal' or 'auto' with feel=True opts in. transfer=True
    separately authorizes the scale hypothesis outside observed conditions.
    No shifts from the rejected generic signed fit are enabled.
    """
    t=tuple(times); k=tuple(keys)
    if len(t)!=len(k):raise ValueError('expected one pitch per time')
    if timing not in ('micro','straight','inegal','auto'):raise ValueError('timing')
    if not (timing=='inegal' or timing=='auto' and feel) or len(t)<3:return t
    a=tuple(map(float,t));beat,bpm,min_ms=map(float,(beat,bpm,min_ms))
    bar,group=_meter(meter)
    if not all(math.isfinite(x) for x in (*a,beat,bpm,min_ms)) or min(bpm,min_ms)<=0:
        raise ValueError('nonpositive tempo or spacing, or invalid time')
    if ppq is not None and (int(ppq)!=ppq or ppq<=0):raise ValueError('ppq')
    if any(u>=v for u,v in zip(a,a[1:])):return t
    lock=set(locked);starts=set(allowed) if allowed is not None else None
    result=list(t)
    gap=min_ms*bpm/60000.
    cursor=0
    for i in range(len(t)-2):
        if i<cursor or (starts is not None and i not in starts):continue
        x,y,z=a[i:i+3]
        if abs(x+z-2*y)>1.e-8:continue
        width=next((w for w in (1.,.5,.25) if abs(z-x-w)<1.e-8),None)
        if width is None:continue
        pos=beat+x-a[0]
        phase=0. if _int(pos/bar) else pos%bar
        if not _int(phase/width) or not _int(group/width):continue
        if phase+width>bar+1.e-8 or phase%group+width>group+1.e-8:continue
        cursor=i+2
        if i+1 in lock or (z-x)/2.<=gap+1.e-9:continue
        if any(q is None for q in k[i:i+3]):continue
        d=k[i+1]-k[i];e=k[i+2]-k[i+1]
        if not (0<abs(d)<=2 and 0<abs(e)<=4 and d+e!=0):continue
        # No onset is a valid middle if it participates in a neighboring
        # trill return. An interior pair must have its own clear contour.
        if i>0 and k[i-1]==k[i+1] or i+3<len(k) and k[i+1]==k[i+3]:continue
        f=_fraction(width,phase,bar,group,bpm,transfer)
        if f is None:continue
        frac,source=f
        mid=min(x+(z-x)*frac,z-gap)
        if ppq is not None:
            tick=min(round(mid*ppq),math.floor((z-gap)*ppq+1.e-8))
            mid=tick/ppq
        if mid-y<=1.e-8 or min(mid-x,z-mid)<gap-1.e-9:continue
        result[i+1]=mid
        if trace is not None:
            trace.append(dict(i=i,width=width,position=phase,source=source,
                              proposed=frac,fraction=(mid-x)/(z-x)))
    return tuple(result)
