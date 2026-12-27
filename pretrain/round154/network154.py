"""A small gated sequence model with independent truncated reverse pass."""
import numpy as np

WIDTH=12
HIDDEN=8

def design(rows,steps,kind=np.float32):
    # Low, middle, high. Last relative move. Shape and widths are observable
    # before predicting the next choice. There is no grid or time ingredient.
    x=np.zeros((steps,len(rows),WIDTH),dtype=kind)
    mask=np.zeros((steps,len(rows),1),dtype=kind)
    for n,row in enumerate(rows):
        a=[int(c)for c in row.ranks[-steps:]]
        for t,m in enumerate(a,-len(a)):
            mask[t,n]=1
            r=x[t,n];r[m]=1
            if t!=-len(a):
                d=m-a[t+len(a)-1]
                assert d in (-2,-1,1,2)
                r[3+(-2,-1,1,2).index(d)]=1
            r[7:]=[row.shape=='triad',row.shape=='octave',row.shape=='open',
                   min(1.,row.lo/8),min(1.,row.hi/8)]
    return x,mask

def start(seed=154012,dtype=np.float32):
    rng=np.random.default_rng(seed)
    h=HIDDEN
    def draw(u,v):return rng.standard_normal((u,v))*np.sqrt(2./(u+v))
    return {k:v.astype(dtype)for k,v in dict(U=draw(WIDTH,2*h),W=draw(h,2*h),
        b=np.r_[-np.ones(h),np.zeros(h)],V=draw(h,1)[:,0],skip=np.zeros(WIDTH),
        intercept=np.zeros(1)).items()}

def quant(x,precision):
    level=2**(precision-1)-1
    scale=float(np.abs(x).max())/level or 1.
    return np.rint(x/scale).clip(-level,level).astype(np.int8),scale

def encode(p,precision):
    out={}
    for k,v in p.items():
        a,s=quant(v,precision)
        out[k]=[a.tolist(),s]
    return out

def decode(obj):
    return {k:np.asarray(a,dtype=np.float32)*s for k,(a,s)in obj.items()}

def logistic(z):
    return 1/(1+np.exp(-np.clip(z,-40.,40.)))

def forward(p,data):
    x,valid=data
    n=HIDDEN
    prev=np.zeros((len(x[0]),n),x.dtype)
    blocked=x@p['U']+p['b']
    tape=[]
    for t in range(len(x)):
        a=blocked[t]+prev@p['W']
        z=valid[t]*logistic(a[:,:n])
        candidate=np.tanh(a[:,n:])
        tape.append((prev,z,candidate))
        prev=prev+z*(candidate-prev)
    return prev@p['V']+x[-1]@p['skip']+p['intercept'][0],(x,tape,prev)

def reverse(p,tape,delta,byte=False):
    x,cache,final=tape
    result=dict(U=np.zeros_like(p['U']),W=np.zeros_like(p['W']),b=np.zeros_like(p['b']),
                V=final.T@delta,skip=x[-1].T@delta,intercept=np.sum(delta,keepdims=True))
    state=delta[:,None]*p['V']
    for t in range(len(x)-1,-1,-1):
        prev,z,c=cache[t]
        if byte:
            a,s=quant(state,8)
            state=a.astype(state.dtype)*s
        # A padded prefix has z=0 and no input or recurrent gradient.
        partial=np.concatenate([state*z*(1-z)*(c-prev),state*z*(1-c*c)],axis=1)
        result['U']+=x[t].T@partial
        result['W']+=prev.T@partial
        result['b']+=partial.sum(axis=0)
        state=state*(1-z)+partial@p['W'].T
    return result

def objective(p,data,y,w,byte=False):
    pred,tape=forward(p,data)
    loss=(np.logaddexp(0,pred)-pred*y)@w
    return loss,reverse(p,tape,(logistic(pred)-y)*w,byte)

def train(p,data,y,w,steps=64,rate=.026,byte=False):
    # Same initial parameters, batch and optimizer in both reverse passes.
    m={k:np.zeros_like(v)for k,v in p.items()}
    s={k:v.copy()for k,v in m.items()}
    for i in range(1,steps+1):
        loss,g=objective(p,data,y,w,byte)
        assert np.isfinite(loss)
        for k,v in p.items():
            m[k]=.9*m[k]+.1*g[k]
            s[k]=.99*s[k]+.01*g[k]**2
            d=m[k]/(1-.9**i)/(np.sqrt(s[k]/(1-.99**i))+1.e-7)
            v-=rate*(d+v*.002)
    return p

def check():
    rng=np.random.default_rng(154009)
    x=rng.normal(size=(7,5,WIDTH))
    valid=np.zeros((7,5,1))
    for j,k in enumerate([2,3,4,5,7]):valid[-k:,j]=1
    data=x,valid
    w=rng.uniform(size=5);w/=w.sum()
    y=np.array([0.,1.,0.,1.,1.])
    p=start(dtype=np.float64)
    native,g=objective(p,data,y,w)
    errors=[]
    for k,v in p.items():
        for ix in np.ndindex(v.shape):
            a=v[ix];e=2e-5
            def loss(t):
                v[ix]=t
                u=forward(p,data)[0]
                return (np.logaddexp(0,u)-u*y)@w
            approx=(loss(a+e)-loss(a-e))/(2*e)
            v[ix]=a
            errors.append(abs(approx-g[k][ix]))
    error=max(errors)
    assert error<2.e-8
    for j,n in enumerate(valid.sum(axis=0)[:,0].astype(int)):
        assert np.isclose(forward(p,(x[-n:,j:j+1],valid[-n:,j:j+1]))[0][0],forward(p,data)[0][j])
    _,q=objective(p,data,y,w,True)
    cat=lambda d:np.concatenate([v.flatten()for v in d.values()])
    a,b=cat(g),cat(q)
    return dict(parameters=len(a),maxCentralError=round(float(error),13),
        cosine=round(float(a@b/(np.linalg.norm(a)*np.linalg.norm(b))),8))

if __name__=='__main__':print(check())
