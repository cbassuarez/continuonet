"""Causal predictors shared by pretraining and the player. Seconds throughout."""
import json,math
from functools import lru_cache
from pathlib import Path
import numpy as np

def clamp(x,lo,hi):return max(lo,min(x,hi))
def sigmoid(x):return 1/(1+math.exp(-clamp(float(x),-30,30)))
def soft(x):
    p=np.exp(x-np.max(x));return p/p.sum()
@lru_cache(None)
def weights(name):
    o=json.loads(Path('models',name+'20.json').read_text())
    return {k:np.array(v)for k,v in o.items()}

def profile(gaps):
    z=np.log(np.asarray(gaps)/.11)
    return np.array([z.mean(),z[0],np.mean(z[1:]) if len(z)>1 else z[0],z[-1],
                     float(len(z)==3),math.log(len(z)/4)])
class Trace:
    """The most recent gesture and the recording's empirical playing habits."""
    def __init__(self):
        self.last=np.zeros(6);self.total=np.zeros(6);self.count=0
    def add(self,gaps):
        self.last=profile(gaps);self.total+=self.last;self.count+=1
    def context(self,n=6):
        return [float(self.count>0),*self.last[:n],min(self.count,5)/5,
                *(self.total[:n]/max(1,self.count))]
    def row(self,p,q,gaps,stop=False):
        k=len(gaps);z=[math.log(g/.11)for g in gaps]
        h=3 if stop else 0
        x=[1.,k==h,k==h+1,k==h+2,min(12 if stop else 6,k)/6,k%2,math.log((k+1)/4),p>q,abs(p-q)==2,min(2,(p-60)/12)]
        x.extend([float(np.std(z)) if stop else float(k>0),z[-1] if k else 0,sum(z)/max(1,k),z[-2] if k>1 else 0,
                  z[0] if k else 0,z[0]*(k%2)if k else 0])
        return x+self.context(6 if stop else 4)
    def next(self,p,q,gaps,mode='full',stop=False):
        key='continue' if stop else 'gap'
        x=np.array(self.row(p,q,gaps,stop))
        beta=weights('pulse')[key+'_'+mode]
        v=float(x[:len(beta)]@beta)
        return sigmoid(v) if stop else .11*math.exp(clamp(v,-.6,.88))

def shortrow(steps,span,beat,gaps,prev,overall):
    import feather13
    n=len(steps)-1;k=len(gaps);family=feather13.family(steps)
    z=[math.log(g/.12)for g in gaps]
    return [1,clamp(math.log(span/.7),-1.8,1.6),clamp(math.log(beat/.7),-1,1),n/5,k/max(1,n),
            k==0,k==n-1,steps[0]!=0,steps[k+1]>steps[k],abs(steps[k+1]-steps[k])>1,
            *(family==f for f in feather13.FAMILIES),float(bool(z)),z[-1] if z else 0.,sum(z)/max(1,k),
            float(prev is not None),prev or 0.,overall or 0.]

def shortgap(steps,span,beat,prefix,prev,overall,mode):
    b=weights('pulse')['short_'+mode]
    x=shortrow(steps,span,beat,prefix,prev,overall)
    return .12*math.exp(clamp(float(x[:len(b)]@b),-.5,.8))
