"""Only completed events enter memory. At a new position the written
destination is visible, its realized duration and decoration are not."""
from collections import defaultdict
import math
import numpy as np
import pulse20 as pulse, ornament11

# 0 plain, 1 alternation, 2 rebound, 3 turn, 4 leaning note.
LABELS=('plain','short_trill','mordent','turn','grace')
def interval(d):
    if d is None:return [0]*7
    return [1,d==0,d>0,d in (-1,-2),d in (1,2),abs(d)>4,abs(d)==1]
def descriptor(p,b,d,before,after,strong,fig=""):
    t=pulse.clamp(math.log2(max(.09,d)),-3,2)
    return ([1,t,t*t,max(0,t),d<.5,d==.5,d==1,float(strong),pulse.clamp((p-69)/12,-2,2),
             b is not None,*[((p-b)%12 in pcs if b is not None else False) for pcs in [(0,),(3,4),(7,),(8,9)]],
             *interval(before),*interval(after),bool(after and before and before*after<0),*(m in fig for m in ("4","6","7","#3"))],
            (min(2,int(d>=.5)+int(d>=1)),0 if not after else (1 if after>0 else -1)*(1 if abs(after)<=2 else 2),bool(strong)))
def performance(b,d,pulse_sec,prev,nxt,strong,role):
    delta=0 if nxt is None else nxt-b
    x=pulse.clamp(math.log2(max(.08,d*pulse_sec)),-2.5,2.5)
    return ([1,x,x*x,max(0,x),pulse.clamp(math.log(pulse_sec/.7),-1,1),strong,(b-48)/12,
             delta%12==5,role=='6',role=='7',*interval(None if prev is None else b-prev),*interval(delta)],
            (min(2,int(d>=.75)+int(d>=1.5)),int(delta%12==5) or 2*int(abs(delta)<=2),bool(strong)))
class Archive:
    """Short memory is two contacts. The longer record is updated with
    each completed choice, including unmarked positions and silence."""
    def __init__(self,n):
        self.n=n;self.events=[];self.sums=np.zeros(n)
        self.context=defaultdict(lambda:np.zeros(n))
        self.last=-999;self.cut=0
    def pause(self):
        self.cut=len(self.events);self.last=-999
    def before(self,item):
        written,token=item;h=self.events;n=len(h)
        recent=[int(len(h)-self.cut>j and h[-1-j]==k) for j in (0,1) for k in range(1,self.n)]
        v=self.context.get(token)
        if v is None:v=np.zeros(self.n)
        # Shrink histories of one or two previous signs before comparing
        # works. The current outcome is withheld until the keys are down.
        overall=self.sums[1:]/(n+12)
        local=v[1:]/(sum(v)+4)
        gap=min(8,n-self.last)
        return [*written,*recent,min(2,n-self.cut)/2,min(16,n)/16,1/gap,
                *(4*overall),*(4*local),min(8,sum(v))/8,
                int(self.last>=0)*math.exp(-gap/3)]
    def add(self,item,outcome):
        self.sums[outcome]+=1;self.context[item[1]][outcome]+=1
        if outcome:self.last=len(self.events)
        self.events.append(outcome)
    def predict(self,name,item,mode):
        x=np.array(self.before(item))
        fit=pulse.weights(name)
        w=fit[mode]
        return pulse.soft(x[:len(w)]@w)
def detected(notes,tones,b,d):
    # Input is (key,on,release) in seconds from this figure. Earlier held
    # keys are not fresh attacks. All observations stop at the current cut.
    rows=sorted(((m,t,min(u,d),j) for j,(m,t,u)in enumerate(notes)
                 if m>=max(48,b+4) and 0<=t<d and min(u,d)-t>=.016),key=lambda r:r[1])
    g=ornament11._shape(rows,set(tones)|{b%12},0,d)
    if g:
        fam=g['kind'];steps=g['steps']
        lab={'trill':1,'upper':2,'lower':2,'turn':3,'line':0}[fam]
        if len(steps)==2:lab=4
        if not lab and len(steps)>=4 and steps[0]==steps[-1]:lab=3
        g['keys']=[notes[i][0]for i in g['indices']]
        return (2 if lab else 1),lab,g
    late=any(max(.16,.25*d)<a<d-min(.08,.12*d) for _,a,u,_ in rows)
    return int(late),0,None
def relative(name,probs):
    p=pulse.weights(name)['rates']
    log=np.log(np.maximum(probs,1e-6)/p)
    return np.clip(log[1:]-log[0],-2.7,2.7)
