"""Conditional comparison of two equal-duration exposed bass attacks. Research only."""
from functools import lru_cache
from pathlib import Path
import json
import math

BASS = ('register','down','on_beat','before','after','from_step','to_step',
        'from_leap','to_leap','peak','dip','in_ratio','out_ratio')
UPPER = ('silent','gap','start','held','inside')
NAMES = BASS+UPPER


def support(x):
    """Written subset only. This check cannot authorize a turn."""
    m = x['bass']
    return (m >= 48 and .5 <= x['duration'] <= 1.5 and
            all(x[k] is None or abs(x[k]-m) > 1 for k in ('prev','nxt')))


def vector(x,u):
    """Offsets, meter and values in written quarters. Zero encodes unknown motion."""
    def step(v):
        return 0 if v is None else max(-1,min(1,v/5))
    def ratio(d):
        return 0 if not d else max(-2,min(2,math.log2(x['duration']/d)))
    m = x['bass']
    a = 0 if x['prev'] is None else m-x['prev']
    b = 0 if x['nxt'] is None else x['nxt']-m
    gap = u['gap']
    return (
        max(-1.5,min(1.5,(m-48)/12)),x['beat'] < 1e-7,
        abs(x['beat']-round(x['beat'])) < 1e-7,step(a),step(b),
        0 < abs(a) <= 2,0 < abs(b) <= 2,abs(a)>=5,abs(b)>=5,a>0>b,a<0<b,
        ratio(x['prev_d']),ratio(x['next_d']),gap is None,
        0 if gap is None else max(-1,min(1,(gap-12)/12)),
        min(u['start'],3)/2,min(u['held'],3)/2,min(u['inside'],3)/2,
    )


def quiet(u):
    """Fixed heuristic. Prefer fewer new interior notes, fewer entries, then room."""
    return -(4*min(u['inside'],4)+min(u['start'],3))+min(24,24 if u['gap'] is None else u['gap'])/48


@lru_cache(1)
def load():
    weights = json.loads(Path(__file__).with_name('weights.json').read_bytes())
    if weights['features'] != list(NAMES):
        raise ValueError('wrong model')
    return weights['models']['joint']


def rank(x,u):
    """Within-duration utility. Not an absolute probability or playback setting."""
    return math.fsum(v*w for v,w in zip(vector(x,u),load(),strict=True))
