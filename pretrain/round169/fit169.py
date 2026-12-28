"""Fit the residual of a previous-bar identity over the R118 conditional forecast."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from functools import lru_cache
from math import log,exp
from collections import defaultdict
from statistics import mean
from observe169 import D,o,f
READ=o.read(D/'counts.json');OBS=READ['data'];R118=o.read(o.D/'counts.json')
assert READ['source']==o.digest(o.D/'counts.json')and READ['code']==o.digest(D/'observe169.py')
KEYS=sorted(k for k in OBS if f.WORKS[k]['panel']=='keys'and OBS[k][0])
SIGS=('3/4','6/8')
def sig(i):return f.WORKS[i]['meter']
def signature(i):return '6/8'if sig(i)=='12/8' else sig(i)
def token(i):
    # Hold a complete work in a single-composer keyboard panel.
    return (sig(i),f.author(i)if sig(i)=='3/4'else i)
def training(i,pool):
    return tuple(k for k in pool if token(k)!=token(i))
def aggregate(s):
    # Preserve R118's equal title and mean composer order within each meter.
    by=defaultdict(dict)
    for k,v in s.items():by[(sig(k),f.label(k))][k]=v
    met=defaultdict(list)
    titles={}
    for (meter,name),v in by.items():
        x=f.balanced(v)
        met[meter].append(x);titles[name]=x
    return dict([(name,x)for name,x in titles.items()],**{k:f.average(a)for k,a in met.items()},pooled=f.average([f.average(a)for a in met.values()]))
@lru_cache(None)
def table(task,s,pool):
    n=f.TASKS[task][1]
    data=f.prepare(R118['data'],task,False)
    labels=f.LABELS[s]
    names={name:[i for i in pool if sig(i)==s and name==f.label(i)]for name in labels}
    if not all(names.values()):
        # Occurs only in inner folds after removing both scarce works.
        return f.table([i for i in pool if sig(i)==s],data,n)
    tables=[f.table(ids,data,n)for ids in names.values()]
    @lru_cache(None)
    def t(ctx):return f.average([get(ctx)for get in tables])
    return t
@lru_cache(None)
def rows(task,i,pool):
    s=signature(i)
    get=table(task,s,pool)
    r=[]
    for j,y,z,sh,t,c in OBS[i][f.TASKS[task][0]]:
        phase=j if s=='3/4'else j%2
        r.append((get(()),get((phase,y)),z,sh,t,c))
    n=sum(q[-1]for q in r)
    return [(a,p,z,sh,t,c/n)for a,p,z,sh,t,c in r]
def gain(p,z,b):
    r=exp(b)-1.
    s=1+r*p[z]
    return [x*(1+r*(j==z))/s for j,x in enumerate(p)]
def fit(task,pool):
    inview={k:rows(task,k,training(k,pool))for k in pool}
    lo,hi=-12.,12.
    for j in range(33):
        b=.5*(lo+hi);r=exp(b);a={}
        for k,rs in inview.items():
            a[k]=[sum((r*p[z]/(1+(r-1)*p[z])-(t==z))*c for _,p,z,sh,t,c in rs)]
        if aggregate(a)['pooled'][0]>0:hi=b
        else:lo=b
    return round(.5*(lo+hi),6)
def losses(task,i,pool,b):
    result=defaultdict(lambda:[0.,0.])
    for marginal,p,z,sh,t,c in rows(task,i,pool):
        for method,Q in dict(marginal=marginal,pulse=p,bar=gain(p,z,b),shuffle=gain(p,sh,b)).items():
            loss=f.losses(Q,t)
            for j in range(2):result[method][j]+=loss[j]*c
    return dict(result)
def report(task,keys,pool=None,b=None):
    held={}
    for k in keys:
        peers=training(k,KEYS)if pool is None else pool
        slope=fit(task,peers)if b is None else b
        held[k]=dict(b=slope,n=sum(v[-1]for v in OBS[k][f.TASKS[task][0]]),tests=losses(task,k,tuple(peers),slope))
    scores={tag:aggregate({k:v['tests'][tag]for k,v in held.items()})for tag in ('marginal','pulse','bar','shuffle')}
    compare={s:all(scores['bar'][s][i]<scores[tag][s][i]for i in range(2)for tag in ('marginal','pulse','shuffle'))for s in scores['bar']}
    return dict(held=held,scores=scores,beats=compare)
def main():
    res={};portable={}
    for task in ('contact','rhythm'):
        z=report(task,KEYS);b=fit(task,KEYS);res[task]=dict(all=b,**z)
        portable[task]={m:b for m in SIGS if z['beats'][m]and z['beats']['pooled']}
        print(task,b,portable[task],len(z['held']))
        for s in z['beats']:
            print(s,*[tuple(round(x,5)for x in row[s])for row in z['scores'].values()])
        if task=='rhythm':
            other=[k for k,d in OBS.items()if f.WORKS[k]['panel']=='other'and d[1]]
            for m in ('3/4','6/8','12/8'):
                gr=[k for k in other if sig(k)==m]
                if not gr:continue
                ext=report(task,gr,KEYS,b)
                res['other-'+m]=ext
                print('other',m,len(gr),*[tuple(round(x,5)for x in row[m])for row in ext['scores'].values()])
    o.dump(D/'study.json',dict(study=res,ledger=o.digest(D/'counts.json'),source=o.digest(Path(__file__))))
    o.dump(D/'bar169.json',portable)
if __name__=='__main__':main()
