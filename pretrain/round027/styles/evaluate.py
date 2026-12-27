"""Paired title swaps and held-suite, then held-composer, next-attack forecasts."""
from collections import Counter
from hashlib import sha256
from itertools import product
from fractions import Fraction
import json
import os
from pathlib import Path
from statistics import mean
import sys

for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[key]='1'
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from extract import SELECTION,TITLES
from catalog import OUT,bank

ARMS={'base':6,'title':7,'interaction':8}


def panel(source,limit=16,shared=True,relax=False):
    summaries={}
    available={}
    for key in sorted(SELECTION):
        pair=[source[key+'/'+label] for label in TITLES]
        report=[]
        eligible=[]
        for side,item in enumerate(pair):
            seen=set()
            rows=[]
            hist=Counter()
            for bar in item['bars'][:limit]:
                if bar['signature'] in seen or (bar['cross'] and not shared):
                    continue
                seen.add(bar['signature'])
                for v in bar['rows']:
                    j,prior,chord,carry,held=v
                    y=held if relax else carry
                    rows.append([j,prior,chord,y])
                    hist['n'+str(j+1)]+=1
                    hist['y'+str(j+1)]+=y
            row=dict(carry=[hist['y1'],hist['y2']],eligible=[hist['n1'],hist['n2']],
                     complete=item['eligible'],distinct_used=len(seen),shift=None)
            if min(row['eligible'])>=4:
                shift=Fraction(hist['y2'],hist['n2'])-Fraction(hist['y1'],hist['n1'])
                row['shift']=float(shift)
                eligible.append((rows,shift))
            report.append(row)
        difference=None
        if len(eligible)==2:
            difference=eligible[0][1]-eligible[1][1]
            available[key]=dict(rows=[r for r,_ in eligible],effect=difference)
        summaries[key]=dict(zip(TITLES,report),effect=None if difference is None else float(difference))
    return available,summaries


def paired(dataset,bach):
    values=[x['effect'] for k,x in dataset.items() if k.startswith('BWV')==bach]
    if not values:
        return dict(pairs=0)
    n=len(values)
    total=sum(values)
    num=sum(sum(v*s for v,s in zip(values,signs))>=total for signs in product((-1,1),repeat=n))
    return dict(pairs=n,shift=float(total/n),positive=sum(v>0 for v in values),ties=sum(v==0 for v in values),
                at_least_observed=num,swaps=2**n,fraction=num/(2**n))


def inputs(suites):
    x,y,w=[],[],[]
    for data in suites:
        for arm,rows in enumerate(data['rows']):
            for beat,previous,chord,outcome in rows:
                title=1-2*arm
                x.append([1,2*beat-1,previous==0,previous==1,previous==2,chord,title,title*(2*beat-1)])
                y.append(outcome)
                w.append(1/(len(suites)*2*len(rows)))
    return np.asarray(x,float),np.asarray(y,float),np.asarray(w,float)


def fit(data):
    x,y,w=inputs(data)
    assert abs(w.sum()-1)<1e-9
    params={}
    for key,d in ARMS.items():
        a=x[:,:d]
        ridge=np.diag([.0001]+[.01]*(d-1))
        t=np.zeros(d)
        for _ in range(40):
            p=1/(1+np.exp(-(a@t)))
            g=a.T@(w*(p-y))+ridge@t
            if abs(g).max()<1e-11:
                break
            t-=np.linalg.solve(a.T@((w*p*(1-p))[:,None]*a)+ridge,g)
        assert abs(g).max()<1e-10
        params[key]=t
    return params


def scores(case,params):
    x,y,w=inputs([case])
    result={}
    for name,coef in params.items():
        z=x[:,:len(coef)]@coef
        p=1/(1+np.exp(-z))
        result[name]=dict(loss=float(w@(np.logaddexp(0,z)-y*z)),brier=float(w@(p-y)**2))
    return result


def forecast(dataset):
    bach={key:v for key,v in dataset.items() if key.startswith('BWV')}
    external={key:v for key,v in dataset.items() if key not in bach}
    if len(bach)<2:
        return dict(passed=False)
    fit_all=fit(list(bach.values()))
    report={}
    for key,v in dataset.items():
        model=fit([q for work,q in bach.items() if work!=key]) if key in bach else fit_all
        report[key]=scores(v,model)
    def combine(data):
        if not data:
            return dict(passed=False)
        terms={name:{target:mean(report[key][name][target] for key in data)
                     for target in ('loss','brier')} for name in ARMS}
        terms['passed']=all(terms['interaction'][target]<terms[alt][target] for alt in ('base','title')
                             for target in ('loss','brier'))
        return terms
    core=combine(bach)
    outside=combine(external)
    return dict(core=core,outside=outside,per_suite=report,passed=core['passed'] and outside['passed'],
                fitted={name:v.tolist() for name,v in fit_all.items()})


def assess(source,**kw):
    usable,summary=panel(source,**kw)
    core=paired(usable,True)
    outside=paired(usable,False)
    strict=core['pairs']>=6 and core['shift']>0 and core['fraction']<=.05 and outside.get('positive',0)==2
    result=dict(bach=core,corrette=outside,pair_pass=strict,excluded=sorted(set(summary)-set(usable)))
    return result,summary,usable


def main():
    assert __debug__
    sources=json.loads((HERE/'sources.json').read_bytes())
    raw=(OUT/'anchors.json').read_bytes()
    assert sha256(raw).hexdigest()==sources['anchors']
    data=json.loads(raw)
    report,summary,usable=assess(data)
    score=forecast(usable)
    release=report['pair_pass'] and score['passed']
    variants={k:assess(data,**opts)[0] for k,opts in
              [('distinct_all',dict(limit=None)),('no_shared',dict(shared=False)),('relaxed',dict(relax=True))]}
    result=dict(primary=report,suites=summary,sensitivity=variants,forecast=score,gate=release,
                exclusions={k:row['excluded'] for k,row in data.items()},plan=sha256((HERE/'PLAN.md').read_bytes()).hexdigest())
    bank.write(HERE/'results.json',result)
    print(report)
    print(score.get('core'),score.get('outside'),'gate',release)


if __name__=='__main__':
    main()
