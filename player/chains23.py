"""Joint upper-key count and harmonic coverage from completed contacts.

The keys above a bass are observed acoustically by the same relative-time
procedure in training and synthesis. No invented voice or hand labels.
"""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import json,math
import numpy as np
import texture as tx

STATES=('three','two','omit5')
WINDOW=6
NAMES=('page','recent','chain')
def role(s):return '53' if s.role=='_' else s.role
def menu(s):
    """Only missing *implicit* fifths are candidates for incomplete support."""
    kind=role(s)
    if kind not in ('53','6','7'):return ()
    choices=[0]
    if kind!='7':choices.append(1)
    if kind in ('53','7') and (s.b+7)%12 in s.pcs and (s.b+7)%12 not in s.must:choices.append(2)
    return tuple(choices)

def identify(s,keys):
    keys=set(keys)
    pcs={k%12 for k in keys}
    if not set(s.must)<=pcs or not pcs<=set(s.pcs):return -1
    missing=set(s.pcs)-pcs-{s.b%12}
    if not missing and len(keys)in (2,3):label=3-len(keys)
    elif len(keys)==2 and missing=={(s.b+7)%12}:label=2
    else:return -1
    return label if label in menu(s) else -1

@dataclass(frozen=True)
class State:
    b:int
    label:int
    keys:tuple
    last:tuple
    held:tuple
    moving:tuple
    path:tuple

def occupancy(keys,dt,contacts):
    """Measure *all* simultaneous upper presses, also non-chord tones."""
    if not keys:return 0.,0.
    ns=[(m,max(a,0.),min(b,dt))for m,a,b in contacts if min(b,dt)>max(a,0.)]
    times=sorted({v for m,a,b in ns for v in (a,b)})
    target=set(keys)
    total=longest=run=0.
    for t,u in zip(times,times[1:]):
        if {m for m,a,b in ns if a<=t and b>=u}==target:
            run+=u-t;total+=u-t;longest=max(longest,run)
        else:run=0.
    return total/dt,longest

def hear(s,dt,contacts):
    """Input contains upper attacks, including negative onsets for ties.

    Clip future releases before calling even the first-stage observer.
    """
    notes=[(int(m),a,min(z,dt))for m,a,z in contacts if a<dt and z>0 and s.b<m]
    h=tx.listen(s,dt,notes)
    portion,run=occupancy(h.support,dt,notes)
    label=identify(s,h.support) if portion>=.2 and run>=min(.09,.17*dt)else -1
    return State(s.b,label,tuple(h.support),tuple(h.live),tuple(h.held),
                 tuple(h.cues),tuple(h.line()))
def one(k):return [float(k==j)for j in (0,1,2)]
def clip(v):return float(max(-1.,min(1.,v)))
def features(s,t,history):
    """The written and recent models are exact prefixes of the longer model."""
    key=role(s)
    prev=history[-1]if history else None
    x=[1.,float(key=='6'),float(key=='7'),float(s.accent),clip(math.log2(s.d)*.5),
       float(s.d<=1),clip((s.b-48)/12),float(s.b<43),float(bool(s.must)),len(set(s.must))*.5]
    if t is None:x.extend([0.]*8)
    else:
        dx=t.b-s.b
        x.extend([float(role(t)==key),float(role(t)in ('4','64','7','9')),float(t.d>s.d),
                  float(dx==0),float(abs(dx)in (1,2)),float(abs(dx)in (5,7)),
                  clip(dx/7),len(set(s.pcs)&set(t.pcs))/3])
    # Bass movement is known even if the old right hand was quiet.
    m=s.b-prev.b if prev else 0
    x.extend([float(prev is None),float(m==0),float(abs(m)in (1,2)),float(abs(m)in (5,7)),clip(m/7)])
    n=len(x)
    codes=[h.label for h in history[-WINDOW:]]
    rates=[(codes.count(j)+1)/(3+sum(q>=0 for q in codes))for j in range(3)]
    a=prev.label if prev else -1
    x.extend([*one(a),*rates,float(prev is not None and len(prev.keys)==2),
              float(prev is not None and len(prev.keys)>=3)])
    r=len(x)
    b=codes[-2]if len(codes)>1 else -1
    c=codes[-3]if len(codes)>2 else -1
    x.extend([*one(b),*one(c),float(a>=0 and a==b),float(a>=0 and a!=b and b>=0),
              float(a>=0 and a==c and a!=b and b>=0)])
    x.extend([i*j for i in one(a)for j in one(b)])
    x.extend([f*d for f in one(a)for d in (float(s.accent),float(key=='6'),float(abs(m)<=2))])
    if prev:
        pcs=set(s.pcs);fifth=(s.b+7)%12
        shared=sum(k%12 in pcs for k in prev.keys)
        live=sum(k%12 in pcs for k in prev.last)
        x.extend([clip((len(prev.keys)-2)/2),len(prev.held)/3,len(prev.moving)/3,
            float(bool(prev.moving)),float(any(k<max(prev.keys,default=k)for k in prev.moving)),
            shared/3,live/3,float(any(k%12==fifth for k in prev.last)),
            float(any(k%12==fifth for k in prev.keys)),
            float(any(k%12==fifth for k in prev.moving)),
            float(any(k%12==fifth for k in prev.path[-1:])),
            clip((max(prev.keys,default=64)-68)/12),clip(len(prev.path)/4),
            float(len(prev.path)>1 and prev.path[-1]>prev.path[-2])])
    else:x.extend([0.]*14)
    return x,(n,r,len(x))

@lru_cache(1)
def load():
    return json.loads((Path(__file__).parent/'models/chains23.json').read_text())

def distribution(s,t,history,which,choices=None,bundle=None):
    if bundle is None:bundle=load()
    if which=='selected':which=bundle['selected']
    allowed=menu(s)if choices is None else tuple(sorted(set(choices)))
    if not allowed or not set(allowed)<=set(menu(s)):raise ValueError('No admissible texture')
    v,sizes=features(s,t,history)
    model=bundle['fits'][which]
    size=sizes[NAMES.index(which)]
    weights=np.array(model['theta'])
    if weights.shape!=(size,3):raise ValueError('Incompatible coefficients')
    logits=np.asarray(v[:size])@weights
    z=logits[list(allowed)]
    mass=np.exp(z-z.max())
    out=np.zeros(3)
    out[list(allowed)]=mass/mass.sum()
    return out
