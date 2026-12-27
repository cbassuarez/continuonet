"""How likely are three contacts to ring together? The next two strokes are planned."""
from functools import lru_cache
from pathlib import Path
import math,json
def features(method,p,q,d1,d2,entry,later):
    if method=='constant':return [1.]
    if not 0<abs(p)<=9 or not 0<abs(q)<=9:raise ValueError('interval outside moving domain')
    wide=p*q>0 and min(abs(p),abs(q))>=3
    x=[1.,float(wide)]
    if method=='leaps':return x
    x.extend([float(p*q<0),float(p==-q),abs(p)/5,abs(q)/5,float(p>0 and q>0)])
    if method=='geometry':return x
    if method!='time':raise ValueError(method)
    return x+[(d1-120)/100,(d2-120)/100,float(entry),float(later)]
@lru_cache(1)
def law():
    return json.loads(Path(__file__).with_name('ring66.json').read_bytes())
def forecast(*args,spec=None):
    m=law()if spec is None else spec
    x=features(m['method'],*args)
    z=sum(a*b for a,b in zip(x,m['q'],strict=True))*m['s']
    return 1/(1+math.exp(-z))
