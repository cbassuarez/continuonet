"""Predict the current bass key's gate class from earlier realized intervals.
All gradient, teacher-forcing and loss arrays are kept inside the local run.
"""
from pathlib import Path
import json,sys,time,math
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from data import collect,D,CUT
from hashlib import sha256
OUT=D.parents[2]/'local/round061/bass'
def batch(seqs):
    n=max(map(len,seqs))
    x=np.zeros((n,len(seqs),16));y=np.zeros(x.shape[:2],int);valid=np.zeros_like(y,bool)
    artist=np.zeros_like(y);work=np.zeros_like(y);semitone=valid.copy();steady=valid.copy()
    names=sorted({seq[0]['musician'] for seq in seqs})
    for j,s in enumerate(seqs):
        for i,r in enumerate(s):
            x[i,j]=r['x'];y[i,j]=r['y'];valid[i,j]=True
            artist[i,j]=names.index(r['musician']);work[i,j]=r['work']
            semitone[i,j]=r['down'];steady[i,j]=r['seconds']>=1.5
    return dict(x=x,y=y,valid=valid,work=work,artist=artist,half=semitone,long=steady)
N=12
def init(kind,seed):
    rng=np.random.default_rng(seed)
    normal=lambda *s:rng.normal(size=s)*.19
    params=[normal(17,N),normal(N+1,5)]
    if kind=='memory':params.append(normal(N,N))
    return params
def features(b,kind):
    x=b['x'].copy()
    if kind=='score':x[:,:,12:]=0
    elif kind in ('recent','memory'):x[:,:,14:]=0
    return np.concatenate([x,np.ones((*x.shape[:2],1))],axis=2)
def quantize(w,bits,back=False):
    peak=2**(bits-1)-1
    scale=np.maximum(np.max(abs(w),axis=0 if w.ndim==2 and not back else None),1e-12)/peak
    return np.rint(w/scale)*scale
def forward(params,b,x,steps=16):
    n,r=x.shape[:2]
    recurrent=len(params)==3
    h=np.zeros((n,r,N));pre=x@params[0]
    if recurrent:
        v=np.zeros_like(h);z=np.zeros_like(h)
        for t in range(n):
            v[t]=h[t-1]*b['x'][t,:,13,None]
            z[t]=np.tanh(pre[t]+v[t]@params[2])
            h[t]=.75*v[t]+.25*z[t]
    else:
        h=np.tanh(pre);v=z=None
    logits=h@params[1][:-1]+params[1][-1]
    scores=np.exp(logits-logits.max(2,keepdims=True))
    pred=scores/scores.sum(2,keepdims=True)
    return pred,(h,v,z)
def backward(params,b,x,pred,state,steps=16):
    h,v,z=state
    e=pred.copy()
    np.put_along_axis(e,b['y'][...,None],np.take_along_axis(e,b['y'][...,None],axis=2)-1,axis=2)
    e*=b['valid'][...,None]/b['valid'].sum()
    def cross(a,b):return a.reshape(-1,a.shape[-1]).T@b.reshape(-1,b.shape[-1])
    output=np.vstack((cross(h,e),e.sum(axis=(0,1))))
    eh=e@params[1][:-1].T
    if v is None:
        return [cross(x,eh*(1-h*h)),output]
    grad=np.zeros_like(h)
    tail=0.
    for t in range(len(x)-1,-1,-1):
        err=eh[t]+tail
        grad[t]=.25*err*(1-z[t]*z[t])
        tail=(grad[t]@params[2].T+.75*err)*b['x'][t,:,13,None] if t%steps else 0.
    return [cross(x,grad),output,cross(v,grad)]

def nll(p,b,ix):
    return float(-np.log(np.take_along_axis(p,b['y'][...,None],axis=2)[...,0][ix]).mean())
def check(b):
    sample={k:a[:9,:3]for k,a in b.items()}
    p=init('memory',6101);x=features(sample,'memory')
    y,h=forward(p,sample,x)
    g=backward(p,sample,x,y,h)
    errors=[]
    for i,w in enumerate(p):
        for j in range(0,w.size,11):
            old=w.flat[j]
            def at(t):
                w.flat[j]=old+t
                return nll(forward(p,sample,x)[0],sample,sample['valid'])
            d=(at(1e-5)-at(-1e-5))/2e-5
            w.flat[j]=old
            errors.append(abs(d-g[i].flat[j]))
    assert max(errors)<1e-7
    alt=x.copy();alt[5:] *= -1
    assert np.array_equal(y[:5],forward(p,sample,alt)[0][:5])
    return dict(tested=len(errors),max_error=max(errors))
def train(kind,b,seed,qat=False):
    x=features(b,kind);p=init(kind,seed)
    m=[np.zeros_like(w)for w in p];v=[a.copy() for a in m]
    history=[]
    for i in range(1,61):
        f=[quantize(w,8)for w in p]if qat else p
        pred,state=forward(f,b,x)
        g=backward(f,b,x,pred,state)
        if i in (1,10,20,40,60):history.append(nll(pred,b,b['valid']))
        for j,a in enumerate(g):
            if qat:a=quantize(a,8,True)
            m[j]=.9*m[j]+.1*a;v[j]=.999*v[j]+.001*a*a
            p[j]-=.012*m[j]/(1-.9**i)/(np.sqrt(v[j]/(1-.999**i))+1.e-8)
    return p,history
def metrics(p,b,ix,ref=None):
    y=b['y'][ix];p0=p[ix]
    if not len(y):return dict(n=0)
    label=y[:,None]>np.arange(4)
    prob=1-p0.cumsum(1)[:,:4]
    s=prob[:,2];z=label[:,2]
    ece=0.
    for j in range(10):
        mask=np.minimum(9,(10*s).astype(int))==j
        if mask.any():ece+=float(mask.mean()*abs(z[mask].mean()-s[mask].mean()))
    return dict(n=int(ix.sum()),nll=round(nll(p,b,ix),7),brier=round(float(np.mean((label-prob)**2)),7),
         observed80=round(float(z.mean()),6),forecast80=round(float(s.mean()),6),ece80=round(ece,6),
         changed=int(sum(p0.argmax(1)!=ref[ix].argmax(1)))if ref is not None else 0,
         crossed80=int(sum((s>=.5)!=((1-ref[ix,:3].sum(1))>=.5)))if ref is not None else 0)
def rate(p,b,f=None):
    return {str(k):metrics(p,b,b['valid']&(b['work']==k),f)for k in (4,5)}
def intervene(model,b,x):
    base=forward(model,b,x)[0]
    out={}
    for lag in (8,16):
        diff=[];changed=0
        # Feature t+1 contains the completed key at t. Change only that
        # observation. The written input and every following observation stay fixed.
        for pos in range(lag,len(x)):
            start=pos-lag+1
            keep=b['valid'][pos]&b['x'][start:pos+1,:,13].astype(bool).all(0)
            if not keep.any():continue
            partial={k:a[:pos+1]for k,a in b.items()}
            z=x[:pos+1].copy()
            z[start,:,12]=np.where(z[start,:,12]>0,-1.05,.8)
            other=forward(model,partial,z)[0][-1,keep]
            earlier=base[pos,keep]
            diff.extend(abs(earlier[:,3:].sum(1)-other[:,3:].sum(1)))
            changed+=int(sum(earlier.argmax(1)!=other.argmax(1)))
        out[str(lag)]=dict(count=len(diff),median=float(np.median(diff)),maximum=float(max(diff)),classes=changed)
    return out
def describe(params):
    return dict(float64=sum(v.nbytes for v in params),
        int8=sum(w.size+4*w.shape[1] for w in params),int4=sum((w.size+1)//2+4*w.shape[1] for w in params))
def main():
    data=collect()
    trainset=batch([s for s in data if s[0]['work']<=3])
    test=batch([s for s in data if s[0]['work']>3])
    report=dict(gradients=check(trainset),trainRows=int(trainset['valid'].sum()),runs={})
    prior=np.bincount(trainset['y'][trainset['valid']],minlength=5)+1
    report['constant']=rate(np.broadcast_to(prior/prior.sum(),test['y'].shape+(5,)),test)
    for seed in [6101,6102]:
        results={}
        for arm in ('score','recent','running','memory','qat'):
            kind='memory' if arm=='qat' else arm
            start=time.perf_counter()
            p,h=train(kind,trainset,seed,arm=='qat')
            clock=time.perf_counter()-start
            x=features(test,kind)
            y=forward(p,test,x)[0]
            result=dict(train=h,seconds=round(clock,4),size=describe(p),float=rate(y,test))
            for bits in [8,4]:
                q=[quantize(w,bits)for w in p]
                z=forward(q,test,x)[0]
                result['q'+str(bits)]=rate(z,test,y)
                if bits==8:
                    result['longDown']={w:metrics(z,test,(test['work']==w)&test['half']&test['long'],y)for w in (4,5)}
                    if arm in ('memory','qat'):result['intervene']=intervene(q,test,x)
            results[arm]=result
            np.savez(OUT/f'{arm}-{seed}.npz',*p)
            print(seed,arm,[(v['nll'],v['brier'])for v in result['q8'].values()],flush=True)
        report['runs'][seed]=results
    report['pass']=all(r['memory']['q8'][w][metric]<r[rival]['q8'][w][metric]for r in report['runs'].values()
        for w in ('4','5')for metric in ('nll','brier')for rival in ('score','running'))
    print('eligible',report['pass'])
    (D/'results.json').write_text(json.dumps(report,indent=1)+'\n')
if __name__=='__main__':main()
