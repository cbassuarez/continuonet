"""Existing grouping odds at new bass entries. No additional fitting."""
from pathlib import Path
import json,sys,math
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from fit65 import data,Rows,sha,pin,dump,law
sys.path.insert(0,str(D.parents[1]/'round062/written'))
import law62
pin(D/'results.json','5d7219dae0ff6d4db8dffca2e31aa6ae42a11a998f6b7d3aa66914ef5e0a55d4')
pin(D/'onset65.json','304bd18c5f135c641ee0c24d693f3f4313437aa5e7f3821a1bd72bdc838f9846')
def contrast(x,moved):
    bits=''.join(str(int(v!='1'))for v in x)
    p=law62.forecast(bits,moved)
    mid=law.forecast(x,False)
    high=law.forecast(x,True)
    lift=(1/high[0]-1)/(1/mid[0]-1)
    t=high[2]/(1-high[0])
    def split(a):return (1-a,a*(1-t),a*t)
    return high,split(p),split(p*lift/(1-p+p*lift))
def test(d):
    eligible=d.entry&d.fast&np.array([len(v)>=3 for v in d.x])
    w=d.weight(eligible)[eligible]
    y=d.y[eligible]-1
    history=np.array(d.x)[eligible]
    out={}
    for motion in [True,False]:
        ms={}
        for k,p in zip(('broad','unchanged','relative'),zip(*[contrast(x,motion)for x in history]),strict=True):
            p=np.array(p)
            ms[k]=dict(ce=w@(-np.log(p[np.arange(len(p)),y])),brier=w@((p-np.eye(3)[y])**2).sum(1),
                       predicted=(w@p).tolist())
        out['moving' if motion else 'same']=ms
    return dict(count=int(d.n@eligible),players=len(set(d.player[eligible])),observed=(w@np.eye(3)[y]).tolist(),test=out)
if __name__=='__main__':
    res={width:{k:test(Rows(rows,p))for k,p in [('fit',['1','2','3']),('4',['4']),('5',['5'])]}
         for width,rows in data('live').items()}
    for tag,r in res['24'].items():
        print(tag,r['count'],r['players'],r['observed'])
        for a,v in r['test'].items():print(a,[round(b['ce'],3)for b in v.values()])
    dump(D/'transfer.json',dict(method=sha(Path(__file__)),plan=sha(D/'TRANSFER.md'),results=res))
