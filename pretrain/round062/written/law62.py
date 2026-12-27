"""Upper attack groups in written motion. Inputs are earlier realized groups only."""
from functools import lru_cache
from pathlib import Path
import json,math

def features(bits,moved,short=False):
    if len(bits)<3:raise ValueError('three prior attacks required')
    a=list(map(int,bits[-8:][::-1]))
    if any(v not in (0,1)for v in a):raise ValueError('invalid grouping')
    x=[1,int(moved),*a[:3]]
    if short:return x
    flags=[int(len(a)<=j)for j in range(3,8)]
    a+=[0]*(8-len(a))
    return x+a[3:]+flags+[a[i]*a[i+k]for k in (2,3,4)for i in range(8-k)]

@lru_cache(1)
def law():
    return json.loads(Path(__file__).with_name('group62.json').read_bytes())

def forecast(bits,moved=True,model=None):
    if len(bits)<3:raise ValueError('three prior attacks required')
    spec=law()if model is None else model
    if spec['rule']=='two':
        key=2*int(bits[-2])+int(bits[-1])
        z=spec['codes'][key]*spec['scale']
    else:
        z=sum(x*y for x,y in zip(spec['codes'],features(bits,moved),strict=True))*spec['scale']
    return 1/(1+math.exp(-z))
