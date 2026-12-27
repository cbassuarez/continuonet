"""Score-only evidence for a written upper-staff arpeggiation. Never a playing command."""
from functools import lru_cache
import json
from math import exp,log2
from pathlib import Path

PPQ=2882880
CLOCK=('constant','count','length','down','pulse','bar_length','pulse_length')
SHAPE=('span','beyond_octave','octave','max_gap','register','black','lower_attack','lower_gap','lower_size')
PREP=('prior_known','top_leap','bottom_leap','common','rest','overlap','prior_length')
KEYS=CLOCK+SHAPE+PREP


def eligible(row):
    """Geometry shared with R024 post-solve grip checks. No finger, time or obligation test."""
    return row[4]==3 and row[5]>=48 and row[6]-row[5]<=12


def vector(row):
    (length,beat,bar,pulse,n,low,high,gap,du,dl,prev,silence,common,black,base,bass_n)=row
    if not (0<length and 0<=beat<bar and pulse>0 and 3<=n<=5 and 0<=low<high<=127 and gap>0):
        raise ValueError('Expected a complete written grip')
    def time(t):
        return max(-3,min(3,log2(t/PPQ)))
    span=high-low
    return (1,n-3,time(length),beat==0,beat%pulse==0,time(bar),time(pulse),
        (span-10)/5,span>12,span==12,gap/6,(low-60)/12,black/n,
        base is not None,max(-1,min(2,(base or 0)/12)),min(bass_n,3)/2,
        prev is not None,min(2,abs(du or 0)/7),min(2,abs(dl or 0)/7),
        (common or 0)/2,(silence or 0)>0,(silence or 0)<0,time(prev) if prev else 0)


@lru_cache(1)
def load():
    m=json.loads(Path(__file__).with_name('weights.json').read_bytes())
    if m['fields']!=list(KEYS):
        raise ValueError('Unexpected fields')
    return m['weights']['full']


def score(features):
    z=sum(w*t for w,t in zip(load(),vector(features),strict=True))
    return 1/(1+exp(-max(-80,min(80,z))))
