"""Conditional probabilities for one proposed written path. No changes to any player."""
from functools import lru_cache
from math import cos, exp, isfinite, log2, pi, sin
from pathlib import Path
import json

HEADS = ('active','turn','late','multi','tight','step','voice')
CLOCK = 8
SOURCE = 17


def features(raw):
    """Lower pitches, guide pitches, durations, meter and beat of arrival, in quarters."""
    a,b,x,y,d,t,meter,beat = raw
    if min(d,t,meter)<=0 or not all(isfinite(v) for v in raw):
        raise ValueError('Invalid written context')
    angle = 2*pi*beat/meter
    src,dst = (x-a)%12,(y-b)%12
    bass = b-a
    move = y-x
    limit = lambda z: min(4.,max(-4.,z))
    return (1.,limit(log2(d)),limit(log2(t)),limit(log2(meter/4)),
            beat==0,abs(beat-round(beat))<1.e-7,sin(angle),cos(angle),
            bass/7,bass==-1,abs(bass)==1,(x-65)/12,(x-a)/12,
            src==0,src in (3,4),src in (8,9),src in (10,11),
            limit(move/4),limit(abs(move)/4),move==0,abs(move) in (1,2),
            abs(move) in (3,4),move*bass>0,dst==0,dst in (3,4),dst==7,
            src==9 and move==2,src==4 and move in (-1,-2))


def target(notes,times,attacked):
    """Strict interior attacks. None denotes an inapplicable decision."""
    if (len(notes)!=len(times) or len(notes)<2 or times[0]!=0 or
            any(u>=v for u,v in zip(times,times[1:]))):
        raise ValueError('Expected a single increasing path with both endpoints')
    count=len(notes)-2
    if not count:
        return (0,None,None,None,None,None)
    steps=[y-x for x,y in zip(notes,notes[1:])]
    return (1,int(min(steps)<0<max(steps)),int(times[1]*2>=times[-1]),int(count>=2),
            int(times[-1]-times[-2]<times[-2]-times[-3]-1.e-8) if count>=2 else None,
            int(attacked and abs(steps[-1]) in (1,2)))


@lru_cache(maxsize=1)
def load():
    return json.loads(Path(__file__).with_name('weights.json').read_text())


def _predict(name, x):
    model=load()[name]
    z=sum(a*b for a,b in zip(x,model['weights'],strict=True))
    score=model['slope']*z+model['intercept']
    return 1/(1+exp(-min(100,max(-100,score))))


def predict(raw):
    """Condition turn, late, multi and step on activity. Condition tight on multi."""
    x=features(raw)
    return {head:_predict(head,x) for head in HEADS[:-1]}


def choose(first,second):
    """Probability the first line moves if exactly one of two does."""
    if tuple(first[:2])+tuple(first[4:]) != tuple(second[:2])+tuple(second[4:]):
        raise ValueError('Compare parts over the same bass and clock')
    return _predict('voice',[float(x)-float(y) for x,y in zip(features(first),features(second))])


def independent(first,second):
    """Post hoc comparator given any two marginal probabilities of internal activity."""
    if not 0 <= first <= 1 or not 0 <= second <= 1:
        raise ValueError('Use two probabilities')
    left=first*(1-second)
    total=left+second*(1-first)
    return left/total if total else None


def contexts(a,b,meter):
    return [(a['b'],b['b'],x,y,a['d'],b['d'],meter,b['beat'])
            for x,y in zip(a['voicing'],b['voicing'],strict=True)]
