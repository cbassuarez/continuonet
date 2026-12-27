"""One causal pass for the upper pulse forecast. Training shares this exact step."""
import numpy as np
WINDOW=24
RHYTHMS=11
TARGETS=16
def logistic(z):
    return .5*(1+np.tanh(.5*z))

def advance(h,inputs,v):
    z=inputs+h@v['W']
    gate=logistic(z[...,:h.shape[-1]])
    proposal=np.tanh(z[...,h.shape[-1]:])
    return h+gate*(proposal-h),gate,proposal

def one(x,h,v):
    y=x@v['D']+v['c']
    if 'U'in v:
        h,g,z=advance(h,x@v['U']+v['b'],v)
        y+=h@v['V']
    return y,h
def probabilities(logits):
    p=logits[...,:RHYTHMS]
    ex=np.exp(p-p.max(axis=-1,keepdims=True))
    return np.concatenate((ex/ex.sum(axis=-1,keepdims=True),logistic(logits[...,RHYTHMS:])),axis=-1)
