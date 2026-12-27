"""R024 backward horizon and compression test. One expression of the R022 movement objective."""
from pathlib import Path
import json
import sys
import time
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'local/round024/sequence'
sys.path.insert(0,str(ROOT/'pretrain/round022/movement'))
import fit22 as old
import movement22 as m
REG=.003
MATRICES=('W','E','V')


def quantized(v,bits):
    high=(1<<(bits-1))-1
    scale=np.max(np.abs(v),axis=0)/high
    scale[scale==0]=1
    q=np.clip(np.rint(v/scale),-high,high).astype(np.int8)
    return q,scale


def pack(params,mu,sd,bits):
    out=dict(mean=mu,scale=sd,bits=np.array(bits))
    for name,a in params.items():
        if bits>=32 or name not in MATRICES:
            out[name]=a.astype(np.float32 if bits==32 else np.float64)
            continue
        q,sc=quantized(a,bits)
        out[name+'_shape']=np.array(a.shape)
        out[name+'_scale']=sc
        if bits==4:
            u=(q.ravel().astype(np.uint8)&15)
            assert len(u)%2==0
            q=u[::2]|(u[1::2]<<4)
            assert q.nbytes*2==a.size
        out[name+'_q']=q
    return out


def load(path):
    with np.load(path,allow_pickle=False) as src:
        bundle=dict(src)
    stored=sum(a.nbytes for a in bundle.values())
    bits=int(bundle['bits'])
    data={k:v for k,v in bundle.items() if '_' not in k and k!='bits'}
    if bits<32:
        for k in MATRICES:
            q=bundle[k+'_q']
            if bits==4:
                u=np.stack([q&15,q>>4],axis=1).ravel().astype(np.int8)
                q=np.where(u>=8,u-16,u).reshape(tuple(bundle[k+'_shape']))
            data[k]=q*bundle[k+'_scale']
    return data,dict(storage_bytes=stored,file_bytes=path.stat().st_size,
                     resident_tensors=sum(a.nbytes for a in data.values()))


def weights(params,arm):
    if arm=='mixed':
        return {k:a.astype(np.float32) for k,a in params.items()}
    if arm=='aware':
        return {k:np.multiply(*quantized(a,8)) if k in MATRICES else a for k,a in params.items()}
    return params


def step(params,inputs,arm,span,freeze=None):
    p=weights(params,arm)
    dtype=p['b'].dtype
    x=inputs['x'].astype(dtype,copy=False)
    older=inputs['older'].astype(dtype,copy=False)
    n,t,_=x.shape
    retain=1/(1+np.exp(-p['decay']))
    v=np.tanh(older@p['E'])
    h=np.zeros((n,t+1,old.WIDTH),dtype=dtype)
    for j in range(t):
        if freeze is not None and j%span==0:
            h[:,j]=freeze[:,j]
        h[:,j+1]=retain*h[:,j]+(1-retain)*v[:,j]
    # At a detached boundary the immediately preceding output belongs
    # to the old chunk, even if its outgoing state has been clamped.
    out=h[:,1:]
    if freeze is not None:
        out=retain*h[:,:-1]+(1-retain)*v
    z=x@p['W']+p['b']+out@p['V']
    probs=np.exp(z-z.max(axis=-1,keepdims=True))
    probs/=probs.sum(axis=-1,keepdims=True)
    loss=np.sum(inputs['w']*old.nll(probs,inputs['y']))
    delta=inputs['w'][...,None].astype(dtype)*(probs-np.eye(4,dtype=dtype)[inputs['y']])
    if arm=='back8':
        delta=old.pack(delta)
    contract=lambda a,b:a.reshape(-1,a.shape[-1]).T@b.reshape(-1,b.shape[-1])
    g=dict(W=contract(x,delta),b=delta.sum(axis=(0,1)),V=contract(out,delta))
    local=delta@p['V'].T
    adj=np.zeros_like(h[:,0])
    decay=np.zeros_like(retain)
    dv=np.zeros_like(v)
    for j in range(t-1,-1,-1):
        adj+=local[:,j]
        if arm=='back8':
            adj=old.pack(adj)
        decay+=np.sum(adj*(h[:,j]-v[:,j]),axis=0)
        dv[:,j]=(1-retain)*adj*(1-v[:,j]**2)
        adj*=retain
        if j%span==0:
            adj.fill(0)
    g.update(E=contract(older,dv),decay=decay*retain*(1-retain))
    for k in params:
        if k in MATRICES:
            g[k]+=REG*p[k]
            loss+=.5*REG*(p[k]**2).sum()
        if arm=='back8':
            g[k]=old.pack(g[k])
    return loss,g,h


def check(initial,data):
    rng=np.random.default_rng(2402)
    view={k:v[:3,:35] for k,v in data.items() if k in ('x','older','y','w')}
    view['w']=view['w']/view['w'].sum()
    probe={k:v+rng.normal(0,.17,v.shape) for k,v in initial.items()}
    loss,grad=old.loss_grad(probe,view,REG)
    ref,full,states=step(probe,view,'full',100)
    assert abs(ref-loss)<1e-12
    assert all(np.max(np.abs(full[k]-g))<1e-12 for k,g in grad.items())
    errors={}
    for span in (8,16):
        value,g,h=step(probe,view,'full',span)
        assert value==ref and np.array_equal(h,states)
        assert np.max(np.abs(g['E']-full['E']))>1e-7
        diffs=[]
        for k,v in probe.items():
            for _ in range(6):
                i=rng.integers(v.size)
                before=v.flat[i]
                values=[]
                for d in (1,-1):
                    v.flat[i]=before+d*1e-5
                    values.append(step(probe,view,'full',span,h)[0])
                v.flat[i]=before
                diffs.append(abs(g[k].flat[i]-(values[0]-values[1])/2.e-5))
        errors[str(span)]=float(max(diffs))
        assert max(diffs)<1.e-8
    return errors


def learn(initial,data,dev,arm):
    p={k:a.copy() for k,a in initial.items()}
    m1={k:a*0 for k,a in p.items()}
    m2={k:a*0 for k,a in p.items()}
    best=None
    curves=[]
    span={'cut8':8,'cut16':16}.get(arm,data['x'].shape[1])
    for t in range(1,121):
        loss,grad,_=step(p,data,arm,span)
        for k,raw in grad.items():
            g=raw.astype(float)
            m1[k]=.9*m1[k]+.1*g
            m2[k]=.999*m2[k]+.001*g*g
            p[k]-=.025*(m1[k]/(1.-.9**t))/(np.sqrt(m2[k]/(1.-.999**t))+1.e-8)
        if t%5==0:
            prob=old.probabilities(weights(p,arm),dev)[0]
            score=float(np.sum(dev['w']*old.nll(prob,dev['y'])))
            curves.append([t,float(loss),score])
            if best is None or score<best[0]:
                best=(score,t,{k:a.copy() for k,a in p.items()})
    return best,curves


def main():
    OUT.mkdir(exist_ok=True,parents=True)
    a,b=old.dataset('train'),old.dataset('dev')
    mu,sd=old.normalization(a)
    initial=old.initialize(len(mu),old.prior(a),True)
    train,dev=(old.transform(d,mu,sd) for d in (a,b))
    records=dict(finite_differences=check(initial,train),sources=[d['meta']['sha256'] for d in (a,b)],
                 models={})
    curves={}
    for arm in ('full','cut8','cut16','mixed','aware','back8'):
        start=time.perf_counter()
        (score,t,p),curves[arm]=learn(initial,train,dev,arm)
        print(arm,score,t,flush=True)
        if arm=='full':
            assert abs(score-.48646877647844555)<1.e-9
        for bits in ((64,8,4) if arm=='full' else (8,) if arm=='aware' else (32,) if arm=='mixed' else (64,)):
            tag=arm if bits==64 else arm+'_'+str(bits)
            path=HERE/(tag+'.npz')
            np.savez_compressed(path,**pack(p,mu,sd,bits))
            recovered,stats=load(path)
            for k,v in p.items():
                if bits<32 and k in MATRICES:
                    v=np.multiply(*quantized(v,bits))
                if bits==32:
                    v=v.astype(np.float32)
                assert np.array_equal(v,recovered[k])
            records['models'][tag]=dict(arm=arm,step=t,dev=score,bits=bits,sha=old.digest(path),**stats)
        print('training seconds',round(time.perf_counter()-start,3),flush=True)
    old.write(OUT/'curves.json',curves)
    old.write(HERE/'fit.json',records)


if __name__=='__main__':
    main()
