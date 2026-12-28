"""Execute the fixed middle-attack study in MIDDLE.md using prepared score rows."""
from collections import Counter,defaultdict
from dataclasses import dataclass,replace
from fractions import Fraction
from hashlib import sha256
from math import log
import os
for k in ('OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OPENBLAS_NUM_THREADS'):
    os.environ[k]='1'
import json
from pathlib import Path
from random import Random
from statistics import mean
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from middle import NAMES,DEPTHS,family,design,probabilities,grouping,support_key
from fit_time import RESERVE,SCORE
from pedal_data import TRAIN_PREFIX,HELD_PREFIX

STAMP='9ba3b0b051e939e5c7225137582ab90f05891cb0c59cb335f86cbfe26619aa8a'
SEED=42017
PATH=HERE/'middle_weights.json'


@dataclass(frozen=True)
class Choice:
    group:str
    title:str
    meter:str
    start:int
    width:int
    actual:int
    held:bool
    def args(self):
        return (self.meter,self.start,self.width,family(self.title))


def extract(heldout):
    assert sha256(SCORE.read_bytes()).hexdigest()==STAMP
    lines=defaultdict(lambda:defaultdict(list))
    for r in map(json.loads,SCORE.open()):
        if not r['name'].startswith(HELD_PREFIX if heldout else TRAIN_PREFIX):continue
        assert (r['group'] in RESERVE)==heldout
        key=tuple(r[k] for k in ('group','name','segment','mc','volta','timesig'))
        lines[key][Fraction(r['t_q'])].append(r)
    out=[]
    for (group,title,_,_,_,meter),line in lines.items():
        # Count simultaneous attacks as one. A bad middle group must break
        # adjacency, so exclude after forming triples, never before.
        times=sorted(line)
        bar=grouping(meter)[0]
        for a,b,c in zip(times,times[1:],times[2:]):
            first,middle,last=(line[t][0] for t in (a,b,c))
            start=round(first['beat']*4)
            x,width=4*(b-a),4*(c-a)
            if not (x.denominator==width.denominator==1 and 3<=width<=12 and
                    0<=start<start+width<bar):continue
            if any(r['tie_uncertain'] or r['tied_in'] or r['d']<=0 or
                   abs(r['beat']*4-(start+4*(t-a)))>1e-6 or r['beat']+r['d']>bar/4+1e-6
                   for t in (a,b,c) for r in line[t]):continue
            held=first['bass'] is not None and all(r['bass_held'] and r['bass']==first['bass']
                                                   for r in (middle,last))
            out.append(Choice(group,title,meter,start,int(width),int(x),held))
    return out


def shuffle(rows):
    starts=defaultdict(list)
    for r in rows:starts[r.meter,r.width].append(r.start)
    rng=Random(SEED)
    for v in starts.values():rng.shuffle(v)
    return [replace(r,start=starts[r.meter,r.width].pop()) for r in rows]


def arrays(rows):
    counts=Counter(r.title for r in rows)
    cells=defaultdict(Counter)
    for r in rows:
        cells[r.args()][r.actual-1]+=1/counts[r.title]
    X=np.zeros((len(cells),11,len(NAMES)))
    y=np.zeros(X.shape[:2])
    valid=np.zeros_like(y,dtype=bool)
    for k,(args,values) in enumerate(cells.items()):
        mat=design(*args)
        X[k,:len(mat)]=mat
        valid[k,:len(mat)]=True
        for i,v in values.items():y[k,i]=v
    return X,y,valid


def fit(data,depth,prior=None):
    allx,y,valid=data
    x=np.ascontiguousarray(allx[:,:,:depth])
    X=x.reshape(-1,depth)
    mass=y.sum(axis=1)
    ref=np.zeros(depth) if prior is None else np.array(prior)
    ridge=.2 if prior is None else 1.
    w=ref.copy()
    def step(w):
        z=np.where(valid,x@w,-np.inf)
        mx=z.max(axis=1,keepdims=True)
        p=np.exp(z-mx)
        total=p.sum(axis=1,keepdims=True)
        p/=total
        cost=mass@(mx+np.log(total)).ravel()-(y*(x@w)).sum()+ridge*.5*sum((w-ref)**2)
        return p,cost
    for _ in range(16):
        p,cost=step(w)
        mu=np.einsum('ij,ijk->ik',p,x)
        m=mass[:,None]*p
        grad=X.T@(m-y).ravel()+ridge*(w-ref)
        Hess=(X.T*m.ravel())@X-(mu.T*mass)@mu+ridge*np.eye(depth)
        direction=np.linalg.solve(Hess,grad)
        scale=1.
        while step(w-scale*direction)[1]>cost+1e-11 and scale>1.e-6:
            scale*=.5
        w-=scale*direction
    assert np.isfinite(w).all()
    return w.tolist()


def models(rows):
    pre,adapt=([r for r in rows if r.held==f] for f in (False,True))
    out={}
    for prefix,r1,r2 in [('',pre,adapt),('shuffle_',shuffle(pre),shuffle(adapt))]:
        x,y=arrays(r1),arrays(r2)
        for name,n in DEPTHS.items():
            if prefix and name=='width':continue
            w=out[prefix+name]=fit(x,n)
            out[prefix+name+'_adapt']=fit(y,n,w)
    return out


def score(models,rows):
    subtotals=defaultdict(lambda:defaultdict(list))
    for r in rows:
        if not r.held:continue
        other=subtotals[r.title]
        other['uniform'].append(log(r.width-1))
        for name,w in models.items():
            other[name].append(-log(probabilities(w,*r.args())[r.actual-1]))
    return {k:mean(mean(d[k]) for d in subtotals.values()) for k in ('uniform',*models)}


def summary(rows):
    return {k:mean(row['loss'][k] for row in rows.values()) for k in next(iter(rows.values()))['loss']}


def evaluate(rows,fitter):
    out={}
    for g in sorted({r.group for r in rows}):
        test=[r for r in rows if r.group==g and r.held]
        if not test:continue
        out[g]=dict(titles=len({r.title for r in test}),n=len(test),loss=score(fitter(g),test))
    return out


def support(rows):
    cells=defaultdict(list)
    for r in rows:cells[support_key(r.meter,r.start,r.width)].append(r)
    return {k:dict(titles=len({r.title for r in v}),groups=len({r.group for r in v}),n=len(v),
                   held=sum(r.held for r in v),counts=dict(sorted(Counter(r.actual for r in v).items())))
            for k,v in sorted(cells.items())}


def resolution(model):
    out={}
    for meter in ('4/4','2/2','6/8','3/4','12/8'):
        for pos in [0,2,4,6]:
            if pos+4>=grouping(meter)[0]:continue
            out[meter+'@'+str(pos)]=probabilities(model,meter,pos,4)
    return out


def main():
    train=extract(False)
    cv=evaluate(train,lambda group:models([r for r in train if r.group!=group]))
    avg=summary(cv)
    order=[k+s for k in ('beat','phase','style') for s in ('','_adapt')]
    winner=next(k for k in order if avg[k]<=min(avg[t] for t in order)+.01)
    print('validation',winner,avg,flush=True)
    banks=models(train)
    raw=json.dumps(banks,sort_keys=True,allow_nan=False).encode()
    loaded=json.loads(raw)
    test=extract(True)
    assert not {r.title for r in train}&{r.title for r in test}
    held=evaluate(test,lambda g:loaded)
    assert set(held)==RESERVE
    loss=summary(held)
    print('test',loss,flush=True)
    rivals=['width','width_adapt','uniform','shuffle_'+winner]
    reasons=[k for k in rivals if not (avg[winner]<avg[k] and loss[winner]<loss[k])]
    if sum(g['loss'][winner]<g['loss']['width'] for g in held.values())<3:reasons.append('group count')
    if winner.endswith('_adapt') and loss[winner]>=loss[winner[:-6]]:reasons.append('adaptation')
    if winner.startswith('style') and loss[winner]>=loss[winner.replace('style','phase')]:reasons.append('style')
    weights=loaded[winner]
    probes=resolution(weights)
    if probes['4/4@4'][2]<=probes['4/4@2'][2] or probes['4/4@4'][2]<.05:
        reasons.append('3:1 placements')
    digest=lambda file:sha256((HERE/file).read_bytes()).hexdigest()
    record=dict(train=len(train),held=sum(r.held for r in train),titles=len({r.title for r in train}),
        source=STAMP,parameters=sha256(raw).hexdigest(),seed=SEED,code=digest('fit_middle.py'),
        design=digest('middle.py'),validation=cv,validationMean=avg,diagnostic=held,mean=loss,
        winner=winner,reasons=reasons,examples=probes,models=banks)
    target=HERE/'middle_report.json'
    target.write_text(json.dumps(record,indent=1,sort_keys=True,allow_nan=False)+'\n')
    print('selection',winner,'withheld for',reasons,'train',len(train),record['held'])
    print('placement',probes)
    if not reasons:
        artifact=dict(model=winner,weights=weights,width=banks['width'],names=NAMES[:len(weights)],
                      cells=support(train),report=digest(target.name))
        PATH.write_text(json.dumps(artifact,sort_keys=True,indent=1,allow_nan=False)+'\n')
        assert resolution(json.loads(PATH.read_bytes())['weights'])==probes


if __name__=='__main__':
    assert __debug__
    main()
