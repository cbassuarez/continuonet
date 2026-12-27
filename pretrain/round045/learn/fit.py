"""Supervised masked hand distillation. Native inference uses the same feature function."""
from pathlib import Path
import sys,json,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from data import OUT,L,D,sha,f,np

def forward(X,params):
    w,b,v,c=params
    h=np.tanh(X@w+b)
    s=h@v+c
    return h,softmax(s)
def softmax(s):
    q=np.exp(s-s.max(1,keepdims=True))
    return q/q.sum(1,keepdims=True)

def performance(q,y):
    correct=q.argmax(1)==y
    chosen=q.max(1)
    ece=0
    for k in range(10):
        which=np.minimum(9,(chosen*10).astype(int))==k
        if which.any():ece+=abs((correct[which]-chosen[which]).sum())/len(y)
    return dict(n=len(y),hits=int(correct.sum()),loss=float(-np.log(q[np.arange(len(y)),y]).mean()),
                top=float(correct.mean()),calibration=float(ece))

def fit(X,Y,split,shuffle=False):
    rng=np.random.default_rng(4501)
    def layer(a,b):return (rng.normal(size=(a,b))*np.sqrt(2/(a+b))).astype(np.float32)
    params=[layer(X.shape[1],32),np.zeros(32,np.float32),layer(32,len(f.PATHS)),np.zeros(len(f.PATHS),np.float32)]
    m,v=[[np.zeros_like(t) for t in params] for _ in range(2)]
    tr,dev=split==0,split==1
    train=np.flatnonzero(tr)
    Y=Y.copy()
    if shuffle:Y[tr]=np.random.default_rng(4502).permutation(Y[tr])
    hist=[]
    best=None
    step=0
    for epoch in range(40):
        rng.shuffle(train)
        for start in range(0,len(train),128):
            ix=train[start:start+128]
            x,y=X[ix],Y[ix]
            h,delta=forward(x,params)
            delta[np.arange(len(x)),y]-=1
            delta/=len(x)
            hidden=(delta@params[2].T)*(1-h*h)
            grads=x.T@hidden,hidden.sum(0),h.T@delta,delta.sum(0)
            step+=1
            for a,u,z,g in zip(params,m,v,grads):
                u*=.9;u+=.1*g
                z*=.999;z+=.001*g*g
                a-=.003*(u/(1-.9**step))/(np.sqrt(z/(1-.999**step))+1.e-8)
        a=performance(forward(X[tr],params)[1],Y[tr])
        b=performance(forward(X[dev],params)[1],Y[dev])
        hist.append([a['loss'],b['loss']])
        if best is None or b['loss']<best[0]:best=(b['loss'],epoch+1,[p.copy() for p in params])
    return best[2],dict(epoch=best[1],curves=hist)

def pack(params,limit):
    model=dict(b=params[1].tolist(),c=params[3].tolist())
    for key,u in zip(('w','v'),params[::2]):
        scale=np.max(abs(u),0)/limit
        q=np.clip(np.rint(u/scale),-limit,limit).astype(np.int8)
        model[key]=q.tobytes().hex()
        model[key+'s']=scale.tolist()
    return model

def main():
    rows=np.load(L/'learn/turns.npz')
    split=json.loads((OUT/'split.json').read_bytes())
    assert all(sha(rows[k].tobytes())==v for k,v in split['digest'].items())
    X,Y,ids,where,local=[rows[k] for k in ['X','Y','group','split','local']]
    seen={x.tobytes() for x in X[where==0]}
    novel=np.array([x.tobytes() not in seen for x in X])
    result=dict(method=sha(Path(__file__).read_bytes()),features=sha((D/'fingers45.py').read_bytes()),
                source=sha((OUT/'split.json').read_bytes()))
    def metrics(q):
        def calc(sel):return performance(q[sel],Y[sel])
        return dict(fit=calc(where==0),dev=calc(where==1),held=calc(where==2),
                    unseen_features=calc((where==2)&novel),
                    groups={str(k):calc(ids==k) for k in np.unique(ids[where==2])})
    for name,x in [('local',X[:,:int(local)]),('shuffled',X),('context',X)]:
        start=time.perf_counter()
        params,log=fit(x,Y,where,name=='shuffled')
        q=forward(x,params)[1]
        result[name]=dict(**metrics(q),**log,parameters=sum(int(t.size) for t in params),
                          train_seconds=time.perf_counter()-start)
        print(name,log['epoch'],result[name]['held'])
    target=where==2
    for name,limit in [('levels4',7),('int8',127)]:
        export=pack(params,limit)
        if name=='int8':
            path=D/'hand45.json'
            path.write_text(json.dumps(export,separators=(',',':'))+'\n')
            export=json.loads(path.read_bytes())
            result['file']=dict(bytes=path.stat().st_size,sha256=sha(path.read_bytes()))
        weights=f.unpack(export)
        scores=np.array([f.logits(row,weights) for row in X])
        q2=softmax(scores)
        changed=np.flatnonzero(target&(q.argmax(1)!=q2.argmax(1)))
        result[name]=dict(**metrics(q2),changed=[rows['keys'][i].tolist() for i in changed],
                          max_delta=float(abs(q2[target]-q[target]).max()))
        print(name,len(changed),result[name]['held'])
    for name,params_ in [('context',params),('int8',weights)]:
        samples=[]
        for _ in range(7):
            start=time.perf_counter_ns()
            for row in X[target]:f.logits(row,params_)
            samples.append((time.perf_counter_ns()-start)/int(target.sum()))
        result[name]['ns_per_call']=int(np.median(samples))
    a,b,c=[result[k]['held'] for k in ('local','context','int8')]
    result['eligible']=bool(b['top']>a['top'] and b['loss']<a['loss'] and c['top']>=b['top']-.01 and c['loss']<=b['loss']+.03)
    (OUT/'metrics.json').write_text(json.dumps(result,indent=1)+'\n')
    assert result['eligible']
if __name__=='__main__':main()
