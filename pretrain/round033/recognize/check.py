"""Independent scorer tests on artificial times, with no reader, model or playback."""
import itertools
import math
import os
from pathlib import Path
import sys
from statistics import fmean,pstdev

for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[key]='1'
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
from score import MAIN,OTHER,TRIO,describe,observe,score,crossfit

def simple(rows,swap):
    """Classify using scalar arithmetic, actual label swaps and no matrix indexing."""
    orders=[values[::-1] if swap[line] else values for line,seed,values in rows]
    votes=[]
    for test,(line,seed,_) in enumerate(rows):
        fit=[orders[j] for j,(i,s,v) in enumerate(rows) if i!=line and s!=seed]
        keys=orders[test][0].keys()
        sig={k:pstdev(v[k] for row in fit for v in row) for k in keys}
        centers=[{k:fmean(row[l][k] for row in fit) for k in keys} for l in range(2)]
        for label,v in enumerate(orders[test]):
            dist=[sum(((v[k]-c[k])/sig[k])**2 for k in keys if sig[k]>1e-10) for c in centers]
            votes.append(.5 if abs(dist[0]-dist[1])<=1e-10 else int(dist[label]<dist[1-label]))
    return fmean(votes)

def label_probe(labels,meter,spurious=False):
    # Timing patterns are test vectors only, never training performances.
    samples=[]
    for line,seed,ins in itertools.product(range(8),range(3),('a','b')):
        group={}
        for i,style in enumerate(labels):
            positions=(0,) if spurious else ((0,), (0,720), (0,480,960))[i]
            notes=[[t+a,t+a+100,60+i,2] for t in range(0,23040,2880) for a in positions]
            notes+=[[0,100+i,36+i,0],[23040+i*80,24720,60,2]]
            group[style]=dict(tempo=[[0,500000+i*70000]],midi=style,notes=sorted(notes))
        samples.append(dict(line=line,common=dict(seed=seed,instrument=ins),rows=group))
    summary,_=score(samples,labels,('a','b'),meter,8)
    assert math.isclose(summary['accuracy'],1/len(labels) if spurious else 1)
    if len(labels)==2:
        assert summary['gate']==(not spurious)
        assert summary['exact']['p']==(1 if spurious else 2/256)
    # A missing class drops its entire matched group.
    samples[2]['rows'][labels[0]]=dict(declined='synthetic')
    assert score(samples,labels,('a','b'),meter,8)[0]['matched']==47

def check():
    assert __debug__
    assert describe([(0,120),(720,840)],'3/4')['dotted']==1
    assert describe([(0,120),(480,600)],'3/4')['equal']==1
    assert describe([(0,120),(720,840),(960,1080)],'6/8')['dotted']==1
    assert describe([(0,120),(480,600),(960,1080)],'6/8')['equal']==1
    for labels,meter in ((MAIN,'3/4'),(OTHER,'6/8'),(TRIO,'3/4')):
        label_probe(labels,meter)
        label_probe(labels,meter,True)
    swaps=np.array(list(itertools.product((0,1),repeat=5)))
    rows=[(l,s,[dict(a=(l+s+i)%3,b=(s*l+i*s*2)%5,z=2) for i in range(2)])
          for l in range(5) for s in range(3)]
    fast,_,ledger=crossfit(rows,MAIN,swaps)
    slow=[simple(rows,swap) for swap in swaps]
    assert np.allclose(fast,slow,atol=1e-12,rtol=0)
    # Change the paired target as well as every other example sharing its seed or line.
    # The untouched target must receive the same decision.
    for l,s,x in rows:
        if l==0 or s==0:
            for y in x[1 if l==s==0 else 0:]:
                y.update(a=100,b=2200,z=-200)
    other=crossfit(rows,MAIN,swaps)[2]
    assert ledger[0]['votes'][0]==other[0]['votes'][0]
    print('Timing grids, planted signal, metadata-only null, group refusal, 32 scalar permutations and fold isolation passed.')

if __name__=='__main__':
    check()
