"""Additional checks. Round inputs, parameters and scaled gradients to FP16 during optimization.
Keep nonlinear operations, accumulators, optimizer and master weights in float64.
"""
from pathlib import Path
import sys,json,time
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from train import collect,batch,init,forward,backward,features,quantize,metrics,rate,OUT,D,nll

def half(x):
    z=x.astype(np.float16).astype(np.float64)
    assert np.isfinite(z).all()
    return z
def mixed(data,seed):
    x=half(features(data,'memory'))
    w=init('memory',seed)
    m=[np.zeros_like(a)for a in w]
    v=[a.copy()for a in m]
    history=[];rounded=0
    for step in range(1,61):
        p=[half(a)for a in w]
        y,state=forward(p,data,x)
        if step in (1,10,20,40,60):history.append(nll(y,data,data['valid']))
        for i,g in enumerate(backward(p,data,x,y,state)):
            z=half(g*1024)/1024
            rounded+=int(((g!=0)&(z==0)).sum())
            m[i]=.9*m[i]+.1*z;v[i]=.999*v[i]+.001*z*z
            w[i]-=.012*m[i]/(1-.9**step)/(np.sqrt(v[i]/(1-.999**step))+1.e-8)
    return w,dict(loss=history,zeroed=rounded)
def limited(data,w,k):
    # Each query has a fresh initial state exactly k updates back.
    # The first update retains the ordinary previous-release input.
    x=features(data,'memory')
    prob=np.empty((*x.shape[:2],5))
    for t in range(len(x)):
        window=slice(max(0,t+1-k),t+1)
        prob[t]=forward(w,{name:y[window]for name,y in data.items()},x[window])[0][-1]
    return prob
def main():
    data=collect()
    a=batch([s for s in data if s[0]['work']<=3])
    b=batch([s for s in data if s[0]['work']>3])
    x=features(b,'memory')
    report={}
    for seed in (6101,6102):
        with np.load(OUT/f'memory-{seed}.npz') as f:w=list(f.values())
        ref=forward(w,b,x)[0]
        q=[quantize(t,8)for t in w]
        full=forward(q,b,x)[0]
        cut={k:rate(limited(b,q,k),b,full) for k in (1,4,8,16,32)}
        assert np.array_equal(full,limited(b,q,len(x)))
        t=time.perf_counter()
        p,log=mixed(a,seed)
        log['seconds']=round(time.perf_counter()-t,3)
        np.savez(OUT/f'mixed-{seed}.npz',*p)
        y=forward([half(v)for v in p],b,half(x))[0]
        z=forward([quantize(v,8)for v in p],b,x)[0]
        report[seed]=dict(truncated=cut,history=log,mixed=rate(y,b,ref),byte=rate(z,b,ref),
            mixedLongDown=metrics(y,b,b['half']&b['long']&b['valid'],ref))
    (D/'precision.json').write_text(json.dumps(report,indent=1)+'\n')
if __name__=='__main__':main()
