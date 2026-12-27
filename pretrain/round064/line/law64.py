"""Next direction conditional on the moving voice. No clocks and no prompt flags."""
from functools import lru_cache
from pathlib import Path
import json,numpy as np
def size(d):
    n=abs(d)
    return int(n>=3)+int(n>=5)+int(n>=8)
def family(a,b):
    if a*b>0:return 0
    return 1 if a==-b else 2
def codes(x):
    # Newest size first. At each earlier step encode its size and the turn
    # taken *from* it. All reflected prefixes therefore agree.
    keys=str(size(x[-1]))
    yield keys
    for a,b in zip(x[-2::-1],x[:0:-1]):
        keys+=chr(65+size(a)*3+family(a,b))
        yield keys
def count(data,x):
    table=data['table']
    p=data['prior']
    for c in codes(x[-data['max']:]):
        d=table.get(c)
        if d is not None:
            den=sum(d)+8
            p=[(n+8*a)/den for n,a in zip(d,p,strict=True)]
    return p
def features(x):
    # Positive axis points along the most recent movement. This is recomputed
    # at each forecast from the past alone. No forward reference to a target.
    sign=1 if x[-1]>0 else -1
    a=[]
    prev=0
    for d in x:
        f=family(prev,d) if prev else -1
        a.append([sign*d/9,sign*(1 if d>0 else -1),abs(d)/9,
            *[float(size(d)==i)for i in range(4)],*[float(f==i)for i in range(3)],
            float(bool(prev)and abs(prev)==abs(d)),abs(prev+d)/18])
        prev=d
    return a
def dequant(spec):
    return {k:np.asarray(v['q'],dtype=np.float64)*v['scale']for k,v in spec['params'].items()}
def network(weights,x):
    h=np.zeros_like(weights['b'])
    for v in features(x):
        h=np.tanh(np.array(v)@weights['W']+h@weights['U']+weights['b'])
    z=h@weights['V']+weights['a']
    q=np.exp(z-z.max())
    return (q/q.sum()).tolist()
@lru_cache(1)
def law():
    spec=json.loads(Path(__file__).with_name('line64.json').read_bytes())
    return spec,dequant(spec) if 'params'in spec else None
@lru_cache(2048)
def forecast(x):
    d,w=law()
    if len(x)<2 or any(m==0 or abs(m)>9 for m in x):raise ValueError('not a moving line')
    tail=x[-d['max']:]
    return tuple(count(d,tail)if w is None else network(w,tail))
