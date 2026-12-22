"""Predict the length of the next written bass window from earlier performance.
A separate running balance keeps a few stretched figures from accumulating.
"""
from pathlib import Path
from functools import lru_cache
import math,json
import numpy as np
import rhythm,trajectories

def row(x,clock,motions):
    prev=(clock[-1] if clock else 0.)
    recent=clock[-4:]
    tail=sum(recent)/max(1,len(recent))
    obs=motions[-1] if motions else [0.]*5
    return [1.,x[0],x[1],x[2],x[3],x[5],x[7],x[15],x[19],x[10],
            x[0]==x[1]*2,x[0]==x[2]*2,x[0]<0, x[2]<0,x[2]-x[0]*.5,x[0]*x[3],
            prev*8,tail*8,*[v*8 for v in ([0.,0.,0.]+clock)[-3:-1]],
            (prev-tail)*8*x[0],prev*8*(x[1]<0),prev*8*(x[0]==2*x[1]),tail*8*x[3],
            *obs,obs[1]*x[3],obs[1]*prev*8,obs[3]*x[0]]
def describe(keys,dur):
    # Use committed onsets only. Clip held notes to the preceding cut.
    ticks=sorted(t for t,u in keys if 0<=t<dur)
    groups=[]
    for t in ticks:
        if not groups or t-groups[-1]>.080:groups.append(t)
    return [min(7,len(ticks))/3,min(4,max(0,len(groups)-1))/2,
            min(.2,ticks[0])*7 if ticks else 0,groups[-1]/dur if groups else 0,
            min(4,sum(u>=dur-.028 for t,u in keys if t<dur))/2]
def collect():
    scores,takes,midi=trajectories.inputs()
    for r in takes:
        k=r['piece'];seq=scores[k];g=r['groups']
        raw=midi[k,r['player'],r['take']]
        idx={(m,t) for m,t,d in raw}
        anchors={(s['b'],p['t']) for s,p in zip(seq,g)}
        raw=[(a,a+d) for m,a,d in raw if (m,a) not in anchors]
        periods={}
        for i,s in enumerate(seq[:-1]):
            a,b=g[i]['t'],g[i+1]['t']
            if (s['b'],a) not in idx or (seq[i+1]['b'],b) not in idx or not .115<b-a<5 or s['do'] is None:continue
            periods[i]=(b-a)/s['d']
        center=float(np.median(list(periods.values())))
        clock=[];motions=[]
        for i,v in periods.items():
            if i-1 not in periods:clock=[];motions=[]
            z=max(-.23,min(.23,math.log(v/center)))
            x=trajectories.state(seq,i)
            yield k,row(x,clock,motions),z, rhythm.features(clock[-1] if clock else 0,x)
            a,b=g[i]['t'],g[i+1]['t']
            motions.append(describe([(t-a,u-a) for t,u in raw if a<=t<b or t<a<u],b-a))
            clock.append(z)
def fit():
    g,X,y,b=map(np.asarray,zip(*collect()))
    train=g<=3
    models=[rhythm.fit_ridge(X[train,:n],y[train],64.) for n in (16,24,X.shape[1])]
    report=dict(train_count=int(train.sum()),order=['prior player','score only','plus clock','plus earlier hand'],tests={},
      scope='One step, log period relative to each take median, clipped to 0.23. Prior windows are observed. Reset after missing anchors. Raw fit before tempering, cadence shaping and drift control.')
    for j in (4,5):
        a=g==j
        preds=[b[a]@rhythm._load()['pulse']]+[X[a,:len(m)]@m for m in models]
        report['tests'][j]=dict(n=int(a.sum()),rmse=[float(np.mean((q-y[a])**2)**.5) for q in preds])
    Path('models/tempo12.json').write_text(json.dumps([m.tolist() for m in models],indent=1))
    Path('results/tempo12.json').write_text(json.dumps(report,indent=1))
    print(report)
@lru_cache(None)
def weights():return json.loads(Path('models/tempo12.json').read_text())[-2:]

class Pulse:
    def __init__(self,e):
        self.e=e;self.clock=[];self.seen=[];self.balance=0.
    def advance(self,k,x,dv,kb,dev):
        if k:
            unit=kb.mpb/(960*1.e6);span=kb.stop-kb.start
            keys=[((n['a']-kb.start)*unit,(n['u']-kb.start)*unit) for n in kb.sounding+kb.notes[kb.first:] if n['hand']=='R' and n['u']>kb.start]
            self.seen.append(describe(keys,span*unit))
            # Hear the previous pulse, including the actual cadential lift.
            self.clock.append(max(-.23,min(.23,math.log(kb.mpb*self.e.bpm/6.e7))))
        context=row(x,self.clock,self.seen)
        pred=sum(sum(a*b for a,b in zip(context,m)) for m in weights())/2
        # Inertia of the previous realized window, tempered donor residual,
        # and repayment of local timing debt. Cadential holds are extra.
        raw=rhythm.pulse(dev,dv,x)
        shift=pred*.74+.38*raw-.19*self.balance
        if getattr(kb.right,'spacing',False):
            # A single phrase can absorb a larger share of the performed
            # residual. Preserve the tempo bounds and repay drift.
            shift=.56*pred+1.03*raw-.16*self.balance
            shift=min(.158,max(-.158,shift))
        else:shift=min(.116,max(-.116,shift))
        self.balance=.62*self.balance+self.e.score[k]['d']*(math.exp(shift)-1)
        return shift
if __name__=='__main__':fit()
