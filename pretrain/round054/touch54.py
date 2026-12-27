"""Probability of opening three keys from the touch already heard."""
from functools import lru_cache
from math import exp,fsum
from pathlib import Path
import json
from r053.time53 import logtime

WINDOW=16

def group(rows):
    n=0
    rises=total=0
    for row in rows:
        if row is not None:
            up,width=row
            rises+=up
            total+=width
            n+=1
    return [n/(n+3),rises/(n+3),total/(100000*(n+3))]


def features(d,period,strong,bass,keys,past):
    a,b,c=sorted(keys)
    clock=[1.,logtime(max(.125,d)),logtime(max(.16,period)),float(strong)]
    grip=[(a-60)/12,(a-bass-15)/12,(b-a-4)/4,(c-b-4)/4]
    return clock+grip+group(past[-4:])+group(past[-WINDOW:-4])


@lru_cache(1)
def loaded():
    m=json.loads((Path(__file__).with_name('learn')/'touch54.json').read_bytes())
    if m['version']!=54 or len(m['q'])!=13:raise ValueError('Unexpected grip model')
    return [m['bias']]+[x*m['scale'] for x in m['q']]


def predict(x):
    return 1/(1+exp(-fsum(a*b for a,b in zip(x,loaded(),strict=True))))
