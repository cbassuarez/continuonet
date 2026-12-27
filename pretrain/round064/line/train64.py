"""Recurrent forecast, finite differences and signed-byte feedback on relative movements."""
from pathlib import Path
import sys,math,json
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import law64 as law

def q8(a):
    scale=float(abs(a).max())/127. or 1.
    q=np.rint(a/scale).clip(-127,127).astype(np.int8)
    return q,scale

def pack(w,depth):
    data=dict(max=depth,params={})
    for k,v in w.items():
        q,s=q8(v)
        data['params'][k]=dict(q=q.tolist(),scale=s)
    return data

def create(width=16):
    g=np.random.default_rng(64001)
    size=len(law.features([1,1])[0])
    return dict(W=g.normal(0,.28,(size,width)),U=np.linalg.qr(g.normal(size=(width,width)))[0]*.84,
            b=np.zeros(width),V=g.normal(0,.22,(width,3)),a=np.zeros(3))
def encode(xs,depth):
    v=np.zeros((depth,len(xs),len(law.features([1,1])[0])))
    for i,x in enumerate(xs):
        z=law.features(x[-depth:])
        v[-len(z):,i,:]=z
    return v

def forward(w,batch):
    seq=[]
    h=np.zeros((batch.shape[1],len(w['b'])))
    for v in batch:
        mask=(v[:,1:2]!=0)
        g=np.tanh(v@w['W']+h@w['U']+w['b'])
        seq.append((v,h,g,mask))
        h=np.where(mask,g,h)
    z=h@w['V']+w['a']
    p=np.exp(z-z.max(axis=1,keepdims=True))
    return p/p.sum(1,keepdims=True),h,seq

def step(w,batch,y,byte=False):
    p,h,seq=forward(w,batch)
    n=len(y)
    value=-np.log(p[np.arange(n),y]).mean()
    def feedback(z):
        if not byte:return z
        i,s=q8(z)
        return i*s
    dv=p.copy()
    dv[np.arange(n),y]-=1
    dv=feedback(dv/n)
    grad={k:np.zeros_like(v) for k,v in w.items()}
    grad['V']=h.T@dv
    grad['a']=dv.sum(0)
    error=feedback(dv@w['V'].T)
    for v,last,g,mask in reversed(seq):
        gate=feedback(np.where(mask,error*(1-g*g),0.))
        grad['W']+=v.T@gate
        grad['b']+=gate.sum(0)
        grad['U']+=last.T@gate
        error=feedback(gate@w['U'].T+np.where(mask,0.,error))
    return float(value),{k:feedback(v)for k,v in grad.items()}

def check():
    x=[(1,-3),(2,-1,3),(-4,-3,4,-5),(-2,5,3),(-3,4,-4,4,-4,5,2,2)]
    assert law.features(x[3])==law.features([2,-5,-3])
    assert list(law.codes((1,-2,2)))==list(law.codes((-1,2,-2)))
    v=encode(x,8);y=np.array([1,0,2,1,1])
    w=create(4)
    value,grads=step(w,v,y)
    other,dq=step(w,v,y,True)
    assert other==value
    n=0
    worst=0.
    for k,g in grads.items():
        for j in np.ndindex(g.shape):
            n+=1
            old=w[k][j]
            def loss(e):
                w[k][j]=old+e
                return -np.log(forward(w,v)[0][np.arange(len(y)),y]).mean()
            d=(loss(1e-5)-loss(-1e-5))/2e-5
            w[k][j]=old
            worst=max(worst,abs(g[j]-d))
    a,b=(np.concatenate([g[k].ravel()for k in w])for g in (grads,dq))
    angle=float(a@b/np.linalg.norm(a)/np.linalg.norm(b))
    assert worst<1e-8 and .99<angle<1
    for qt in [False,True]:
        p=law.dequant(pack(w,8)) if qt else w
        result=forward(p,v)[0]
        np.testing.assert_allclose(result,[law.network(p,xi)for xi in x],rtol=1.e-12,atol=1.e-14)
    # Pad with fewer inactive steps without changing the finite sequence.
    np.testing.assert_allclose(forward(w,v[:,:4])[0],forward(w,v[-4:,:4])[0])
    return dict(directions=n,maxError=float(worst),cosine=angle)

def fit(data,depth,*,subset='all',initial=None,byte=False):
    indices=np.flatnonzero(data.tags[subset])
    X=encode([data.x[i]for i in indices],depth)
    y=data.y[indices]
    rel=data.weight(subset)[indices]
    prob=.5*rel+.5*data.freq[indices]/data.freq[indices].sum()
    warm=initial is not None
    epochs=4 if warm else 18
    rng=np.random.default_rng(64009+int(warm))
    w={k:v.copy() for k,v in (initial if warm else create()).items()}
    first={k:np.zeros_like(v)for k,v in w.items()}
    second={k:np.zeros_like(v)for k,v in w.items()}
    loss=[]
    update=0
    batches=math.ceil(data.freq[indices].sum()/128)
    for epoch in range(epochs):
        scale=(.0012 if warm else .004)*(.2+.8*(1-epoch/epochs))
        samples=rng.choice(len(y),size=(batches,128),p=prob)
        errors=[]
        for sample in samples:
            value,grad=step(w,X[:,sample],y[sample],byte)
            errors.append(value)
            update+=1
            for k,g in grad.items():
                # Decoupled weight decay leaves the rounded gradients intact.
                first[k]=.9*first[k]+.1*g
                second[k]=.999*second[k]+.001*g*g
                m=first[k]/(1-.9**update)
                v=second[k]/(1-.999**update)
                w[k]=w[k]*(1-scale*.0004)-scale*m/(np.sqrt(v)+1.e-8)
        loss.append(float(np.mean(errors)))
    assert all(np.isfinite(v).all()for v in w.values())
    return w,dict(depth=depth,byteFeedback=byte,warm=warm,subset=subset,updates=update,
                  parameters=sum(v.size for v in w.values()),onlineLoss=loss)
if __name__=='__main__':print(check())
