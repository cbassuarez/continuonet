"""Elapsed intervals and moving hand positions for continuous arpeggiation."""
from functools import lru_cache
from pathlib import Path
import json,math
import numpy as np

@lru_cache(1)
def motor():
    return json.loads(Path(__file__).with_name('motor.json').read_bytes())

@lru_cache(192)
def noise(seed,event,number,block):
    # A random-access stream. Block boundaries have no musical effect.
    rng=np.random.default_rng([seed,event,number,block,60053])
    return tuple(float(x) for x in rng.normal(size=64))

def gap(seed,event,mode,index,history):
    """The history contains actual attack spacings in seconds."""
    number=('wave','circle','arc','fan','combined','collect').index(mode)
    block,pos=divmod(index,64)
    m=motor()
    center=m['centerMs']
    width=m['iqrMs']
    # The player's minimum is tighter than some measured sweeps.
    # Smooth compression near either limit preserves unequal attacks.
    def project(ms):
        s=2*width/3
        return 78.5+s*(math.log1p(math.exp((ms-78.5)/s))-math.log1p(math.exp((ms-148.)/s)))
    # Apply the same constant log-location shift to past and future pace.
    # Treat the projected brisk center as the new equilibrium.
    mean=m['pooledByte'][0]*m['pooledScale']
    intercept,slope=(m['paceScale']*np.array(m['paceByte']) if 'paceByte' in m else (mean,0.))
    past=[math.log(dt*1000/project(center))+mean for dt in history[-3:]]
    prediction=intercept+slope*(sum(past)/len(past)-mean if past else 0.)
    # Gaussian log noise having the measured IQR at the raw brisk center.
    sigma=math.asinh(width/(2*center))/.67449
    raw=center*math.exp(prediction-mean+sigma*noise(seed,event,number,block)[pos])
    return float(project(raw)*.001)

@lru_cache(256)
def interval(seed,event,mode,index):
    # Short collecting rolls and the opening of a composite ending.
    past=[]
    for j in range(index+1):
        past.append(gap(seed,event,mode,j,past))
    return past[-1]

def ranges(keys,previous,seed,event,n,incoming,opening):
    """Change positions successively. Never require a hand to hold this span."""
    floor=keys[0]
    notes=sorted(set(keys)|{k+12 for k in keys if k+12<=min(84,floor+19)})
    if len(notes)<4 or n<8:
        return
    rng=np.random.default_rng([seed,event,60077])
    old=previous['pitches'] if previous else []
    if incoming:
        pos=notes.index(incoming['m'])
    elif old:
        motion=old[-1]-old[-2]
        pos=min(range(len(notes)),key=lambda i:(notes[i]==old[-1],
               abs(notes[i]-old[-1])+2.25*((notes[i]-old[-1])*motion<0),i))
        if abs(notes[pos]-old[-1])>9:return
    else:
        pos=notes.index(opening[0])
    direction=(1 if opening[1]>opening[0] else -1) if not old else (1 if old[-1]>old[-2] else -1)
    if pos>=2:direction=-1
    if pos==0:direction=1
    lo,mid,hi=motor()['spanQuartiles']
    for ceiling in sorted({min(len(notes)-1,i) for i in (5,4,3)},reverse=True):
        if pos>ceiling:continue
        seq=[notes[pos]]
        top=ceiling
        bottom=0
        while len(seq)<n:
            if pos==bottom and direction==-1:
                direction=1
                target=float(rng.triangular(lo,mid,hi))
                top=min(range(bottom+3,ceiling+1),key=lambda i:abs(notes[i]-notes[bottom]-target))
            if pos==top and direction==1:
                direction=-1
                target=float(rng.triangular(lo,mid,hi))
                bottom=min(range(top-2),key=lambda i:abs(notes[top]-notes[i]-target))
            pos+=direction
            seq.append(notes[pos])
        pos=notes.index(seq[0])
        direction=1 if seq[1]>seq[0] else -1
        if set(keys)<=set(seq) and max(seq)>max(keys) and max(abs(q-r) for q,r in zip(seq,seq[1:]))<=9:
            yield tuple(seq)
