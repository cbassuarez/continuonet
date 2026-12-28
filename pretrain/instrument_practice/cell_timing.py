"""Written subdivisions conditional on an existing number of fresh attacks."""
from fractions import Fraction
from math import gcd

LABELS = {
    2: ('1:1','1:2','2:1','1:3','3:1','other'),
    3: ('1:1:1','1:1:2','1:2:1','2:1:1','3:1:2','2:3:1','other'),
    4: ('1:1:1:1','3:1:3:1','1:3:1:3','1:1:2:2','2:2:1:1','1:1:1:3','3:1:1:1','other'),
}
WIDTHS = (480,960,1440,1920,2880)


def label(ticks):
    unit=gcd(*ticks)
    key=':'.join(str(t//unit) for t in ticks)
    return key if key in LABELS[len(ticks)] else 'other'


def context(meter, beat, width, pitches):
    n,d=map(int,meter.split('/'))
    pulse=(12 if n>=6 and n%3==0 else 4)*960//d
    phase=Fraction(beat%pulse,pulse)
    where='down' if beat==0 else 'pulse' if not phase else str(phase)
    steps=[b-a for a,b in zip(pitches,pitches[1:])]
    shape=('leap' if max(map(abs,steps))>2 else
           'turn' if min(steps)<0<max(steps) else 'step')
    return str(len(pitches)),str(width),meter,where,shape


def key(ctx):
    return '|'.join(ctx)
