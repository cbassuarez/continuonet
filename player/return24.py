"""One local law of entry. Uses only completed frames and written features.
Ownership probabilities are conditional on a *proposal*, never a future take.
"""
from pathlib import Path
from functools import lru_cache
import math,json
import numpy as np
from open24 import DEPTH,INTERVALS,Frame,refill,links,label_by_distance,targets,WHEN,WHO,frame
VARIANTS=('distance','recent','history','prior','integrated')
HYP=('vacancy','delay','fullness','part')
def clamp(x):return max(-1.,min(1.,float(x)))
def step(x):return int(x>0)-int(x<0)
def restore(h):
    return [Frame(x['b'],tuple(tuple(v)for v in x['notes']),tuple(x['keys']),x['since'],x['until'])for x in h]
def position(h,b,m):
    """Short rival. Available geometry only."""
    p=h[-1];lo,hi=p.keys
    r=m-lo;s=m-hi
    a=abs(r);z=abs(s)
    return [1.,clamp((hi-lo)/12),clamp(r/6),clamp(s/6),clamp(a/6),clamp(z/6),
            clamp(min(a,z)/5),lo<m<hi,a<z,z<a,a==z,a<=2,z<=2,min(a,z)==1,min(a,z)==2,min(a,z)in(3,4)]
def now(h,b,m):
    p=h[-1];lo,hi=p.keys
    distance=m-b;dz=b-p.b
    k=(m-b)%12
    x=[clamp((distance-15)/12),clamp((p.b-46)/12),clamp(dz/6),dz==0,abs(dz)<=2,abs(dz)in(5,7),
       (m-p.b)%12==0,lo-p.b==12,lo-b==12,*(k==i for i in (0,3,4,7,8,9,10)),
       distance==12,distance>19,p.since,p.until-p.since,len(p.notes)>2]
    for key in p.keys:
        # The plateau is known. Keep a later movement distinct from a tie.
        t=.5*(p.since+p.until)
        origin=next((v for v in p.notes if v[0]==key and v[1]<=t<v[2]),(key,t,t))
        dest=sorted((a,n)for n,a,u in p.notes if a>t and 0<abs(n-key)<=2 and abs(a-origin[2])<.19)
        x.extend([origin[1]<0,origin[2]>=.93,clamp(origin[2]-t),bool(dest),
                  bool(dest and (dest[0][1]-key)*(m-key)>0)])
    x.extend([any(n==m for n,_,_ in p.notes),
              any(n==m and z>=.5 for n,a,z in p.notes),
              sum(1 for n,a,z in p.notes if z>=.93)/4])
    return x
def memory(h,b,m):
    p=h[-1];q=refill(h,m)
    prev=h[-2] if len(h)>1 else None
    lo,hi=p.keys
    a=(q[1] if q else None)
    li=tuple(reversed(h[:-1]))
    x=[bool(q),q and q[0]==1 or False,bool(q and a==m),bool(q and 0<abs(a-m)<=2),
        bool(q and lo<a<hi),bool(q and a<lo),bool(q and a>hi),
        clamp((m-a)/5) if q else 0.,clamp(abs(m-a)/6) if q else 0.,
        bool(prev),bool(prev and prev.b==b),bool(prev and m in prev.keys),bool(prev and len(prev.keys)>=3),
        bool(prev and len(prev.keys)==2),
        sum(len(v.keys)>=3 for v in li)/4,
        sum(m in v.keys for v in li)/4,sum(m in v.keys and v.b==b for v in li)/4,
        sum(any(n%12==m%12 for n in v.keys) for v in li)/4,
        sum(v.b==b for v in li)/4]
    # Track an inner or outer line through the last actual interval.
    move={d:d-s for s,d in links(prev.keys,p.keys)} if prev and len(prev.keys)<=4 else {}
    for v in p.keys:
        d=move.get(v)
        x.extend([d is not None,d==0,clamp(d/4)if d else 0.,
                  bool(d and d*(m-v)>0),bool(d and v+d==m)])
    return x
def written(row,m):
    b=row['b'];t=row['nextbass'];code=m%12;fut=row['future']
    return [clamp(math.log2(row['d'])/2),row['accent'],row['fam']=='6',row['fam']=='7',
         bool(row['must']),code in row['must'],code in fut,
         row['frole'] in ('4','64','9','7'),int(row['frole']==row['fam']),
         (m-t)%12==5,(m-t)%12==0,clamp((t-b)/7),abs(t-b)<=2,
         abs(t-b)in(5,7),len(set(row['pcs'])&set(fut))/3]
def role_features(h,row,m,phase,keys):
    """Describe line destinations only inside the proposed two/three keys."""
    a=h[-1];lo,hi=a.keys;b=row['b'];i=keys.index(m)
    assignment=label_by_distance(a.keys,keys,m)
    basic=[1.,*(assignment==j for j in range(3)),len(keys)==3,
           abs(m-lo)<abs(m-hi),abs(m-lo)>abs(m-hi),
           abs(m-lo)<=2,abs(m-hi)<=2,min(abs(m-lo),abs(m-hi))/8]
    now0=[*position(h,b,m)[1:],i==0,i==len(keys)-1,0<i<len(keys)-1,
          clamp((keys[-1]-keys[0])/12),phase==2,
          phase==2 and len(keys)==3,lo in keys,hi in keys,
          len(set(keys)&set(a.keys))*.5,clamp((b-a.b)/7),clamp((row['nextbass']-b)/7),
          (m-b)%12==0,(m-b)%12==7,clamp(math.log2(row['d'])/2)]
    # Competing explanations for the *same* candidate chord. Is there
    # another reason the closer finger should stay where it is?
    for k,other in ((lo,hi),(hi,lo)):
        otherkeys=[a for a in keys if a!=m]
        alt=min(abs(n-k)for n in otherkeys)
        near=min(abs(n-other)for n in otherkeys)
        now0.extend([clamp(alt/7),clamp((alt-abs(m-k))/5),alt<=2,
           alt<abs(m-k),alt==abs(m-k),bool(near<=2 and alt>2),
           any(x==k and u>=.93 for x,s,u in a.notes),
           any(x==k and s<0 for x,s,u in a.notes),
           (m-k)*(row['b']-a.b)>0])
    for t in range(3):
        now0.extend([assignment==t and phase==2,assignment==t and len(keys)==3])
    return basic,now0,memory(h,b,m)
def slots(h,row,m):
    b=row['b']
    return position(h,b,m),now(h,b,m),memory(h,b,m)
def timing_features(h,row,m,parts,stage,phase=0):
    geom,local,past=parts
    base=geom+[(m-row['b'])%12==0,(m-row['b'])%12==7]
    if stage=='fullness':base=base+[phase==2]
    return base,local+written(row,m),past
def sigmoid(z):return 1./(1.+math.exp(-max(-45,min(45,float(z)))))
def logits(xs,s):
    vals=np.asarray(xs[:s['n']],dtype=float)
    return vals@np.asarray(s['beta'],dtype=float)
def aux_value(parts,s,base):
    z=float(logits(sum(parts,[]),s)[0])
    return clamp((z+2)/4.)
def prob(s,x):
    z=logits(x,s)
    if len(z)==1:
        v=sigmoid(z[0]);return (1.-v,v)
    z=np.array([0.,*z]);p=np.exp(z-max(z));p/=sum(p)
    return tuple(float(v)for v in p)
@lru_cache(1)
def weights():
    cond=json.loads(Path(__file__).with_name('models').joinpath('return24.json').read_text())
    assert cond['history']==DEPTH and tuple(cond['intervals'])==INTERVALS
    return cond
def chosen(stage,variant,bank):
    if variant=='selected':return bank['selected'][stage]
    if stage=='part' and variant in ('prior','integrated'):return 'recent' if variant=='prior' else 'history'
    if variant not in VARIANTS:raise ValueError(variant)
    return variant
def evaluate(h,row,m,variant='selected',bundle=None,parts=None):
    bank=bundle if bundle is not None else weights()
    assert m in targets(h[-1],row['b'],row['pcs'])
    xs=slots(h,row,m) if parts is None else parts
    def predict(stage,phase=0):
        v=chosen(stage,variant,bank);fit=bank['fits'][stage][v]
        z=timing_features(h,row,m,xs,stage,phase)
        x=sum(z[:2],[]) if v=='prior' else sum(z,[])
        if v in ('prior','integrated'):x.append(aux_value(xs,bank['prior'][v],v))
        return prob(fit,x)[1]
    p=predict('vacancy');q=predict('delay')
    e=predict('fullness',1);l=predict('fullness',2)
    return (1.-p,p*(1.-q)*(1.-e),p*(1.-q)*e,p*q*(1.-l),p*q*l)
def owners(h,row,m,phase,keys,variant='selected',bundle=None):
    bank=bundle if bundle is not None else weights()
    v=chosen('part',variant,bank)
    assert len(keys)in (2,3)and tuple(sorted(set(keys)))==tuple(keys)and m in keys
    x=role_features(h,row,m,phase,tuple(keys))
    return prob(bank['fits']['part'][v],sum(x,[]))
def unit(h,row,m,phase,keys,owner,variant='selected',bank=None):
    # Much more important than the service of filling an arbitrary octave
    # is preserving a route consistent with the fingers and the offered shape.
    p=evaluate(h,row,m,variant,bank)
    if phase==0:return p[0]
    who=owners(h,row,m,phase,keys,variant,bank)
    return p[1+2*(phase-1)+int(len(keys)==3)]*who[owner]
