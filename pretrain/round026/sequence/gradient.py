"""One observation after each prediction. Inputs are earlier committed spans only."""
import numpy as np

PENALTY=.001
SEED=26041
NAMES=('W','U','G','v')


def initialize(width):
    rand=np.random.default_rng(SEED)
    return dict(W=rand.normal(0,.18,(5,width)),G=rand.normal(0,.18,(5,width)),
        U=rand.normal(0,.28/np.sqrt(width),(width,width)),v=np.zeros((width,1)))


def compress(a,bits=8):
    cap=(1<<(bits-1))-1
    scale=(np.max(np.abs(a)) or 1.)/cap
    q=np.rint(a/scale).astype(np.int8)
    assert np.max(np.abs(q))<=cap
    if bits==4:
        assert a.size%2==0
        z=q.ravel()&15
        q=(z[::2]|(z[1::2]<<4)).astype(np.uint8)
    return q,scale


def expand(q,scale,bits,shape):
    if bits==4:
        v=np.stack([q&15,q>>4],axis=1).astype(np.int8).reshape(shape)
        q=np.where(v>7,v-16,v)
    return q*scale


def quantize(a,bits=8):
    return expand(*compress(a,bits),bits,a.shape)


def logistic(z):
    return 1/(1+np.exp(-z))


def step(parameters,panel,*,span=0,mode='full',learn=True,boundary=None,reset=0):
    # h[t] is state going into position t. The t-th activity enters h[t+1].
    dtype=np.float32 if mode=='mixed' else np.float64
    w,u,g,v=(parameters[k].astype(dtype,copy=False) for k in NAMES)
    x=panel['x'].astype(dtype,copy=False)
    mask=panel['valid'].astype(dtype,copy=False)
    t,n,_=x.shape
    h=np.zeros((t+1,n,len(v)),dtype=dtype)
    c=x@w
    gate=logistic(x@g-1)
    for j in range(t):
        if boundary is not None and j%span==0:
            h[j]=boundary[j]
        if reset and j%reset==0:
            h[j]=0.
        c[j]=np.tanh(c[j]+h[j]@u)
        h[j+1]=mask[j]*(h[j]+gate[j]*(c[j]-h[j]))
    pred=panel['b'].astype(dtype)+(h[:-1]@v)[...,0]
    wgt=panel['w'].astype(dtype,copy=False)
    y=panel['y'].astype(dtype,copy=False)
    loss=float((wgt*(np.logaddexp(0.,pred)-pred*y)).sum())
    if not learn:
        return loss,pred
    def product(a,b):
        return a.reshape(-1,a.shape[-1]).T@b.reshape(-1,b.shape[-1])
    loss+=.5*PENALTY*sum(np.square(a).sum() for a in parameters.values())
    error=(wgt*(logistic(pred)-y))[...,None]
    if mode=='back8':
        error=quantize(error)
    grad=dict(v=product(h[:-1],error))
    dc=np.empty_like(c)
    dg=np.empty_like(c)
    adj=np.zeros_like(h[0])
    for j in range(t-1,-1,-1):
        d=adj*mask[j]
        dc[j]=d*gate[j]*(1-c[j]**2)
        dg[j]=d*(c[j]-h[j])*gate[j]*(1-gate[j])
        adj=error[j]*v.T+d*(1-gate[j])+dc[j]@u.T
        if span and j%span==0:
            adj.fill(0.)
        elif mode=='back8':
            adj=quantize(adj)
    grad.update(W=product(x,dc),U=product(h[:-1],dc),G=product(x,dg))
    for k in grad:
        grad[k]=grad[k].astype(float)+PENALTY*parameters[k]
        if mode=='back8':
            grad[k]=quantize(grad[k])
    return loss,grad,h


def checks():
    rng=np.random.default_rng(6710)
    r=dict(x=rng.normal(size=(21,3,5)),valid=rng.integers(0,2,(21,3,1)),y=rng.integers(0,2,(21,3)),
           w=np.full((21,3),1/63),b=rng.normal(size=(21,3)))
    p=initialize(4)
    p['v'][:]=.45
    errors={}
    for cut in (0,8,16):
        _,g,h=step(p,r,span=cut)
        def cost():
            return step(p,r,span=cut,boundary=h if cut else None)[0]
        diffs=[]
        for key in NAMES:
            m=p[key]
            for i in np.ndindex(m.shape):
                old=m[i];delta=1e-5
                m[i]=old+delta
                hi=cost()
                m[i]=old-delta
                lo=cost()
                m[i]=old
                diffs.append(abs((hi-lo)/(2*delta)-g[key][i]))
        errors[cut]=max(diffs)
        assert max(diffs)<1.e-8
    original=step(p,r,learn=False)[1]
    r['x'][13:]+=1.
    changed=step(p,r,learn=False)[1]
    assert np.array_equal(original[:14],changed[:14])
    return errors


def train(panels,width,mode,span,*,fixed=None):
    p=initialize(width)
    m={k:np.zeros_like(a) for k,a in p.items()}
    v={k:np.zeros_like(a) for k,a in p.items()}
    best=(float('inf'),0,None)
    curve=[]
    for i in range(101):
        if fixed is not None and i==fixed:
            return p,dict(width=width,step=i)
        if fixed is None and i%5==0:
            dev=step(p,panels['dev'],learn=False)[0]
            curve.append([i,step(p,panels['train'],learn=False)[0],dev])
            if dev<best[0]:
                best=(dev,i,{k:a.copy() for k,a in p.items()})
        if i==100:
            break
        _,grad,_=step(p,panels['train'],mode=mode,span=span)
        for k,d in grad.items():
            m[k]=.9*m[k]+.1*d
            v[k]=.999*v[k]+.001*d*d
            p[k]-=.02*(m[k]/(1-.9**(i+1)))/(np.sqrt(v[k]/(1-.999**(i+1)))+1e-8)
    return best[2],dict(width=width,mode=mode,span=span,step=best[1],curve=curve)
