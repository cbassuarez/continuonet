"""Precision experiments around the locked gated learner. Rounding is explicit."""
from pathlib import Path
import sys
import numpy as np
D=Path(__file__).resolve().parent
R=D.parent/'round098'
L=D.parents[1]/'local'/D.name
sys.path[:0]=[str(D),str(R)]
import learn98 as learn
from learn98 import law
from codec99 import rounded

def half(x):return x.astype(np.float16).astype(np.float32)
def mixed_forward(p,data):
    x=data.x
    n=len(p['V'])
    a=half(x@p['U']+p['b'])
    layout=np.r_[a,np.zeros((1,n*2),'f')][data.idx]
    prev=np.zeros((*layout.shape[:2],n),'f')
    G=np.empty_like(prev);C=np.empty_like(prev)
    h=np.zeros_like(prev[0]);rows=np.empty_like(prev)
    for j,z in enumerate(layout):
        prev[j]=h*data.link[j]
        h,G[j],C[j]=law.advance(prev[j],z,p)
        rows[j]=h=half(h)
    hidden=rows.reshape(-1,n)[data.inv]
    return x@p['D']+p['c']+hidden@p['V'],(x,hidden,prev,G,C,data.link)

def hidden_backward(p,data,tape,delta,bits=None):
    """Quantize only the gradient flowing between adjacent times."""
    x,h,prev,g,c,link=tape
    grad=dict(D=x.T@delta,c=delta.sum(axis=0),V=h.T@delta)
    n=p['V'].shape[0]
    dh=np.r_[delta@p['V'].T,np.zeros((1,n),delta.dtype)][data.idx]
    dz=np.empty((*g.shape[:2],n*2),dtype=delta.dtype)
    dz[...,:n]=g*(1-g)*(c-prev)
    dz[...,n:]=g*(1-c*c)
    stay=1-g;wt=p['W'].T
    free=link&~np.r_[data.beat%law.WINDOW==0,True][data.idx,None]
    for j in reversed(range(len(g))):
        dz[j,:,:n]*=dh[j];dz[j,:,n:]*=dh[j]
        if j:
            through=(dh[j]*stay[j]+dz[j]@wt)*free[j]
            if bits:through=rounded(through.T,bits).T
            dh[j-1]+=through
    grad['W']=prev.reshape(-1,n).T@dz.reshape(-1,2*n)
    raw=dz.reshape(-1,2*n)[data.inv]
    grad['U']=x.T@raw
    grad['b']=raw.sum(axis=0)
    return grad

def as_weights(p,wbits):
    if not wbits:return p
    if wbits==16:return {k:half(x)for k,x in p.items()}
    return {k:rounded(x,wbits)if x.ndim==2 else x for k,x in p.items()}
def trial(data,master=32,wbits=None,gbits=None,hbits=None,feedback=False):
    dtype=np.float64 if master==64 else np.float32
    p=learn.initial('long',9801,dtype)
    weight=data.weights().astype(dtype)
    zeros=lambda:{k:np.zeros_like(x)for k,x in p.items()}
    m=zeros();v=zeros()
    residual=zeros()if feedback else None
    trace=[]
    for t in range(1,81):
        q=as_weights(p,wbits)
        z,tape=(mixed_forward if wbits==16 else learn.forward)(q,data)
        loss,dz=learn.objective(data.y,z,weight)
        g=hidden_backward(q,data,tape,dz,hbits)if hbits else learn.backward(q,data,tape,dz)
        energy=0.;change=0.
        for k,x in p.items():
            if x.ndim==2:
                loss+=.5*.0003*np.sum(x*x)
                g[k]+=.0003*x
            if gbits:
                exact=g[k]
                pending=g[k]+residual[k] if feedback else g[k]
                g[k]=rounded(pending,gbits)
                if feedback:residual[k]=pending-g[k]
                energy+=float(np.sum(exact**2))
                change+=float(np.sum((exact-g[k])**2))
        norm=learn.adam(p,g,m,v,t,.012*(1/3 if t>60 else 1))
        if not np.isfinite(norm+loss):raise ValueError('training')
        if t in (1,8,16,32,48,64,80):
            trace.append(dict(epoch=t,objective=round(float(loss),7),
                relativeGradientChange=round((change/max(energy,1.e-24))**.5,6)if gbits else None))
    return p,trace
