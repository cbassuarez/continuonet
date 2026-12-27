"""Pre-declared work-balanced tests of matching the returning written bass."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,math
import numpy as np
D=Path(__file__).resolve().parent
L=D.parents[2]/'local/round070/dance'
ARMS=('recent','displaced','matched','both','title')
LAMBDA=.005
def sha(path):return sha256(path.read_bytes()).hexdigest()
def load():
    spec=json.loads((D/'inventory.json').read_bytes())
    assert spec['records']==sha(L/'observed.json')
    for path,pin in spec['pins'].items():assert sha(D.parents[1]/path)==pin
    return json.loads((L/'observed.json').read_bytes())

def pulse(row):
    at,inside,held=row
    return [at,int(inside>0),int(inside>1),held]
def features(row,title,arm):
    base=[1,row['beat']==1,row['beat']==2,*row['bass'],row['lag']>=8,
          row['events']>=8,row['exact']]
    for prior in row['recent']:base.extend(pulse(prior))
    if arm in ('displaced','both'):base.extend(pulse(row['displaced']))
    if arm in ('matched','both','title'):base.extend(pulse(row['former']))
    if arm=='title':base.extend([title]+[title*k for k in pulse(row['former'])])
    return base
def evaluate(logits,y,w=None):
    err=np.logaddexp(0,logits)-y*logits
    if w is not None:return float(w@err)
    p=np.exp(-np.logaddexp(0,-logits))
    return [float(np.mean(err)),float(np.mean((y-p)**2))]
def fit(x,y,w):
    count=x.shape[1]
    coef=np.zeros(count)
    reg=np.full(count,LAMBDA)
    reg[0]=0
    def loss(a):return evaluate(x@a,y,w)+.5*np.sum(reg*a*a)
    assert abs(np.sum(w)-1.)<1e-10 and 0<y.sum()<len(y)
    for _ in range(40):
        p=np.exp(-np.logaddexp(0,-x@coef))
        g=x.T@(w*(p-y))+reg*coef
        if np.linalg.norm(g,np.inf)<1e-9:return coef
        h=x.T@((w*p*(1-p))[:,None]*x)+np.diag(reg)
        step=np.linalg.solve(h,g)
        scale=1.
        while loss(coef-scale*step)>loss(coef)+1.e-14:
            scale*=.5
            assert scale>1.e-8
        coef-=scale*step
    raise ValueError('Newton convergence')
def aggregate(results):
    return {arm:np.mean([r['scores'][arm]for r in results],axis=0).tolist()for arm in (*ARMS,'opposite')}
def contrast(results,arm,ref):
    d=np.array([np.subtract(r['scores'][ref],r['scores'][arm]) for r in results])
    return dict(gain=d.mean(axis=0).tolist(),wins=(d>1.e-9).sum(axis=0).tolist(),
                lossRange=[float(min(d[:,0])),float(max(d[:,0]))])
def study(data,meter,gap=4,events=0,target=1,minimum=1,composer=False):
    selected={k:[r for r in v['observations']if r['gap']==gap and r['events']>=events]
              for k,v in data.items()if v['meter']==meter and v['panel']=='keys'}
    selected={k:rows for k,rows in selected.items()if len(rows)>=minimum}
    works=list(selected)
    counts=Counter(data[k]['label']for k in works)
    size=sum(map(len,selected.values()))
    coverage=dict(works=len(works),counts=counts,pulses=size,composers=len({data[k]['composer']for k in works}))
    if size<100 or len(works)<3 or composer and coverage['composers']<3:return dict(coverage,unsupported=True)
    def label(k):return 1 if data[k]['label']in ('C','S')else -1
    w=np.array([1/len(rows)for rows in selected.values()for _ in rows])
    ids=np.array([k for k in works for _ in selected[k]])
    y=np.array([int(row['target'][target]>0)for k in works for row in selected[k]],dtype=float)
    matrices={arm:np.array([features(row,label(k),arm) for k in works for row in selected[k]],dtype=float)for arm in ARMS}
    results=[]
    for k in works:
        test=ids==k
        other=[j for j in works if j!=k and not (composer and data[j]['composer']==data[k]['composer'])]
        train=np.isin(ids,other)
        weights=w[train];weights/=weights.sum()
        scores={}
        for arm,x in matrices.items():
            coef=fit(x[train],y[train],weights)
            scores[arm]=evaluate(x[test]@coef,y[test])
            if arm=='title':
                z=x[test].copy()
                z[:,-5:]*=-1
                scores['opposite']=evaluate(z@coef,y[test])
        results.append(dict(work=k,group=data[k]['label'],composer=data[k]['composer'],pulses=int(sum(test)),
                            positives=int(sum(y[test])),training=other,scores=scores))
    choices=[('matched','recent'),('matched','displaced'),('both','displaced'),('title','matched'),('title','opposite')]
    def report(sub):
        return dict(mean=aggregate(sub),tests={a+'_'+b:contrast(sub,a,b)for a,b in choices})
    groups={key:report([r for r in results if r['group']==key])for key in counts if counts[key]>=2}
    return dict(coverage,**report(results),byTitle=groups,rows=results)

def run():
    data=load()
    out={}
    tests=dict(main={},onBoundary=dict(target=0),continuation=dict(target=2),short=dict(gap=2),
               far=dict(gap=8),eight=dict(events=8),sixteen=dict(events=16),supported=dict(minimum=12),
               composer=dict(composer=True))
    for meter in ('3/4','6/8'):
        cells={}
        for name,args in tests.items():
            v=study(data,meter,**args)
            cells[name]=v
            print(meter,name,v['works'],v['pulses'],['%.4f'%v['mean'][k][0]for k in (*ARMS,'opposite')]if 'mean'in v else'-',
                  v.get('tests',{}).get('matched_recent',{}).get('wins'))
        out[meter]=cells
    bundle=dict(pins={f:sha(D/f)for f in ('inventory.json','PLAN.md','FIT.md','fit70.py')},regularization=LAMBDA,meters=out)
    (D/'results.json').write_text(json.dumps(bundle,indent=1,allow_nan=False)+'\n')
if __name__=='__main__':run()
