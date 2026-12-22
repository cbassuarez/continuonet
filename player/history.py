"""Replayable, causal measurements. All durations stop at the observed boundary."""
import numpy as np
from functools import lru_cache
import json
from pathlib import Path
import trajectories as tr

@lru_cache(None)
def codebook():
    data=json.loads(Path('models/actions.json').read_text())
    return tuple(np.array(data[k]) for k in ('mu','sd','center'))

def observe(notes):
    v=np.array(tr.vector(notes),float)
    mu,sd,c=codebook()
    z=((v-mu)/sd).clip(-4,4)
    y=int(((z-c)**2).sum(1).argmin())
    pitch=[m for m,a,u,h in notes if u>.02]
    at_end=[m for m,a,u,h in notes if u>.84]
    extras=[(sum(pitch)/len(pitch)-14)/8 if pitch else 0.,
            (max(pitch)-min(pitch))/10 if pitch else 0.,
            (max(at_end)-19)/9 if at_end else 0.,bool(at_end)]
    return y,v,np.concatenate((z,extras)).astype(np.float32)

def logistic(a):return 1/(1+np.exp(-a))
def softmax(a):
    y=np.exp(a-np.max(a))
    return y/y.sum()

@lru_cache(None)
def model():
    return dict(np.load('models/history.npz',allow_pickle=False))

def predict(x,state):
    p=model()
    prev,h=state
    a,b,c=(p['inp']@prev+p['bi']).reshape(3,-1)
    d,e,f=(p['rec']@h+p['bh']).reshape(3,-1)
    r=logistic(a+d);g=logistic(b+e)
    h=g*h+(1-g)*np.tanh(c+r*f)
    z=p['score']@x+p['bs']+p['skip']@prev+p['mem']@h
    return (p['out']@np.tanh(z)+p['bo'])/p['temperature'],h

def start():return np.zeros(18,np.float32),np.zeros(32,np.float32)
