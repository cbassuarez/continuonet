"""Streaming recurrent correction to an activity logit, with no access to a future event."""
from pathlib import Path
from math import exp,tanh,log2,isfinite
import json


def unpack(data):
    width=data['width']
    out={}
    for k,shape in [('W',(5,width)),('G',(5,width)),('U',(width,width)),('v',(width,1))]:
        array=data[k]
        m,n=shape
        values,scale=array['q'],array['scale']
        if len(values)!=m*n or scale<=0 or not isfinite(scale) or any(
            type(q)!=int or abs(q)>127 for q in values):
            raise ValueError('Unexpected weight')
        flat=[q*scale for q in values]
        out[k]=[flat[i:i+n] for i in range(0,len(flat),n)]
    return out


def product(row,weight):
    return [sum(x*y for x,y in zip(row,c,strict=True)) for c in zip(*weight,strict=True)]


class Track:
    def __init__(self,bundle=None):
        if bundle is None:
            bundle=json.loads(Path(__file__).with_name('weights.json').read_bytes())
        self.width=bundle['width']
        self.weights=unpack(bundle)
        self.reset()

    def reset(self):
        self.h=[0.]*self.width

    def prior(self):
        return product(self.h,self.weights['v'])[0]

    def advance(self,observed,*,neutral=False):
        # Supply exactly one finished eligible span, or None to indicate a gap.
        if observed is None:
            self.reset()
            return
        active,logquarters,strong,pulse,logseconds=observed
        if active not in (-.5,.5) or not all(isfinite(s) for s in observed):
            raise ValueError('Expected a measured activity and finite timing')
        if neutral:
            observed=[0.,*observed[1:]]
        w=self.weights
        cand=product(observed,w['W'])
        prev=product(self.h,w['U'])
        gates=product(observed,w['G'])
        self.h=[u+(tanh(a+b)-u)/(1+exp(1-d))
                for u,a,b,d in zip(self.h,cand,prev,gates,strict=True)]
