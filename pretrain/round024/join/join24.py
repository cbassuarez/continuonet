"""Split a permitted distant breath into observed reduced and full arrivals.

Call predict before the target entrance and describe on each fully verified
offer. Only the caller decides whether a register change may be attempted.
"""
from functools import lru_cache
import json
from math import exp, isfinite
from pathlib import Path

from r022.movement import movement22 as move

CLASSES=('near','thin','full','thin_breath','full_breath')


def describe(row):
    """Keep the original coarse label. A complete breath may also enter thin."""
    if not row or row.get('choice')=='unsupported':
        return None
    before,after=row.get('before'),row.get('after')
    if not before or not after:
        return None
    gap=float(row['gap_ms'])
    if not isfinite(gap) or gap<0:
        return None
    us=round(gap*1000)
    coarse=move.classify(before,after,us)
    if coarse is None:
        return None
    if row.get('choice',coarse)!=coarse:
        raise ValueError('Inconsistent observed movement')
    grip='thin' if len(after)<3 else 'full'
    breath=us>=move.MIN_GAP
    joint='near' if coarse=='near' else grip+('_breath' if breath else '')
    return dict(choice=coarse,grip=grip,breath=breath,joint=joint,gap_ms=gap)


@lru_cache(maxsize=1)
def _data():
    return json.loads(Path(__file__).with_name('join24.json').read_text())


def _conditional(x,model):
    d=_data()
    if model=='kept':
        model=d['kept']
    if model=='pooled':
        return d['pooled']
    if model not in ('fitted','calibrated'):
        raise ValueError('Choose kept, pooled, fitted or calibrated')
    f=d['fitted']
    if list(move.FEATURES[f['block']])!=f['features']:
        raise ValueError('Unexpected movement inputs')
    value=f['intercept']
    for a,b,s,w in zip(x[:len(f['features'])],f['mean'],f['scale'],f['coef'],strict=True):
        value+=max(-4.,min(4.,(a-b)/s))*w
    temp=d['temperature'] if model=='calibrated' else 1.
    return 1./(1.+exp(-value/temp))


def predict(p,i,model='kept',*,coarse='recent_float'):
    """Return the five masses at event i, or None without an outgoing grip.

    The chosen R022 current or recent predictor retains its original
    near, thin, full and total breath probabilities. The diagnostic fitted
    alternatives are available for replay whether or not the gates passed.
    """
    if coarse not in ('current','recent_float'):
        raise ValueError('Choose current or recent_float coarse mass')
    if type(i) is not int or not 1<=i<len(p['bass']):
        raise IndexError(i)
    _,x,older,_,_=list(move.from_player(p,stop_before=i))[-1]
    if x is None:
        return None
    weights=move.load(coarse.removesuffix('_float'),coarse!='recent_float')
    base,_=move.forward(weights,x,older,0.)
    thin=base['breath']*_conditional(x,model)
    return dict(near=base['near'],thin=base['thin'],full=base['full'],
                thin_breath=thin,full_breath=base['breath']-thin)
