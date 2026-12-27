"""A small gated sequence predictor and exact reference for truncated gradients."""
from pathlib import Path
import sys,time
from collections import Counter
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import law98 as law
from matrix98 import WIDTH,HIDDEN
T=law.TARGETS;K=law.RHYTHMS

def initial(name,seed=9801,dtype=np.float32):
    f=WIDTH[name];n=HIDDEN.get(name,0)
    rng=np.random.default_rng(seed)
    p=dict(D=np.zeros((f,T)),c=np.zeros(T))
    if n:
        def mat(a,b):return rng.normal(0.,(2/(a+b))**.5,(a,b))
        p.update(U=mat(f,2*n),W=mat(n,2*n),b=np.r_[-np.ones(n),np.zeros(n)],V=mat(n,T))
    return {k:x.astype(dtype)for k,x in p.items()}

def forward(p,data,reset=None):
    dtype=p['D'].dtype
    x=np.asarray(data.x[:,:len(p['D'])],dtype=dtype,order='C')
    logits=x@p['D']+p['c']
    if 'U'not in p:return logits,(x,)
    n=p['V'].shape[0]
    layout=np.concatenate((x@p['U']+p['b'],np.zeros((1,2*n),dtype=dtype)))[data.idx]
    state=np.zeros((len(layout)+1,layout.shape[1],n),dtype=dtype)
    G=np.empty_like(state[:-1]);C=np.empty_like(G)
    link=data.link
    if reset is not None:
        link=link.copy()
        if reset=='zero':link.fill(False)
        elif isinstance(reset,int):
            assert reset>=1
            link&=np.r_[data.beat%reset!=0,False][data.idx,None]
        else:raise ValueError(reset)
    for j,z in enumerate(layout):
        state[j+1],G[j],C[j]=law.advance(state[j]*link[j],z,p)
    hidden=state[1:].reshape(-1,n)[data.inv]
    logits+=hidden@p['V']
    return logits,(x,hidden,state[:-1]*link,G,C,link)

def backward(p,data,tape,delta,truncate=law.WINDOW):
    x=tape[0]
    grad=dict(D=x.T@delta,c=delta.sum(axis=0))
    if 'U'not in p:return grad
    _,h,prev,g,c,link=tape
    n=h.shape[-1]
    grad['V']=h.T@delta
    dh=np.concatenate((delta@p['V'].T,np.zeros((1,n),dtype=delta.dtype)))[data.idx]
    dz=np.empty((*g.shape[:2],n*2),dtype=delta.dtype)
    dz[...,:n]=g*(1-g)*(c-prev)
    dz[...,n:]=g*(1-c*c)
    one=1-g;wt=p['W'].T
    stop=np.r_[data.beat%truncate==0,True][data.idx]if truncate else np.zeros(data.idx.shape,bool)
    free=link&~stop[...,None]
    for j in reversed(range(len(g))):
        dz[j,:,:n]*=dh[j];dz[j,:,n:]*=dh[j]
        if j:dh[j-1]+=(dh[j]*one[j]+dz[j]@wt)*free[j]
    grad['W']=prev.reshape(-1,n).T@dz.reshape(-1,n*2)
    raw=dz.reshape(-1,n*2)[data.inv]
    grad['U']=x.T@raw
    grad['b']=raw.sum(axis=0)
    return grad

def objective(y,z,weight):
    x=z[:,:K]
    left=x-x.max(axis=1,keepdims=True)
    ce=np.log(np.exp(left).sum(axis=1))-(left*y[:,:K]).sum(axis=1)
    raw=z[:,K:];bits=y[:,K:]
    bce=(np.logaddexp(0,raw)-bits*raw).mean(axis=1)
    p=law.probabilities(z)
    dz=p-y;dz[:,K:]/=T-K
    return np.sum((ce+bce)*weight),dz*weight[:,None]
def loss_grad(p,data,w,truncate=law.WINDOW,l2=.0003,reset=None):
    z,state=forward(p,data,reset)
    loss,delta=objective(data.y,z,w.astype(z.dtype))
    grad=backward(p,data,state,delta,truncate)
    if l2:
        for k,x in p.items():
            if x.ndim!=2:continue
            loss+=.5*l2*np.sum(x*x)
            grad[k]+=l2*x
    return float(loss),grad

def adam(p,grad,m,v,t,rate):
    norm=sum(float(np.sum(x*x))for x in grad.values())**.5
    scale=1./max(1.,norm)
    for k,x in grad.items():
        g=x*scale
        m[k]=.9*m[k]+.1*g
        v[k]=.999*v[k]+.001*g*g
        p[k]-=rate*(m[k]/(1-.9**t))/(np.sqrt(v[k]/(1-.999**t))+1.e-8)
    return norm

def optimize(data,name,seed=9801,steps=80,start=None,adapt=None,**opts):
    p=initial(name,seed)if start is None else {k:x.copy()for k,x in start.items()}
    w=data.weights(adapt)
    zero=lambda:{k:np.zeros_like(x)for k,x in p.items()}
    m=zero();v=zero()
    train=[];tic=time.monotonic()
    for t in range(1,steps+1):
        rate=.002 if start is not None else (.012 if name in HIDDEN else .035)*(1/3 if t>60 else 1)
        loss,g=loss_grad(p,data,w,**opts)
        norm=adam(p,g,m,v,t,rate)
        if not np.isfinite(norm+loss):raise ValueError('diverged')
        if t==1 or t%8==0:train.append(dict(epoch=t,train=round(loss,7),norm=round(norm,7)))
    return p,train,round(time.monotonic()-tic,2)
