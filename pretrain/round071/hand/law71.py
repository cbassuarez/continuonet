"""Measure coupling probabilities on held-out score pulses, and pin deployment parameters."""
import sys,json
import numpy as np
from pathlib import Path
D=Path(__file__).resolve().parent
S=D.parents[1]/'round070/dance'
sys.path.insert(0,str(S))
import train70 as t
from train70 import f,o
def law(p,q):
    up=np.maximum(0.,q-p)/(1-p)
    down=np.maximum(0.,p-q)/p
    assert np.all((up>=0)&(up<=1)&(down>=0)&(down<=1)) and not np.any(up*down)
    assert np.max(np.abs(p*(1-down)+(1-p)*up-q))<1.e-14
    return np.column_stack((up,down))
def sigmoid(x):return np.exp(-np.logaddexp(0,-x))
def model(c,bits):
    if not bits:return c
    z=t.quantize(c,bits)
    return np.array(z['weights'])*z['scale']
def evaluate(data,test,coef):
    rows=data[test]['r']
    y=np.array([int(r['target'][1]>0)for r in rows])
    recent=t.design(rows,'recent')
    matched=t.design(rows,'matched')
    result={}
    control=law(sigmoid(recent@coef['recent']),sigmoid(matched@coef['matched']))
    for bits in (0,4,8):
        x=recent@model(coef['recent'],bits)
        z=x+matched@model(coef['delta'],bits)
        p,q=sigmoid(x),sigmoid(z)
        c=law(p,q)
        result[str(bits)]=dict(pulses=len(rows),score=f.evaluate(z,y),prior=f.evaluate(x,y),
            error=float(np.abs(control-c).mean()),maxError=float(np.abs(control-c).max()),
            decisions=int(np.sum((z>=0)!=(matched@coef['matched']>=0))),
            opposed=int(np.sum((q>p)!=(matched[:,-3]>0))))
    return result
def run():
    data={k:dict(composer=v['composer'],r=[r for r in v['observations']if r['gap']==4])
          for k,v in f.load().items()if v['panel']=='keys' and v['meter']=='3/4'}
    assert len(data)==7 and sum(len(v['r'])for v in data.values())==1119
    full=t.params(data,list(data))
    head=json.loads((S.parent/'phrase70.json').read_bytes())
    assert all(head[k]==v for k,v in t.quantize(full['delta'],8).items())
    t.o.save(D.parent/'recent71.json',t.quantize(full['recent'],8))
    results={}
    for scheme in ('work','composer'):
        folds={}
        for k,d in data.items():
            keys=[j for j,c in data.items()if j!=k and (scheme=='work' or c['composer']!=d['composer'])]
            folds[k]=evaluate(data,k,t.params(data,keys))
        avg={b:{k:np.mean([v[b][k]for v in folds.values()],axis=0).tolist()for k in ('score','prior','error')}for b in ('0','4','8')}
        results[scheme]=dict(average=avg,works=folds)
        assert np.all(np.array(avg['8']['score'])<avg['8']['prior'])
        print(scheme,[round(avg[b]['score'][0],6)for b in avg],[round(avg[b]['error'],6)for b in avg])
    t.o.save(D/'law71.json',dict(pins={str(k.relative_to(D.parents[1])):f.sha(k)for k in
              (Path(__file__),D/'PLACEMENT.md',S/'precision.json',S.parent/'phrase70.json',D.parent/'recent71.json')},tests=results))
if __name__=='__main__':run()
