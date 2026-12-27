"""Statistics of upper-staff contacts in written quarters, with explicit abstention."""
from functools import lru_cache
from math import isfinite
from pathlib import Path
import json

NAMES={'chaconne':'C','passacaille':'P','sicilienne':'S','gigue':'G','unspecified':'U'}
TASKS=('density','renew','withdraw','dotted')


def meter(signature):
    n,d=map(int,signature.split('/') if isinstance(signature,str) else signature)
    if n<=0 or d not in (1,2,4,8,16,32,64):
        raise ValueError('Use a written meter such as 3/4')
    compound=n>=6 and n%3==0
    return f'{n}/{d}',n//3 if compound else n,(12 if compound else 4)/d,compound


def previous(signature,attacks,releases):
    """Observed upper contacts as offsets from this bar's start, in quarters.

    Attack times count once per instant. Include held-in contacts in releases.
    Replace future endings by the bar boundary. No later times are required.
    """
    _,pulses,unit,_=meter(signature)
    bar=pulses*unit
    a=[float(t) for t in attacks]
    b=[float(t) for t in releases]
    if not all(map(isfinite,a+b)):
        raise ValueError('Non-finite position')
    count=len({t for t in a if 0<=t<bar})
    density=0 if count==0 else min(3,1+(count-1)//pulses)
    end=max((min(t,bar) for t in b if t>0),default=None)
    return dict(density=density,withdraw=None if end is None else end<=bar-unit*.25)


def cell(prior):
    if prior is None:
        return '-'
    d,r=prior['density'],prior['withdraw']
    if type(d) is not int or not 0<=d<=3 or r is not None and type(r) is not bool:
        raise ValueError('Use the previous bar summary')
    return str(d)+('?' if r is None else 'y' if r else 'n')


@lru_cache(maxsize=1)
def _load():
    return json.loads(Path(__file__).with_name('dance25.json').read_text())


def _answer(table,signature,prior,style,example=None):
    sig=meter(signature)[0]
    history=cell(prior)
    result=dict(support={},used={})
    if style not in NAMES:
        raise ValueError('Use an explicit dance name')
    for task in TASKS:
        result[task]=None
        result['support'][task]=None
        result['used'][task]='unavailable'
        kind=NAMES[style]
        if example is not None:
            entry=table['examples'][example].get(sig,{}).get(task)
            use='exemplar'
        else:
            levels=table['meters'].get(sig,{}).get(task,{})
            entry=levels.get('title',{}).get(kind,{}).get(history)
            use='title'
            if not entry:
                entry=levels.get('context',{}).get(history)
                use='context'
            if not entry:
                entry=levels.get('base')
                use='meter'
        if not entry:
            continue
        ps=entry['p']
        result[task]=list(ps) if task=='density' else ps[1]
        result['support'][task]={k:v for k,v in entry.items() if k!='p'}
        result['used'][task]=use
    return result


def predict(signature, previous=None, style='unspecified'):
    """One distribution per target. Unmatched styles fall back to a named source of evidence."""
    return _answer(_load(),signature,previous,style)


def exemplar(name,signature,previous=None):
    """A single named movement's unconditional descriptive estimates, no title inference."""
    return _answer(_load(),signature,previous,'unspecified',name)


def exemplars():
    return sorted(_load()['examples'])
