"""MR10. Predict a whole group's relative intervals, conditional on its time budget."""
import math
from functools import lru_cache
import numpy as np


def design(pitches,span,mode):
    n=len(pitches)-1
    d=np.diff(pitches)
    speed=min(1.,max(-1.,math.log(span/n/.125)*1.65))
    X=[]
    for j,x in enumerate(d):
        u=2*j/(n-1)-1
        before=d[j-1] if j else 0
        after=d[j+1] if j+1<n else 0
        pos=[u,u*u,(-1)**j,j==0,j==n-1,(-1)**(n-j),speed*u,speed*u*u,
             speed*(-1)**j,(n-5)*u/5]
        if mode=='path':
            pos.extend([abs(x)==1,x>0,x*before<0,x*after<0,abs(before)==1,abs(after)==1,
                        u*(x>0),u*u*(x>0),(x>0)*(-1)**j,abs(x)==1 and j==0,
                        j==n-1 and abs(x)==1,abs(before)==1 and abs(x)==2])
        X.append(pos)
    a=np.array(X,dtype=float)
    return a-a.mean(0)


@lru_cache(None)
def basis(n):
    # Orthonormal coordinates for n log intervals with their mean removed.
    return np.linalg.qr(np.eye(n)[:,:-1]-np.eye(n)[:,[-1]])[0]


def cell(n,mean_gap):
    return f"{n}/"+('quick' if mean_gap<=.120 else 'broad')


def predict(model,pitches,span,mode=None):
    mode=mode or model['mean']
    if mode=='even':return np.zeros(len(pitches)-1)
    return design(pitches,span,mode)@np.asarray(model['coeff'][mode])


def shape(model,pitches,seconds,seed=None):
    """Return n positive gaps for n+1 pitches. Supply a seed for a correlated draw."""
    n=len(pitches)-1
    if not 4<=n<=10 or not .05<=seconds/n<=.30:raise ValueError('unsupported duration or length')
    if any(abs(a-b) not in (1,2) for a,b in zip(pitches,pitches[1:])):raise ValueError('non-step')
    y=predict(model,pitches,seconds)
    if seed is not None and model['variation']=='joint':
        k=cell(n,seconds/n)
        L=np.linalg.cholesky(np.asarray(model['cells'][k]['joint']))
        y+=basis(n)@(L@np.random.default_rng(seed).standard_normal(n-1))
    gaps=np.exp(np.clip(y,-.70,.70))
    return (seconds*gaps/gaps.sum()).tolist()
