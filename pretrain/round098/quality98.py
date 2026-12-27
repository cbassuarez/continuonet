"""Compare whole work groups, including quiet pulses. All logarithms are natural."""
from pathlib import Path
import json,sys
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from learn98 import T,K
def mean(x):return round(float(np.mean(x)),7)
def stats(y,p):
    q=p[:,:K].astype(float)
    z=np.clip(p[:,K:].astype(float),1.e-9,1-1.e-9)
    b=y[:,K:]
    win=q.argmax(axis=1)
    peak=q.max(axis=1)
    right=y[np.arange(len(q)),win]
    bins=np.minimum(9,(peak*10).astype(int))
    cal=sum(abs(float((peak[bins==j]-right[bins==j]).sum()))for j in range(10))/len(peak)
    return dict(loss=mean(-(y[:,:K]*np.log(q.clip(1.e-9,1))).sum(axis=1)),
        aux=mean(-b*np.log(z)-(1-b)*np.log1p(-z)),
        brier=mean(np.square(y[:,:K]-q).sum(axis=1)),accuracy=mean(right),calibration=round(cal,7))
def report(data,pred,select=None):
    assert np.isfinite(pred).all() and len(pred)==len(data.y)
    sel=np.ones(len(data.y),bool)if select is None else select
    if not sel.any():return None
    g=data.group[sel];y=data.y[sel];p=pred[sel]
    records=[(name,stats(y[g==name],p[g==name])) for name in sorted(set(g))]
    pooled=stats(y,p)
    macro={k:mean([q[k]for _,q in records])for k in pooled}
    return dict(n=int(sel.sum()),groups=len(records),macro=macro,micro=pooled)
def evaluate(data,z):
    return dict(all=report(data,z),steady=report(data,z,data.steady))
def empirical(data):
    w=data.weights().astype(float)*len(data.x)
    count=data.y.T@w
    return np.r_[(count[:K]+.5)/(w.sum()+.5*K),(count[K:]+.5)/(w.sum()+1.)]
