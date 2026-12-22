"""Conditional reply of an already present upper part. Time in quarter notes.

The guide is a complete current proposal. The supporting voice is known
only at its anchor. Completed previous contacts may be included. There is
no feature for how the supporting finger will play the rest of the span.
"""
from functools import lru_cache
from pathlib import Path
import math,json
import numpy as np

MODES=('plain','clock','interval','context')
CLASSES=('stay','together','independent')

def clip(x):return max(-1.,min(1.,x))
def direction(x):return int(x>0)-int(x<0)
def active(key,prior):
    ends=[(z,m)for m,a,z in prior if abs(m-key)<3]
    if not ends:return [0.]*5
    z,k=max(ends,key=lambda v:(v[0],-abs(v[1]-key)))
    return [True,z>-.18,k==key,direction(key-k),clip(z+.5)]
def history(x):
    # First merge near-simultaneous musical attacks. The presence of
    # three fingers in a grip gives no evidence for three moving voices.
    p=x['past'];groups=[]
    for m,a,z in sorted(p,key=lambda v:v[1]):
        if a>=0:raise ValueError('future contact in past')
        if not groups or a-groups[-1][0]>.104:groups.append([a,[]])
        groups[-1][1].append(m)
    guide=x['guide'][0][1];support=x['support']
    r=[not groups,min(1.,len(groups)/6),min(1.,sum(len(g)>1 for t,g in groups)/3),
       min(1.,sum(a>=-1 for a,g in groups)/4),min(1.,sum(z>=-.01 for m,a,z in p)/3),
       clip(groups[-1][0])if groups else 0.,
       clip(groups[-1][0]-groups[-2][0])if len(groups)>=2 else 0.]
    for m in (guide,support):r.extend(active(m,p))
    r.extend((x['held'][0],x['held'][1],all(x['held'])))
    return r

def features(x,mode):
    out=[1.]
    if mode=='plain':return out
    path=x['guide'];n=len(path)-1;d=x['length']
    a=path[0][1];b=x['support'];bass=x['bass']
    first=path[1][0];last=path[-1][0]
    if not 0<first<=last<d or a==b:raise ValueError('ambiguous or invalid pair')
    intervals=[q-p for (p,_),(q,_)in zip(path,path[1:])]
    even=len(intervals)>=2 and max(intervals)-min(intervals)<=.1
    near=lambda u:abs(u-round(u))<=.08
    clock=clip(math.log2(d)/2)
    out.extend([clock,clock*clock,d<=.8,d<=1.,d>=1.9,d>=2.9,near(d),min(n/6,1.),n==1,n==2,
                clip(n/d/3),first/d,last/d,first<.4,first<=.6,first>=.9,(d-last)<.35,
                near(2*first/d),near(first),near(2*first),even,min(intervals)/d,max(intervals)/d])
    if mode=='clock':return out
    v=path[1][1]-a;last_note=path[-1][1];w=b-a
    dg=(a-bass)%12;ds=(b-bass)%12
    moves=[q-p for (_,p),(_,q)in zip(path,path[1:])]
    moving_in=v*w>0
    out.extend([w>0,abs(w)/12.,abs(w)<=2,abs(w)in (3,4),abs(w)in (5,7),abs(w)in (8,9),
                abs(w)>=10,abs(v)<=2,abs(v)>4,clip(v/5),min(abs(v)/7,1.),moving_in,
                abs(path[1][1]-b)<=2,abs(path[1][1]-b) in (3,4,8,9),
                path[1][1]==b,any((q-b)*(a-b)<=0 for t,q in path),
                clip((b-bass-17)/14),clip((a-bass-17)/14),last_note==a,
                n>=2 and path[2][1]==a, all(abs(t)<=2 for t in moves),
                all(t*v>0 for t in moves), (last_note-a)*w>0,
                n==1 and moving_in, moving_in and abs(w)<=4, moving_in and abs(v)>2])
    for z in (dg,ds):
        out.extend([z==0,z in (3,4),z in (7,),z in (8,9),z in (2,5,10,11),z in (1,6)])
    if mode=='interval':return out
    if mode!='context':raise ValueError(mode)
    out.extend(history(x))
    return out

def probabilities(features,w):
    z=np.asarray(features)@np.asarray(w)
    p=np.exp(z-np.max(z,axis=-1,keepdims=True))
    return p/p.sum(axis=-1,keepdims=True)
@lru_cache(None)
def parameters():
    return json.loads(Path(__file__).with_name('models').joinpath('answer27.json').read_bytes())
def predict(x,state):
    return probabilities(features(x,state['feature']),state['w'])
