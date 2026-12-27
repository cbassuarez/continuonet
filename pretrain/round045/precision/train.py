"""One fixed R045 fit per precision. Run each in a new single-threaded process."""
from pathlib import Path
import json,sys,resource,time,os,hashlib
D=Path(__file__).resolve().parent
P=D.parent
L=D.parents[2]/'local/round045/precision'
sys.path.insert(0,str(P/'learn'))
import fit as base
from fit import f,np,sha
assert __debug__ and sys.dont_write_bytecode
assert all(os.environ[k]=='1' for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS'))
ARMS={'fp32':(0,0,False),'fp16':(0,0,False),'w8':(8,0,False),'g8':(0,8,True),
      'w8g8':(8,8,True),'w8g8_plain':(8,8,False),'w4g4':(4,4,True)}

def inputs():
    meta=json.loads((P/'learn/metrics.json').read_bytes())
    split=(P/'learn/split.json').read_bytes()
    assert sha(split)==meta['source']=='e16635721c5eec8cf7ec3c1a34f72cef99a205257131fcdde8a9963d11f6da87'
    assert sha((P/'learn/fit.py').read_bytes())==meta['method']
    assert sha((P/'fingers45.py').read_bytes())==meta['features']
    a=dict(np.load(L.parent/'learn/turns.npz'))
    assert {k:sha(x.tobytes()) for k,x in a.items()}==json.loads(split)['digest']
    return a,meta

def half(x):return x.astype(np.float16).astype(np.float32)

def channel(x,limit):
    s=np.max(abs(x),0)/limit
    q=np.clip(np.rint(x/s),-limit,limit).astype(np.int8)
    return q.astype(np.float32)*s

def gradients(x,y,params,fp16=False,limit=0):
    w,b,v,c=params
    if limit:
        w,v=channel(w,limit),channel(v,limit)
    if fp16:
        w,x,v=half(w),half(x),half(v)
    h=np.tanh(x@w+b)
    t=half(h) if fp16 else h
    delta=base.softmax(t@v+c)
    delta[np.arange(len(x)),y]-=1
    delta/=len(x)
    if fp16:delta=half(delta)
    hidden=(delta@v.T)*(1-h*h)
    if fp16:hidden=half(hidden)
    return x.T@hidden,hidden.sum(0),t.T@delta,delta.sum(0)

def finite(x,y,params):
    ps=[p.astype('d') for p in params]
    x=x.astype('d')
    def loss():
        return -np.log(base.forward(x,ps)[1][np.arange(len(y)),y]).mean()
    g=gradients(x,y,ps)
    e=1e-5
    numeric=[]
    for p in ps:
        a=np.empty_like(p)
        for j in np.ndindex(*p.shape):
            q=p[j]
            p[j]=q+e
            r=loss()
            p[j]=q-e
            a[j]=(r-loss())/(2*e)
            p[j]=q
        numeric.append(a)
    d=np.concatenate([(a-b).ravel() for a,b in zip(numeric,g)])
    relative=np.linalg.norm(d)/np.linalg.norm(np.concatenate([a.ravel() for a in numeric]))
    assert d.size==3422 and relative<1e-7 and abs(d).max()<1e-8
    return dict(n=d.size,epsilon=e,max_abs=float(abs(d).max()),relative=float(relative))

def fit(mode,a):
    wb,gb,feedback=ARMS[mode]
    X,Y,where=(a[k] for k in ('X','Y','split'))
    tr,dev=where==0,where==1
    train=np.flatnonzero(tr)
    rng=np.random.default_rng(4501)
    def layer(a,b):return (rng.normal(size=(a,b))*np.sqrt(2/(a+b))).astype(np.float32)
    params=[layer(X.shape[1],32),np.zeros(32,np.float32),layer(32,len(f.PATHS)),np.zeros(len(f.PATHS),np.float32)]
    m,v=[[np.zeros_like(t) for t in params] for _ in range(2)]
    residual=[np.zeros_like(t) for t in params] if feedback else []
    result={}
    if mode=='fp32':result['differences']=finite(X[train[:17]],Y[train[:17]],params)
    hist=[]
    best=None
    step=0
    order=hashlib.sha256()
    ticks=time.perf_counter()
    def score(rows):
        p=params
        if wb:p=[channel(w,2**(wb-1)-1) if w.ndim==2 else w for w in params]
        return base.performance(base.forward(X[rows],p)[1],Y[rows])
    for epoch in range(40):
        rng.shuffle(train)
        order.update(train.tobytes())
        for start in range(0,len(train),128):
            ix=train[start:start+128]
            grads=gradients(X[ix],Y[ix],params,mode=='fp16',2**(wb-1)-1 if wb else 0)
            step+=1
            for j,(t,u,z,g) in enumerate(zip(params,m,v,grads)):
                if gb:
                    raw=g+residual[j] if feedback else g
                    limit=2**(gb-1)-1
                    scale=np.max(abs(raw))/limit
                    if scale>0:
                        q=np.clip(np.rint(raw/scale),-limit,limit).astype(np.int8)
                        g=q.astype(np.float32)*scale
                    else:g=raw
                    if feedback:residual[j][:]=raw-g
                u*=.9;u+=.1*g
                z*=.999;z+=.001*g*g
                t-=.003*(u/(1-.9**step))/(np.sqrt(z/(1-.999**step))+1.e-8)
        x,b=score(tr),score(dev)
        hist.append([x['loss'],b['loss']])
        if best is None or b['loss']<best[0]:best=(b['loss'],epoch+1,[p.copy() for p in params])
    elapsed=time.perf_counter()-ticks
    assert step==560
    bytes_=sum(t.nbytes for t in params)
    stats=dict(master=bytes_,adam=bytes_*2,feedback=bytes_*int(feedback),saved_best=bytes_,
               grad_encoded=(bytes_//4+16 if gb else bytes_),grad_bits=gb or 32,
               grad_theory=(bytes_//4*gb//8+16 if gb else bytes_))
    return best[2],dict(result,epoch=best[1],steps=step,order=order.hexdigest(),curves=hist,
                        bytes=stats,seconds=elapsed)

def run(mode):
    a,meta=inputs()
    X,Y,where,ids=(a[k] for k in ('X','Y','split','group'))
    held=where==2
    seen={x.tobytes() for x in X[where==0]}
    novel=np.array([x.tobytes() not in seen for x in X])
    def metrics(q):
        def calc(w):return base.performance(q[w],Y[w])
        return dict(fit=calc(where==0),dev=calc(where==1),held=calc(held),
                    unseen_features=calc(held&novel),
                    groups={str(i):calc(ids==i) for i in np.unique(ids[held])})
    params,stats=fit(mode,a)
    packed=base.pack(params,7 if mode=='w4g4' else 127)
    body=json.dumps(packed,separators=(',',':')).encode()+b'\n'
    file=L/(mode+'.json')
    file.write_bytes(body)
    export=f.unpack(json.loads(file.read_bytes()))
    master=base.forward(X,params)[1]
    def probs(p):return base.softmax(np.array([f.logits(row,p) for row in X]))
    q=probs(export)
    if mode=='fp32':
        assert body==(P/'hand45.json').read_bytes()
        assert stats['curves']==meta['context']['curves']
        assert metrics(q)['held']==meta['int8']['held']
        np.savez(L/'fp32.npz',*params)
        np.save(L/'predictions.npy',np.stack([master,q]))
    prec,installed=np.load(L/'predictions.npy')
    def differences(ref):
        r=ref.argmax(1)
        out=q.argmax(1)
        change=held&(r!=out)
        return dict(n=int(change.sum()),won=int((change&(out==Y)).sum()),lost=int((change&(r==Y)).sum()),
                    changed=[a['keys'][i].tolist()+[int(r[i]),int(out[i]),int(Y[i])] for i in np.flatnonzero(change)],
                    max_prob_diff=float(abs(ref[held]-q[held]).max()))
    assert np.isfinite(q).all()
    peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    stats.update(sha256=sha(body),serialized=len(body),master=metrics(master),export=metrics(q),
                 vs_master=differences(prec),vs_byte=differences(installed),
                 rss_bytes=peak*(1 if sys.platform=='darwin' else 1024),
                 script=sha(Path(__file__).read_bytes()))
    (L/(mode+'-report.json')).write_text(json.dumps(stats,indent=1)+'\n')
    print(mode,stats['epoch'],stats['seconds'],stats['export']['held'],stats['vs_byte']['n'],flush=True)

if __name__=='__main__':run(sys.argv[1])
