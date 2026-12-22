"""Matched whole-piece reinforcement over committed pitch and timing."""
import play,voice13,train12,inflect13,math,json,os
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from statistics import median
import numpy as np
TRAIN=train12.TRAIN
DEV=train12.DEV
NAMES=['utility','moving_steps','arrival','different_voice','framing','breadth','recall','rate_change',
       'crowding','attacks_per_quarter','spacing','continuity','old_score']
def judge(e,kb):
    old=train12.judge(e,kb)
    slots=kb.right.log
    count=len(slots);long=step=land=dialog=curve=back=texture=0
    gestures=Counter();last=[];history={};prev=None;contrasts=[];fit=[];recent=[]
    for j,(s,row) in enumerate(zip(e.sl,slots)):
        # Count directed steps in played rank order. The promoted landing
        # needs an actual attack, not a merely planned next chord.
        following=slots[j+1]['strikes'] if j+1<count else ([],[],[])
        for r,line in enumerate(row['strikes']):
            if len(line)<2:continue
            seq=list(line)
            next_note=following[r]
            join=False
            if next_note:
                m,t,u=line[-1];p,a,b=next_note[0]
                if (a-u<=145 and .07<(a-t)/960<.68 and
                       abs(p-m) in (1,2) and a-round(960*(s.t+s.d))<100):
                    seq.append(next_note[0]);join=True
            if len(seq)<3:continue
            pitches=tuple(x[0] for x in seq)
            gaps=[(q[1]-p[1])*row['seconds']/(960*s.d) for p,q in zip(seq,seq[1:])]
            if min(gaps)<.058:continue
            path=[0]
            for a,b in zip(pitches,pitches[1:]):
                path.append(path[-1]+int(math.copysign(1+int(abs(b-a)>2),b-a)))
            path=tuple(path);family=inflect13.label(path)
            gestures[family]+=1
            rolling=best=1;d=0
            for a,b in zip(seq,seq[1:]):
                m,t,u=a;p,x,_=b
                n=math.copysign(1,p-m)
                if abs(p-m) in (1,2) and .065<=(x-t)*row['seconds']/(960*s.d)<=.41 and x-u<=155:
                    rolling=rolling+1 if n==d else 2;d=n;best=max(best,rolling)
                else:rolling=1;d=0
            if best>=3:step+=1
            if best>=4:
                long+=1
                if best<len(seq):curve+=1
            if join and rolling>=3:land+=1+.38*(rolling>=4)+.22*(r<2)
            core=[x for x in gaps if x<.31]
            if len(core)>=2:
                rate=median(core)
                fit.append(min(1.,abs(math.log(rate/(.124 if 'shake' in family else .164)))))
                if len(core)>=3:
                    stretch=math.log(max(core)/min(core))
                    contrasts.append(math.exp(-3.*abs(stretch-.405)))
                if prev and j-prev[0]<=2:
                    if r!=prev[1] and abs(math.log(rate/prev[2]))<.22:dialog+=1
                    texture+=max(0.,abs(math.log(rate/prev[2]))-.66)
                prev=j,r,rate
            place=history.setdefault(s.local,[])
            if any(f==family and w!=pitches and s.cycle-z>=2 for f,w,z in place[-6:]):back+=1
            place.append((family,pitches,s.cycle))
    sat=lambda n,b:1.-math.exp(-n/max(.65,count*b))
    total=sum(gestures.values())
    spread=min(1.,len(gestures)/max(2.5,total**.65))
    var=float(np.mean(contrasts)) if contrasts else .42
    pace=1.-float(np.mean(fit)) if fit else .55
    over=old[8]+texture/max(total,1)
    ratio=old[9]
    terms=[sat(step,.16),sat(land,.061),sat(dialog,.065),sat(curve,.048),
           spread,sat(back,.039),var,over,ratio,pace,sat(long,.050),old[0]]
    utility=np.dot(terms,[.064,.17,.087,.068,.14,.059,.064,-.24,0.,.08,.115,.27])
    utility-=.38*max(0.,ratio-2.60)
    # An increase in note count does not by itself improve either target.
    useful=gestures['turn']+gestures['inverse_turn']+gestures['shake_exit']
    utility+=.142*old[4]+.156*sat(useful,.055)+.19*(old[-2]-.33)+.16*(old[-1]-.25)
    if e.cycles==1:utility-=.48*max(0.,ratio-2.69)
    return np.array([utility,*terms])

def episode(args):
    cfg,seed,w,n=args;e=play.Env(**cfg,seed=seed)
    rows=[];traces=[];keys=0
    for j in range(n):
        trace=[]
        opts=dict(tune=w,trace13=trace,draw13=seed+j*2027)
        kb=play.run(e,seed,play.selected(),right='inflected',rh_options=opts)[0]
        rows.append(judge(e,kb));traces.append(trace);keys+=len(kb.notes)
    rows=np.array(rows);grad=w*0;kl=[]
    if n>1:
        for v,trace in zip(rows,traces):
            a=(v[0]-rows[:,0].mean())*n/(n-1)
            for x,j,p,q in trace:
                log=np.log(p.clip(1e-60,None)/q.clip(1e-60,None))
                cost=p@log;delta=-p*(a+.005*(log-cost));delta[j]+=a
                grad+=delta@x;kl.append(cost)
    return rows,grad,len(kl),float(sum(kl)),keys,n*e.cycles

def evaluate(pool,w):
    return np.mean([r[0][0] for r in pool.map(episode,[(cfg,seed,w,1) for cfg in DEV for seed in range(7823,7830)])],axis=0)

def train(pool,steps=60):
    w=np.zeros(len(voice13.AXES));v=w.copy();m=w.copy()
    rng=np.random.default_rng(9121677)
    initial=evaluate(pool,w);top=initial[0];chosen=0;best=w.copy()
    loops=notes=count=0;records=[]
    print('Initial',initial.round(3),flush=True)
    for step in range(1,steps+1):
        args=[(TRAIN[j],int(rng.integers(81000,118000)),w,5)for j in rng.choice(len(TRAIN),4,replace=False)]
        y,G,t,kl,k,p=zip(*pool.map(episode,args))
        g=np.sum(G,axis=0)/max(1,sum(t))
        v=.985*v+.015*g*g;m=.89*m+.11*g
        w+=.035*m/(1-.89**step)/(np.sqrt(v/(1-.985**step))+1.e-6)
        w=np.clip(w,-1.1,1.1)
        rec=dict(round=step,means=np.vstack(y).mean(0).tolist(),distance=sum(kl)/max(1,sum(t)))
        loops+=sum(p);notes+=sum(k);count+=sum(t)
        if step%10==0:
            dev=evaluate(pool,w)
            if dev[0]>top and dev[9]<=1.06*initial[9] and dev[8]<=1.18*initial[8]:
                best=w.copy();chosen=step;top=dev[0]
            rec.update(dev=dev.tolist(),weights=w.tolist())
            print(step,chosen,dev.round(3),count,flush=True)
        records.append(rec)
    policy=dict(axes=voice13.AXES,weights=best.tolist(),selected=chosen)
    report=dict(training=TRAIN,dev=DEV,episodes=steps*20,passes=loops,keys=notes,choices=count,axes=NAMES,
                initial=initial.tolist(),history=records,policy=policy)
    Path('models/policy13.json').write_text(json.dumps(policy,indent=1))
    Path('results/train13.json').write_text(json.dumps(report,indent=1))
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=int(os.environ.get('WORKERS',4))) as pool:train(pool)
