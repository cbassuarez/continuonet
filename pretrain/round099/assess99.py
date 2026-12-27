"""Compare top rhythms, calibration, storage and CPU scheduling. No R074 for selection."""
from pathlib import Path
import json,sys,time,statistics
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from train99 import R,L,path,digest,load,learn,examples,unpack,law
from quality98 import evaluate
from train98 import DEV,losses
def get(report,k):
    f=path(k)
    assert report['variants'][k]['sha256']==digest(f)
    return unpack(load(f))
def infer(p,x):
    z=learn.forward(p,x)[0]
    return law.probabilities(z)
def benchmark(p,d):
    times=[]
    samples=d.x[:300].astype(p['D'].dtype)
    for _ in range(7):
        start=time.perf_counter_ns();h=np.zeros(p['V'].shape[0],p['D'].dtype)
        for i,x in enumerate(samples):
            if not d.beat[i]:h.fill(0)
            y,h=law.one(x,h,p)
            law.probabilities(y)
        times.append((time.perf_counter_ns()-start)/len(samples)/1000.)
    return round(statistics.median(times[1:]),4)
def storage(p,config):
    master=config.get('master',32)//8
    count=sum(x.size for x in p.values())
    # Live streaming state is distinct from the tape of all training activations.
    return dict(inferenceArrays=sum(x.nbytes for x in p.values()),hidden=p['V'].shape[0]*p['V'].itemsize,
        master=master*count,adam=master*count*2,errorCache=master*count*int(config.get('feedback',False)),
        stepGradient=(count*config['gbits']+7)//8 if config.get('gbits')else master*count,
        scaleBytes=4*sum(v.shape[-1]if v.ndim==2 else 1 for v in p.values()) if config.get('gbits')else 0)
def compare(timing=False):
    report=load(D/'training.json')
    assert report['reference']==digest(R/'lock.json') and report['frozen']==digest(D/'PLAN.md')
    assert all(digest(D/f)==x for f,x in report['methods'].items())
    data={k:examples(k)for k in DEV};ref=get(report,'float')
    gold={k:infer(ref,d)for k,d in data.items()}
    baseline={k:evaluate(data[k],z)for k,z in gold.items()}
    assert sum(len(x)for x in gold.values())==6027
    criterion={'loss':.003,'aux':.003,'brier':.003,'calibration':.01}
    findings={};ticks={}
    for label,v in report['variants'].items():
        p=get(report,label)
        z={k:infer(p,d)for k,d in data.items()}
        disagree={key:int((s[:,:11].argmax(axis=1)!=gold[key][:,:11].argmax(axis=1)).sum())for key,s in z.items()}
        tv={k:round(float(np.abs(a[:,:11]-gold[k][:,:11]).sum(axis=1).mean()/2),7)for k,a in z.items()}
        scores={k:evaluate(data[k],s)for k,s in z.items()}
        changed=sum(disagree.values())
        errors=[k for k,threshold in criterion.items()if np.max(losses(scores,key=k)-losses(baseline,key=k))>threshold]
        if changed>60:errors.append('choice')
        arm=report['variants'][v.get('training',label)]
        mem=storage(p,arm['config'])
        findings[label]=dict(scores=scores,top=changed,different=disagree,tv=tv,errors=errors,memory=mem,
                         payload=v['payload'],packed=v['raw'],method=v.get('training',label))
        if timing:ticks[label]=benchmark(p,data['work'])
    survivors=[k for k,x in findings.items()if not x['errors']]
    choice=min(survivors,key=lambda k:(findings[k]['payload'],findings[k]['top'],int(not k.startswith('post'))))
    return dict(code=digest(Path(__file__)),input=digest(D/'training.json'),findings=findings,selected=choice,
            weights=report['variants'][choice]['sha256']),ticks
if __name__=='__main__':
    result,ticks=compare(True)
    (D/'comparison.json').write_text(json.dumps(result,indent=1,allow_nan=False)+'\n')
    (D/'latency.json').write_text(json.dumps(dict(microseconds=ticks),indent=1)+'\n')
    (D/'pulse99.json').write_bytes(path(result['selected']).read_bytes())
    for k,v in result['findings'].items():
        print(k,v['packed'],v['top'],list(map(float,losses(v['scores']))),v['errors'],ticks[k])
    print(result['selected'])
