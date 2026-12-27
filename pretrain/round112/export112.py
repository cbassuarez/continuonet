"""Export the admitted activity head only. Compare the small reader with every stored case."""
from pathlib import Path
import sys,json,math,types
sys.path[:0]=[str(Path(__file__).resolve().parent)]
from fit112 import Data,inputs,load,digest,save,read,span,prob,np,D

def build():
    lock=load(D/'lock.json')
    later=load(D/'check112.json')
    assert later['lock']==digest(D/'lock.json') and later['reserved']==digest(D/'check.json')
    assert lock['values']==digest(D/'vectors.json') and lock['report']==digest(D/'fit112.json')
    assert load(D/'fit112.json')['inputs']==inputs()
    assert later['trial']['active']==dict(mode='density',eligible=True,shape=False)
    a=tuple(load(D/'vectors.json')['active']['density'])
    assert len(a)==57 and all(math.isfinite(v) for v in a)
    src='''"""Probability of at least three upper onset groups over one written bass."""
if __package__:
    from .span112 import features
else:
    from span112 import features
from math import tanh
A='''+repr(a)+'''

def probability(bass,history):
    row=features(bass,history,'density')
    if len(row)!=len(A):raise ValueError('activity input width')
    return .5+.5*tanh(.5*sum(k*x for k,x in zip(A,row)))
'''
    code=types.ModuleType('activity112')
    exec(compile(src,'activity112.py','exec'),code.__dict__)
    checks={}
    for arm in ('fit','work','composer','check'):
        measured=[]
        for item in read(arm).values():
            for stream in item['staves']:
                past=[]
                for base,y in stream:
                    p=code.probability(base,past)
                    assert p==code.probability(base,past[-4:])
                    measured.append(p)
                    past.append((base,y))
        direct=prob(Data(arm).x['density']@np.asarray(a))
        error=float(np.max(np.abs(np.asarray(measured)-direct)))
        assert error<5e-15
        checks[arm]=dict(n=len(measured),maxError=error)
    dest=D/'activity112.py'
    dest.write_text(src)
    save('export',dict(head='active',mode='density',weights=len(a),checks=checks,source=digest(dest),
                  features=digest(D/'span112.py'),lock=later['lock'],results=digest(D/'check112.json')))
    print(checks)
if __name__=='__main__':build()
