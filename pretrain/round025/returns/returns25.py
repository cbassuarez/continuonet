"""R025. Central upper activity. Use completed observations only."""
from functools import lru_cache
from math import exp, isfinite, log2
from pathlib import Path
import json

FEATURES = ('bias','duration','downbeat','pulse','last','mean_last_2','mean_last_4')
MIN_LAG, MAX_LAG = 8, 64


def activity(bass, duration_ms, attacks):
    """Right-hand key-downs as (MIDI, milliseconds from the bass). No releases or plans."""
    if not 0 <= bass <= 127 or not isfinite(duration_ms) or duration_ms <= 0:
        raise ValueError('Invalid bass observation')
    lo,hi = max(145., .20*duration_ms), .80*duration_ms
    active = False
    for pitch,t in attacks:
        if not 0 <= pitch <= 127 or not isfinite(t):
            raise ValueError('Invalid upper attack')
        if pitch>=max(48,bass+4) and lo<=t<hi:
            active = True
    return int(active)


def written(quarters,beat,meter):
    if isinstance(meter,str) and '/' in meter:
        n,d = map(int,meter.split('/'))
        if min(n,d)<=0:
            raise ValueError('Invalid meter')
        bar,unit = 4.*n/d,4./d
    else:
        bar,unit = float(meter),1.
    if not all(isfinite(a) and a>0 for a in (quarters,bar)) or not isfinite(beat):
        raise ValueError('Invalid written interval')
    def multiple(q):
        return float(abs(beat/q-round(beat/q))<1.e-7)
    return (1.,min(3.,max(-3.,log2(quarters))),multiple(bar),multiple(unit))


def features(quarters,beat,meter,recent):
    flags = tuple(recent)
    if not 1<=len(flags)<=4 or any(x not in (0,1) for x in flags):
        raise ValueError('Use one to four completed flags, oldest first')
    return written(quarters,beat,meter)+(float(flags[-1]),sum(flags[-2:])/min(2,len(flags)),
                                        sum(flags)/len(flags))


def sigmoid(z):
    return 1./(1.+exp(-min(40.,max(-40.,z))))


@lru_cache(maxsize=1)
def _load():
    data=json.loads(Path(__file__).with_suffix('.json').read_bytes())
    if (data['version']!='returns25' or tuple(data['features'])!=FEATURES or len(data['score'])!=4
            or len(data['recent'])!=len(FEATURES)
            or not all(map(isfinite,[*data['score'],*data['recent'],data['slope']]))):
        raise ValueError('Incompatible return distribution')
    return data


def predict(quarters,beat,meter,recent,old,lag,*,event=None):
    """One optional old flag at event-lag. None hides the flag but retains the cue's identity."""
    if type(lag) is not int or not MIN_LAG<=lag<=MAX_LAG:
        raise ValueError('Use an earlier position 8 to 64 bass attacks back')
    if event is not None and (type(event) is not int or event<lag):
        raise ValueError('The source must precede the target in this performance')
    if old is not None and old not in (0,1):
        raise ValueError('Use a completed binary flag or None')
    recent = tuple(recent)
    x = features(quarters,beat,meter,recent)
    m = _load()
    logit = sum(a*b for a,b in zip(x,m['recent'],strict=True))
    center = sigmoid(sum(a*b for a,b in zip(x[:4],m['score'],strict=True)))
    delta = 0. if old is None else m['slope']*(int(old)-center)
    return dict(recent=sigmoid(logit),full=sigmoid(logit+delta),delta_logit=delta,
                enabled=m['enabled'],center=center,event=event,lag=lag,
                source_event=None if event is None else event-lag,
                old=None if old is None else int(old),recent_flags=list(map(int,recent)),
                support=dict(m['support'].get(str(lag),dict(n=0,pairs=0,works=0,players=0))))
