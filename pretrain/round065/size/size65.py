"""Three-way grouping from the contacts already heard and a new lower attack."""
from pathlib import Path
from functools import lru_cache
import json,math

def features(x,entry,depth):
    if not x or any(i not in '123'for i in x)or len(x)>8:raise ValueError('unheard grouping history')
    if depth==-1:return [1.]
    a=[1.,float(entry)]
    if not depth:return a
    x=x[::-1]
    a.extend([float(x[0]>'1'),float(x[0]=='3')])
    a.extend([a[1]*a[2],a[1]*a[3]])
    if depth==1:return a
    if depth!=8:raise ValueError('invalid grouping depth')
    for j in (1,2):
        missing=len(x)<=j
        a.extend([float(not missing and x[j]>'1'),float(not missing and x[j]=='3'),float(missing)])
    a.extend([sum(t>'1' for t in x[3:])/5,x[3:].count('3')/5,(5-len(x[3:]))/5])
    return a

@lru_cache(1)
def law():
    return json.loads(Path(__file__).with_name('onset65.json').read_bytes())
def forecast(x,entry,spec=None):
    model=law()if spec is None else spec
    v=features(x,entry,model['depth'])
    p=[]
    for k in ('join','triple'):
        r=model[k]
        z=sum(a*b for a,b in zip(v,r['codes'],strict=True))*r['scale']
        p.append(1/(1+math.exp(-z)))
    a,b=p
    return (1-a,a*(1-b),a*b)
