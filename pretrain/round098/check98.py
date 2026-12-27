"""Exact derivative, block, prefix, packing and notation checks."""
from pathlib import Path
import sys,json
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import law98,pulse98
from learn98 import initial,forward,objective,loss_grad
from matrix98 import Examples,read

def small():
    it=iter(read('fit'));a=[]
    for length in (7,5,3,6):
        k,g,m=next(it);a.append((k,g,dict(m,cells=m['cells'][:length])))
    return Examples(a)
def manual(p,x,indices,period=0,pin=None):
    outs=[];states=[];h=np.zeros(p['V'].shape[0],p['V'].dtype)
    for r,(z,beat)in enumerate(zip(x,indices,strict=True)):
        if not beat:h=np.zeros_like(h)
        elif period and beat%period==0:h=pin[r].copy()
        states.append(h.copy())
        y,h=law98.one(z.astype(h.dtype),h,p)
        outs.append(y)
    return np.array(outs),states

def derivative(d,p,span):
    rate=1.e-5
    raw,base=manual(p,d.x,d.beat)
    weight=d.weights().astype(np.float64)
    full,tape=forward(p,d)
    assert np.allclose(raw,full,atol=2.e-13,rtol=0)
    def objective0():
        logits,_=manual(p,d.x,d.beat,span,base)
        return objective(d.y,logits,weight)[0]
    loss,g=loss_grad(p,d,weight,truncate=span,l2=0.)
    assert abs(loss-objective0())<1.e-12
    diff={};nonzero={}
    for k,x in p.items():
        numeric=np.empty_like(x)
        for i in range(x.size):
            save=x.flat[i]
            x.flat[i]=save+rate;above=objective0()
            x.flat[i]=save-rate;below=objective0()
            x.flat[i]=save
            numeric.flat[i]=(above-below)/(2*rate)
        diff[k]=float(np.abs(numeric-g[k]).max())
        nonzero[k]=int((np.abs(g[k])>1.e-10).sum())
    assert max(diff.values())<2.e-8
    return dict(span=span,n=sum(x.size for x in p.values()),loss=loss,maxAbs=diff,nonzero=nonzero)
def behavior():
    d=small();p=initial('short',dtype=np.float64)
    z=forward(p,d)[0]
    # No recurrence from the previous stream. No future row or label.
    d.x[4:7]=1.-d.x[4:7];d.y[4:7]=0.
    diff=np.abs(forward(p,d)[0]-z)
    assert not diff[:4].any()and np.max(diff[4:7])>.01 and not diff[7:].any()
    d=small()
    from matrix98 import pack
    d.idx,d.inv,d.link=pack(d.lengths,2)
    assert np.allclose(forward(p,d)[0],z,atol=1.e-12,rtol=0.)
    return dict(prefixMax=float(diff[:4].max()),resetMax=float(diff[7:].max()))
def pulse():
    f=pulse98.hear
    assert f([],0,96)==[0,0,0,0,0,0]
    assert f([(-2,200,77)],0,96)==[1,1,0,0,0,1]
    assert f([(-30,0,65),(0,13,65)],0,96)==[3,0,0,1,0,0]
    assert f([(1,47,60),(2,83,67),(64,85,60)],0,96,2)==[6,0,1,1,1,0]
    r=[(-7,6,62),(0,66,71),(7,96,62),(68,122,67)]
    assert f(r,0,96)==f(r+[(96,112,64)],0,96)
    assert f(r,0,96)==f([r[0],r[1],(7,113,62),(68,96,67)],0,96)
    assert pulse98.signature(6,8)==(2,1.5,True)and pulse98.signature(3,4)==(3,1.,False)
    assert pulse98.foot([(-5,130,50)],0,96)[2:4]==[1,0]
    assert pulse98.foot([(-5,0,50),(0,55,50)],0,96)[8]==1
    assert pulse98.foot([],0,96)==pulse98.foot([(96,144,60)],0,96)
    assert pulse98.rhythm([0,4,8],False)==7 and pulse98.rhythm([0,6,8],False)==8
def check():
    pulse()
    d=small()
    p=initial('short',dtype=np.float64)
    result=dict(**behavior(),full=derivative(d,p,0),truncated=derivative(d,p,3))
    d.idx,d.inv,d.link=__import__('matrix98').pack(d.lengths,2)
    result['packed']=derivative(d,p,4)
    return result
if __name__=='__main__':
    result=check()
    for k in ('full','truncated','packed'):
        print(k,result[k]['n'],max(result[k]['maxAbs'].values()))
    (D/'gradients.json').write_text(json.dumps(result,indent=1)+'\n')
