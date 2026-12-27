"""A portable conditional law for three new upper attacks. Each history item is a finished contact group."""
from functools import lru_cache
from pathlib import Path
import json
import math

KINDS=('compact','up','down','irregular')


@lru_cache(1)
def fitted():
    model=json.loads(Path(__file__).with_name('touch25.json').read_bytes())
    if model['classes']!=list(KINDS) or model['format']!=1:
        raise ValueError('Wrong attack model')
    return model


def clock(quarters,seconds,strong):
    return [1.,math.log2(max(.125,quarters)),math.log2(max(.16,seconds)),float(strong)]


def distribution(coef,x):
    logits=[sum(a*b for a,b in zip(c,x,strict=True)) for c in coef]
    m=max(logits)
    values=[math.exp(a-m) for a in logits]
    s=sum(values)
    return [v/s for v in values]


def observation(event,kind,width,x,model):
    if kind not in KINDS or width<0:
        raise ValueError('Invalid interval or gesture')
    expected=distribution(model['clock'],x)
    return (int(event),kind,float(width),expected[1])


def summary(items):
    # A strong earlier bias can be individual touch. Shrink short histories.
    n=len(items)
    inv=1./(n+3)
    upward=sum(k=='up' for _,k,_,_ in items)
    rate=(upward-sum(p for _,_,_,p in items))*inv
    broad=sum(k!='compact' for _,k,_,_ in items)
    width=sum(min(2.5,w/.1) for _,_,w,_ in items)
    return [n*inv,broad*inv,upward*inv,width*inv,rate]


def features(x,event,history,mode):
    if mode=='clock':
        return x
    if history and history[-1][0]>=event:
        raise ValueError('Only completed earlier events can enter the attack law')
    recent=[r for r in history if r[0]>=event-4]
    last=recent[-1] if recent else None
    z=x+[float(bool(last) and last[1]==k) for k in KINDS]+[min(2.5,last[2]/.1) if last else 0.]
    if mode=='last':
        return z
    z+=summary(recent)
    if mode=='recent':
        return z
    if mode!='long':
        raise ValueError('Unknown opening history')
    return z+summary(history)


def predict(x,event,history,mode='long',model=None):
    model=fitted() if model is None else model
    result=distribution(model[mode],features(x,event,history,mode))
    return dict(classes=result,up=result[1]/(result[0]+result[1]))
