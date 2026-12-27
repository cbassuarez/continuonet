"""Interleaved musical series. Administrative labels control weighting and never reach inference."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path[:0]=[str(D),str(D.parent/'round101')]
import fit101 as transfer
from fit101 import (streams,Examples,corpus,TRAIN,learn,law,np,digest,load,export,
                    report,predict,R,Q,fingerprint,Counter)
import observe98
from quality98 import evaluate
from matrix98 import examples
from itertools import zip_longest
F=D.parent/'round101'
def panels(raw,control=None,reserve=False):
    result=dict(work=examples('work',control),composer=examples('composer',control),
                live=Examples(streams(raw,[4]),control))
    if reserve:
        result.update(earlier=examples('check',control),test=Examples(streams(raw,[5]),control))
    return result
def merge(raw,no_upper=False):
    a=list(observe98.read('fit'))
    b=[(str(i),'live/'+str(g),s)for i,g,s in streams(raw,TRAIN)]
    pair=[s for items in zip_longest(a,b)for s in items if s is not None]
    data=Examples(pair,'noUpper' if no_upper else None)
    selected=np.char.startswith(data.group,'live/')
    assert selected.sum()==7991 and (~selected).sum()==19548
    distinct=Counter(data.group)
    w=np.array([1/distinct[k]if live else min(1,256/distinct[k])for k,live in zip(data.group,selected)])
    w[selected]/=w[selected].sum()
    w[~selected]/=w[~selected].sum()
    # Verify the grouping is acoustically invisible in the input and target arrays.
    for src,part in ((a,~selected),(b,selected)):
        entire=Examples(src,'noUpper'if no_upper else None)
        assert np.array_equal(data.x[part],entire.x) and np.array_equal(data.y[part],entire.y)
        assert np.array_equal(data.beat[part],entire.beat)
    return data,w,selected

def initialize(hidden,seed):
    if not hidden:return learn.initial('history',seed)
    if hidden==32:return learn.initial('long',seed)
    if hidden==12:return learn.initial('short',seed)
    features=71
    rng=np.random.default_rng(seed)
    def mat(a,b):
        return rng.normal(0.,(2/(a+b))**.5,(a,b)).astype('f')
    return dict(D=np.zeros((features,16),'f'),c=np.zeros(16,'f'),U=mat(features,2*hidden),
        W=mat(hidden,2*hidden),b=np.r_[-np.ones(hidden),np.zeros(hidden)].astype('f'),V=mat(hidden,16))

def assess(p,sets,reset=None):
    return {k:evaluate(d,predict(p,d,reset))for k,d in sets.items()}
def columns(scores):
    return np.array([scores[k]['all']['macro']['loss']for k in ('work','composer','live')])
def pin():
    inputs=[R/'fit.json',R/'composer.json',R/'work.json',R/'selection.json',R/'law98.py',
            R/'learn98.py',R/'matrix98.py',R/'pulse98.py',R/'quality98.py',
            F/'fit101.py',F/'fit.json',F/'sample.json',F/'windows101.py',
            D/'PLAN.md',D/'fold108.py',D/'train108.py']
    return {str(h.relative_to(D.parent)):digest(h)for h in inputs}
def path(key):
    return L/(key+'.npz')
def save(key,p):
    temp=path(key)
    np.savez(temp,**p)
    return digest(temp)
def get(key,row):
    assert digest(path(key))==row['digest']
    with np.load(path(key),allow_pickle=False)as f:return dict(f)
def steps(bundle,width=32,mass=35,seed=10801,window=24,epochs=(32,56,80)):
    data,w,sel=bundle
    weight=(w*np.where(sel,mass/100.,1-mass/100.)).astype('f')
    assert np.isclose(weight.sum(),1)
    p=initialize(width,seed)
    m={k:np.zeros_like(x)for k,x in p.items()}
    v={k:np.zeros_like(x)for k,x in p.items()}
    for t in range(1,max(epochs)+1):
        loss,grad=learn.loss_grad(p,data,weight,truncate=window)
        norm=learn.adam(p,grad,m,v,t,(.012 if width else .035)*(1/3 if t>60 else 1))
        assert np.isfinite(norm+loss)
        if t in epochs:
            yield t,{k:x.copy()for k,x in p.items()},dict(objective=round(loss,6),norm=round(norm,6))

def evidence(raw):
    samples=load(F/'sample.json')
    assert samples['code']==digest(F/'windows101.py')
    return {k:fingerprint(d)for k,d in panels(raw).items()}
