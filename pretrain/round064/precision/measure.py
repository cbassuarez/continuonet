"""Evaluate all eight representations without changing the selected fit."""
from pathlib import Path
from time import perf_counter_ns,process_time_ns
import sys,json,platform
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from train import load,sha,law,train,Data,names,write

def measure(data,models):
    x=train.encode(data.x,8)
    w=data.weight('all')
    assert abs(w.sum()-1)<1e-10
    out={}
    for key in names:
        p=train.forward(models[key],x)[0]
        if key=='full':ref=p
        top=p.argmax(1)
        diff=top!=ref.argmax(1)
        d=np.max(abs(p-ref),axis=1)
        correct=(top==data.y).astype(float)
        conf=p.max(1)
        bins=np.minimum((conf*10).astype(int),9)
        ce=-np.log(p[np.arange(len(p)),data.y])
        grp=np.bincount(data.groups,weights=ce*w)*len(data.names)
        brier=((p-np.eye(3)[data.y])**2).sum(1)
        ece=sum(abs((w*(conf-correct))[bins==i].sum())for i in range(10))
        out[key]=dict(loss=w@ce,acc=w@correct,brier=w@brier,ece=ece,confidence=w@conf,
                      changed=int(data.freq@diff),fraction=w@diff,meanPeakChange=w@d,peakChange=d.max(),
                      groupLoss=grp.tolist())
        for i in range(0,len(p),max(1,len(p)//24)):
            np.testing.assert_allclose(p[i],law.network(models[key],data.x[i]),rtol=1e-12,atol=1e-14)
    return dict(movements=int(data.freq.sum()),groups=data.names,metrics=out)

def benchmark(data,models,repeat=9):
    histories=sorted(set(x for x in data.x if len(x)==8))
    order=np.random.default_rng(64091).permutation(len(histories))[:128]
    assert len(order)==128
    h=[histories[i] for i in order]
    def one(k):
        w=models[k]
        return [law.network(w,x)[1] for x in h]
    expected={k:one(k)for k in names}
    times={k:[]for k in names}
    for i in range(repeat):
        for k in names[i%8:]+names[:i%8]:
            started,cpu=perf_counter_ns(),process_time_ns()
            got=one(k)
            a,b=process_time_ns()-cpu,perf_counter_ns()-started
            assert got==expected[k]
            times[k].append([a/len(h),b/len(h)])
    return dict(platform=platform.machine(),numpy=np.__version__,python=sys.version,
                histories=len(h),columns=['cpuNs','elapsedNs'],trials=times,
                median={k:np.median(times[k],axis=0).tolist()for k in names})
def run():
    models=load()
    test=Data('test')
    out=dict(method=sha(Path(__file__)),source=sha(D/'training.json'),fit=measure(Data('fit'),models),
             test=measure(test,models),external=measure(Data('external'),models))
    write(D/'scores.json',out)
    for k in names:
        print(k,*[round(out['test']['metrics'][k][v],6)for v in ('loss','ece','brier','changed','peakChange')],
              round(out['external']['metrics'][k]['loss'],6))
    timing=benchmark(test,models)
    if not(D/'timing.json').exists():write(D/'timing.json',timing)
    print({k:round(v[0]/1000,1) for k,v in timing['median'].items()})
if __name__=='__main__':run()
