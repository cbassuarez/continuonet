"""Evaluate one locked learner on nine separated editions, including the strict subset."""
from pathlib import Path
import json,sys
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from lock98 import sealed
from train98 import examples,forward,law,load,digest,params,dump
from quality98 import report,empirical,mean

def test():
    spec=sealed()
    assert spec==load(D/'lock.json')
    src=load(D/'selection.json')
    x=examples('check')
    q=empirical(examples('fit'))
    predictions={'constant':np.broadcast_to(q,x.y.shape)}
    for k in spec['baselines']+[spec['prediction']]:
        p=params(k,src['fits'][k])
        predictions[k]=law.probabilities(forward(p,x)[0])
    for m in spec['controls']:
        d=examples('check',m)if m!='reset'else x
        assert np.array_equal(d.y,x.y)
        predictions[m]=law.probabilities(forward(p,d,'zero'if m=='reset'else None)[0])
    groups={}
    for g in sorted(set(x.group)):
        where=x.group==g
        groups[g]=dict(n=int(where.sum()),steady=int((where&x.steady).sum()),strict=bool(x.strict[where].all()),
            ce={k:report(x,z,where)['macro']['loss']for k,z in predictions.items()})
    out=dict(source=digest(Path(__file__)),lock=digest(D/'lock.json'),inputs=digest(D/'check.json'),
             cases=x.info(),groups=groups)
    for name,mask in [('check',np.ones(len(x.y),bool)),('strict',x.strict)]:
        out[name]={k:dict(all=report(x,z,mask),steady=report(x,z,x.steady&mask))for k,z in predictions.items()}
    return out
if __name__=='__main__':
    result=test()
    dump(D/'transfer.json',result)
    for k in result['check']:
        print(k,[[result[section][k][s]['macro']['loss']for s in ('all','steady')]for section in ('check','strict')])
