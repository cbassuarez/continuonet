"""Learn residual pulse motion at several time scales. The immediately
preceding keys and the slower running pace are distinct predictors."""
import json,math
from pathlib import Path
from functools import lru_cache
import numpy as np
import tempo12,rhythm
from statistics import median

def clip(x,a,b):return min(b,max(a,x))
def motion(times,d):
    times=sorted(a for a in times if 0<=a<d)
    groups=[]
    for a in times:
        if not groups or a-groups[-1]>.056:groups.append(a)
    steps=[b-a for a,b in zip(groups,groups[1:]) if .063<=b-a<=.33]
    return [clip((median(steps)-.17)*6,-.7,.7) if steps else 0.,float(bool(steps)),
            min(4,len(steps))/3.,float(bool(groups) and groups[-1]>.64*d)]
class State:
    def __init__(self):
        self.avg=[0.]*3;self.mass=0.;self.note=[0.]*4;self.last=0.
    def add(self,q,logtime,notes):
        for j,tau in enumerate([1.5,4.,12.]):
            a=math.exp(-q/tau)
            self.avg[j]=a*self.avg[j]+(1-a)*logtime
        self.mass+=q;self.last=logtime;self.note=notes
    def features(self,x):
        a,b,c=self.avg
        return [1.,x[0],x[1],x[2],x[3],x[5],x[7],x[15],x[19],self.last*8,
                a*10,b*10,c*10,(a-b)*15,(b-c)*20,a*x[0]*10,float(self.mass<4),
                *self.note,self.note[2]*a*8,self.note[0]*x[3]]

def collect():
    import trajectories
    scores,takes,midi=trajectories.inputs()
    for take in takes:
        work=take['piece'];seq=scores[work];tag=work,take['player'],take['take']
        raw=midi[tag];present={(m,t)for m,t,d in raw}
        anchors=[(s['b'],g['t'])for s,g in zip(seq,take['groups'])]
        marks=set(anchors);upper=[t for m,t,u in raw if (m,t)not in marks and m>=48 and u>=.025]
        periods={}
        for i,(first,last) in enumerate(zip(anchors,anchors[1:])):
            s=seq[i]
            if first not in present or last not in present or s['do'] is None:continue
            if abs(seq[i+1]['on']-s['on']-s['d'])>.01:continue
            period=(last[1]-first[1])/s['d']
            if .22<=period<=2.3:periods[i]=period
        if not periods:continue
        ref=median(periods.values());block=[]
        for i,p in periods.items():
            if i-1 not in periods:
                if block:yield tag,block
                state=State();block=[]
            x=trajectories.state(seq,i);sec=anchors[i+1][1]-anchors[i][1]
            logtime=clip(math.log(p/ref),-.235,.235)
            t=anchors[i][1]
            q=seq[i]['d']
            block.append((i,state.features(x),logtime,q))
            state.add(q,logtime,motion([a-t for a in upper if t<=a<t+sec],sec))
        if block:yield tag,block
def fit():
    blocks=list(collect())
    g,x,y=map(np.array,zip(*[(tag[0],x,y) for tag,b in blocks for i,x,y,q in b]))
    heads=[rhythm.fit_ridge(x[g<4,:k],y[g<4],30.) for k in (9,10,17,x.shape[1])]
    def errors(k):
        sel=g==k
        preds=[x[sel,:len(w)]@w for w in heads]
        return dict(n=int(sel.sum()),rmse=[float(((p-y[sel])**2).mean()**.5) for p in preds])
    # Carry a short sequence of residuals together. Block boundaries
    # correspond to verified bass attacks. Preserve timing correlations.
    reservoir=[]
    for tag,block in blocks:
        if tag[0]>=4 or len(block)<6:continue
        smooth=0.;curve=[];width=0.
        for i,x1,z,q in block:
            err=z-float(heads[-1]@x1)
            a=math.exp(-q/2.35)
            smooth=smooth*a+(1-a)*clip(err,-.16,.16)
            if not curve:start=i
            curve.append([width,round(smooth,7)])
            width+=q
            if width>=12 and len(curve)>=5:
                reservoir.append(dict(source=[*tag,start],motion=curve,width=width))
                curve=[];width=0.
    doc=dict(heads=[w.tolist() for w in heads],residuals=reservoir)
    Path('models/breath13.json').write_text(json.dumps(doc,separators=(',',':')))
    report=dict(n=int(sum(g<4)),blocks=len(reservoir),columns=['score','previous period','1.5, 4 and 12 quarters','preceding hand'],
        tests={k:errors(k) for k in (4,5)},method='One-step log-period RMSE relative to median verified pulse per take. Clipped to +/-0.235. Resets at broken anchors. Source works 001-003. Curves preserve sequences of smoothed residuals from at least 12 quarters and 5 events. Tests precede blending, sampling and cadence holds.')
    Path('results/breath13.json').write_text(json.dumps(report,indent=1))
    print(report)
@lru_cache(None)
def model():return json.load(open('models/breath13.json'))

class Pulse(tempo12.Pulse):
    def __init__(self,e):
        super().__init__(e);self.phrase=State()
        self.previous=None;self.offset=0.;self.air=0.
        self.rng=np.random.default_rng([e.seed,120119])
        self.draw=None
    def advance(self,k,x,dv,kb,dev):
        base=super().advance(k,x,dv,kb,dev)
        if not kb.right.macro:return base
        if k:
            period=kb.mpb*1.e-6
            fresh=[kb.sec(n['a']-kb.start) for n in kb.notes[kb.first:] if n['hand']=='R' and n['m']>=48 and kb.sec(n['u']-n['a'])>.025]
            self.phrase.add(self.e.score[k-1]['d'],clip(math.log(period*self.e.bpm/60),-.235,.235),
                            motion(fresh,kb.sec(kb.stop-kb.start)))
        doc=model();v=self.phrase.features(x)
        pred=sum(a*b for a,b in zip(v,doc['heads'][-1]))
        if self.draw is None or self.offset>=self.draw['width']:
            self.draw=doc['residuals'][int(self.rng.integers(len(doc['residuals'])))]
            self.offset=0.
        curve=self.draw['motion'];j=sum(t<=self.offset for t,_ in curve)-1
        w=curve[j][1]
        if j+1<len(curve):
            f=(self.offset-curve[j][0])/(curve[j+1][0]-curve[j][0])
            w+=f*(curve[j+1][1]-w)
        self.offset+=self.e.score[k]['d']
        self.air=.55*self.air+.45*w
        shift=clip(.84*base+.38*pred+.69*self.air,-.162,.162)
        kb.right.clock13=dict(block=self.draw['source'],prediction=float(pred),air=float(self.air),base=float(base),
                 slower=self.phrase.avg[1],history=self.phrase.note,shift=float(shift))
        return shift
if __name__=='__main__':fit()
