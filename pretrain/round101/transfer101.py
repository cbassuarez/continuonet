"""Open the reserved work after freezing the choice. Save aggregate evidence only."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fit101 import *
from matrix98 import examples
from quality98 import evaluate
from assess99 import benchmark

def delta(y,z):
    changed=np.argmax(y[:,:11],axis=1)!=np.argmax(z[:,:11],axis=1)
    return dict(top=int(changed.sum()),n=len(y),meanTv=round(float(abs(y[:,:11]-z[:,:11]).sum(axis=1).mean()/2),7))
def check():
    report1=load(D/'fit.json')
    assert report1['code']==digest(D/'fit101.py') and report1['sample']==digest(D/'sample.json')
    assert report1['prior']==digest(R/'lock.json')
    raw,stats=corpus()
    full,dev=validate(raw)
    winner=report1['winner']
    p=find(winner,full)
    assert meanval(dev,predict(p,dev))==report1['models'][winner]['dev']
    byte=unpack(store(p,8))
    g=find(winner,full,True)
    gbyte=unpack(store(g,8))
    frozen=prior()
    source8=unpack(load(Q/'pulse99.json'))
    models=dict(frozen=frozen,source8=source8,winner=p,byte=byte,grad8=g,grad8Post8=gbyte)
    constant=simple(full)
    out=dict(protocol=digest(D/'PLAN.md'),script=digest(Path(__file__)),fit=digest(D/'fit.json'),winner=winner,
        parameters=sum(x.size for x in p.values()),summary={},perWork={})
    contexts={}
    for ms in (60,35,90):
        for name,groups in [('dev',[4]),('test',[5])]:
            key=name+str(ms)
            series=streams(raw,groups,spread=ms)
            d=Examples(series)
            if name=='test' and ms==60:assert fingerprint(d)==load(D/'sample.json')['groups']['reserved']['digest']
            contexts[key]=(d,Examples(series,'shuffle'),Examples(series,'displace'))
    for group in ('work','composer','check'):
        contexts[group]=(examples(group),None,None)
    for k,(d,shuffled,displaced)in contexts.items():
        prediction={name:predict(w,d)for name,w in models.items()}
        prediction['uniform']=np.broadcast_to(np.r_[np.full(11,1/11),np.full(5,.5)],d.y.shape)
        prediction['empirical']=np.broadcast_to(constant,d.y.shape)
        if shuffled is not None:
            prediction['shuffle']=predict(p,shuffled)
            prediction['displace']=predict(p,displaced)
            prediction['reset']=predict(p,d,'zero')
        out['summary'][k]=dict(cases=d.info(),scores={key:evaluate(d,z)for key,z in prediction.items()},
            compare={key:delta(prediction['winner'],prediction[key])for key in ('byte','grad8','grad8Post8')})
        print(k,d.info()['n'],{name:meanval(d,z)['loss']for name,z in prediction.items()},flush=True)
        if k=='test60':
            for method,a in prediction.items():
                out['perWork'][method]=[report(d,a,d.group==s)['macro']['loss']for s in sorted(set(d.group))]
    def loss(k,n):return out['summary'][k]['scores'][n]['all']['macro']['loss']
    out['transfer']=loss('test60','winner')<min(loss('test60',n)for n in ('empirical','frozen'))
    out['replace']=out['transfer']and all(loss(k,'winner')<=loss(k,'frozen')+.01 for k in ('work','composer','check'))
    print('transfer',out['transfer'],'replace',out['replace'])
    if out['transfer']:
        export(L/'pulse101.json',store(p,8))
        out['experimental']=digest(L/'pulse101.json')
    export(D/'transfer.json',out)
    print('latency us', {k:benchmark(w,dev) for k,w in models.items()})
if __name__=='__main__':check()
