"""Causal rhythmic patterns of the upper staff, counted in metrical beats.
The trainer never sees any features of the current or later performance.
"""
from pathlib import Path
import json,math
from functools import lru_cache
from collections import Counter
import numpy as np

NAMES='rest single offbeat even late early triple split four rapid'.split()
K=len(NAMES)
# Tuple of attack locations on a twelve-part clock. Coarse bins keep
# long-short attacks separate from equal notes and explicit triplets.
def classify(times):
    y=sorted(set(times))
    if not y:return 0
    if y[0]>1:return 2
    if len(y)==1:return 1
    if len(y)==2:return 3 if 5<=y[1]<=7 else 4 if y[1]>=8 else 5
    if len(y)==3:return 6 if abs(y[1]-4)+abs(y[2]-8)<=1 else 7
    return 8 if len(y)==4 else 9

def pulse(meter):return .75 if meter==1.5 else 1.
def feature(a,b,finish,j,count,history,bank,period):
    # Within-pass history and repeated-position history are separate.
    # Ignoring either source leaves the metrical part unchanged.
    progress=j/max(1,count-1)
    z=[1.,a==0,a%period==0,(a+1)%period==0,a==b-1,j==0,j==count-1,
           min(1,a/max(b,1)),progress,4*progress*(1-progress),
           period==3,period==4,period==2,a<period,finish]
    def atom(q):
        return [float(i==q) for i in range(K)]
    tail=lambda offset:history[-offset] if len(history)>=offset else -1
    h=tail(1)
    z+=[h==tail(2) and h>=0,h==tail(3) and h>=0]
    for idx in (1,2,period):z+=atom(tail(idx))
    last=lambda k:bank[-k].get(a,-1) if len(bank)>=k else -1
    z+=atom(last(1))+atom(last(2))
    # Return a persistent rhythm after a new intervening pass.
    past=[m[a] for m in bank[:-1] if a in m]
    z+=[past.count(k)/max(1,len(past)) for k in range(K)]
    z.extend([a>0 and bool(bank) and bank[-1].get(a-1)==h,
              a>0 and len(bank)>1 and bank[-2].get(a-1)==h])
    return z

CUTS=(15,17+3*K,17+6*K+2)

def rows(w):
    n=len(w['passes']);unit=pulse(w['meter']);beats=round(w['length']/unit)
    period=round(w['meter']/unit)
    bank=[]
    for j,line in enumerate(w['passes']):
        series=[set() for _ in range(beats)]
        for pitch,t,u in line:
            if t<0 or u-t<.045:continue
            k=math.floor(t/unit+.0001)
            if 0<=k<beats:series[k].add(min(11,round((t/unit-k)*12)))
        history=[]
        for a,events in enumerate(series):
            feat=feature(a,beats,j==n-1 and a==beats-1,j,n,history,bank,period)
            target=classify(events)
            yield feat,target
            history.append(target)
        bank.append(dict(enumerate(history)))

def soft(x):
    q=np.exp(x-x.max(-1,keepdims=True))
    return q/q.sum(-1,keepdims=True)

def fit(x,y,g):
    # Classifier with L2 shrinkage. Preserve some work-size weighting.
    counts=Counter(g)
    w=np.array([1/math.sqrt(counts[k]) for k in g])
    w/=w.mean()
    B=np.zeros((x.shape[1],K));v=B.copy();m=B.copy()
    penalty=np.ones_like(B)*6.;penalty[0]=.05
    truth=np.eye(K)[y]
    for j in range(1,251):
        grad=x.T@((soft(x@B)-truth)*w[:,None])+penalty*B
        m=.9*m+.1*grad;v=.98*v+.02*grad*grad
        B-=.061*m/(1-.9**j)/(np.sqrt(v/(1-.98**j))+1.e-7)
    return B

def train():
    import episodes8,blind9
    works=episodes8.works()
    data=[(w['group'],x,y) for w in works for x,y in rows(w)]
    g,x,y=zip(*data);X=np.array(x,float);y=np.array(y)
    models=[fit(X[:,:k],y,g) for k in CUTS]
    def scores(w):
        a,t=zip(*rows(w));a=np.array(a,float)
        losses=[-np.log(soft(a[:,:k]@m)[np.arange(len(t)),t]) for k,m in zip(CUTS,models)]
        return dict(beats=len(t),nats=np.mean(losses,axis=1).tolist(),tokens=np.bincount(t,minlength=K).tolist())
    result=dict(beats=len(g),distinct_scores=dict(Counter(g)),tokens=dict(Counter(NAMES[k] for k in y)),
                classes=NAMES,tests={w['id']:scores(w) for w in blind9.works()},
                models=['meter and position','plus preceding beats','plus same place in earlier passes'],
                scope='Upper-staff attack groups per quarter, or per dotted eighth in 3/8. Simultaneous notes count once. Bach 988 aligned by harmonic position, Marcello recorder part. These are notation tests on the extracted lines. No audio or timing labels.')
    Path('models/meter12.json').write_text(json.dumps(dict(names=NAMES,matrices=[q.tolist() for q in models]),indent=1))
    Path('results/meter12.json').write_text(json.dumps(result,indent=1))
    print(result)
@lru_cache(None)
def model():
    d=json.loads(Path('models/meter12.json').read_text())
    return [np.asarray(q) for q in d['matrices']]

def predict(a,b,j,n,history,bank,period,depth=2):
    M=model()[depth]
    x=feature(a,b,j==n-1 and a==b-1,j,n,history,bank,period)
    return np.asarray(x[:len(M)],float)@M

def positions(ticks,start,width):
    # Soft clusters for chord fingers. Do not relabel a late attack as
    # a new downbeat or count a held-over note as an onset.
    p=[]
    for t in sorted(set(ticks)):
        if not start<=t<start+width:continue
        if p and t-p[-1]<.114*width:continue
        p.append(t)
    return [min(11,round((q-start)*12/width)) for q in p]

class Listener:
    def __init__(self,e):
        self.unit=round(960*pulse(e.meter))
        self.period=round(e.meter/pulse(e.meter))
        self.width=round(e.qlen*960)
        self.size=math.ceil(self.width/self.unit)
        self.total=e.cycles
        self.cycle=-1
        self.bank=[];self.history=[];self.attacks=[]
        self.last=None;self.recent=[]
    def begin(self,s):
        if s.cycle==self.cycle:return
        if self.cycle>=0:self.bank.append(dict(enumerate(self.history)))
        self.cycle=s.cycle
        self.start=self.width*self.cycle;self.history=[];self.attacks=[]
        self.last=None
    def add(self,fresh,t,u):
        hear=sorted(set(a for a in fresh if t<=a<u))
        self.attacks+=hear
        result=[]
        while self.start+(len(self.history)+1)*self.unit<=u:
            a=self.start+len(self.history)*self.unit
            pos=positions(self.attacks,a,self.unit)
            h=classify(pos);self.history.append(h)
            result.append([a,NAMES[h],pos])
            self.attacks=[x for x in self.attacks if x>=a+self.unit]
        return result
if __name__=='__main__':train()
