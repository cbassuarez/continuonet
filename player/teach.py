"""Train the archive decisions on complete realized performances.
The credit assignment never reads which source or operation was chosen.
"""
import json,math,time
from pathlib import Path
from collections import defaultdict
import numpy as np
import play,memory8 as mm,reinforce
from functools import lru_cache

def features(seq):
    # Count meaningful contour recurrence, transformed motion and long rests
    # of a motif from the emitted skyline, without source IDs or intent.
    active=kept=develop=gone=returns=total=late=release=possible=0
    density=[];range_motion=[];span=[];uniqueness=set()
    for j,group in enumerate(seq):
        density.append(sum(len(c.notes) for c in group))
        for k,x in enumerate(group):
            active+=x.usable;total+=1
            if x.usable:
                span.append(x.stats[1])
                uniqueness.add((x.steps,x.rhythm))
            if not j:continue
            p=seq[j-1][k]
            if p.pitches and x.pitches:range_motion.append(abs(x.pitches[0]-p.pitches[0]))
            if p.usable:
                possible+=1
                a,b,c,d=mm.likeness(p,x)
                if (.66*b+.34*a)>=.70 and d>=.77:kept+=1
                elif x.usable and (d>.76 or b>.65 or c>.75):develop+=1
                else:gone+=1
                release+=not x.usable
            if j<3:continue
            late+=1
            if not x.usable:continue
            # A recurring rhythm alone is insufficient. Permit transposition,
            # step changes and change in the placement of weak notes.
            for i in range(j-1,-1,-1):
                a,b,c,d=mm.likeness(seq[i][k],x)
                if .36*a+.42*b+.22*d>=.70:
                    if j-i>=3:returns+=1
                    break
    rate=np.asarray(density)/max(1,len(seq[0]))
    return np.array([active/total,kept/max(1,possible),develop/max(1,possible),
              release/max(1,possible),returns/max(1,late),len(uniqueness)/max(1,active),
              sum(span)/max(1,active),np.mean(abs(np.diff(rate)))/max(.1,rate.mean())])

AXES=['moving','keep','develop','release','return','distinct','span','contrast']
def references():
    data=defaultdict(list)
    for g,w,series in mm.data():
        if g=='couperin3':series=mm.refrain_context()
        data[g].append(features(series))
    per={g:np.mean(v,axis=0) for g,v in data.items()}
    v=np.stack(list(per.values()))
    target=v.mean(0)
    scale=np.maximum(np.std(v,axis=0),[.16,.10,.12,.15,.045,.12,.12,.15])
    print(AXES,flush=True)
    for g,r in per.items():print(g,r.round(3),flush=True)
    print('target',target.round(3),flush=True)
    return dict(axes=AXES,reference={g:x.tolist() for g,x in per.items()},target=target.tolist(),scale=scale.tolist())

def thread(seq):
    """Evidence for the life of an idea, independent of its requested label.
    Require an identifiable line, and give extra credit for an earlier
    variant of that line that came and went. Saturate after a few such links.
    """
    carry=answer=remote=bridge=0
    slots=sum(map(len,seq))
    for col in zip(*seq):
        live=set()
        for j,x in enumerate(col):
            if len(x.notes)<4 or not x.usable:continue
            for i in range(j-1,-1,-1):
                t=col[i]
                if not t.usable or len(t.notes)<4:continue
                a,b,c,d=mm.likeness(t,x)
                affinity=.29*a+.38*b+.33*d
                if j-i==1:
                    if affinity>=.79:carry+=1;live.add(j)
                    elif d>.53 and (.36<b<.96 or c>.74):answer+=1;live.add(j)
                if affinity>=.73:
                    if j-i>=3:
                        remote+=1
                        if i in live or i+1 in live:bridge+=1
                    break
    gains=np.minimum(1.,np.array([carry,answer,remote,bridge])/np.maximum(1.,slots*np.array([.045,.065,.047,.015])))
    return float(gains@np.array([.25,.24,.33,.18]))

def score(env,kb,y,ref):
    z=features(kb.memory.history)
    error=(z-ref['target'])/ref['scale']
    # The reward peaks at a rate observed in scores. A loop or a return
    # at every opportunity reduces it again. Measure the output only.
    importance=np.array([1.3,1.3,1.15,1.05,2.,1.,.5,.65])
    fidelity=float(np.average(1/(1+error*error),weights=importance))
    old=reinforce.reward(env,kb,y)[0]
    life=thread(kb.memory.history)
    return np.r_[.39*fidelity+.26*old+.35*life,fidelity,old,z,life,reinforce.effective(np.bincount(y,minlength=24))]

def episode(env,seed,ref,adjustment,trace=None,mode='full'):
    kb,y,*_=play.run(env,seed,play.selected(),memory=mode,adjustment=adjustment,memory_trace=trace)
    return score(env,kb,y,ref)

def audit(sets,seeds,ref,residual,mode='full'):
    rows=[]
    for key,c in sets.items():
        for seed in seeds:
            env=play.Env(**dict(c,seed=seed))
            rows.append(dict(prompt=key,seed=seed,values=episode(env,seed,ref,residual,mode=mode).tolist()))
    return dict(mean=np.mean([r['values'] for r in rows],axis=0).tolist(),rows=rows)

def train(steps=48):
    ref=references()
    sets={str(i):c for i,c in enumerate(reinforce.DEV)}
    sets.update({'duple':reinforce.ground('E','E3:53*3 B2:7*3',87,16),
                  'descending':reinforce.ground('Dm','D3:53*3 C3:6*3 Bb2:53*3 A2:5#3*3',84,11)})
    seeds=range(201,211)
    weights=np.zeros_like(mm.weights())
    m=weights.copy();v=weights.copy();best=weights.copy()
    start=time.time();rng=np.random.default_rng(806)
    before=audit(sets,seeds,ref,weights)
    champion=before['mean'][0];chosen=0
    print('baseline',np.round(before['mean'],3),flush=True)
    history=[];examples=bars=passes=notes=0
    for step in range(1,steps+1):
        g=np.zeros_like(weights)
        kl=[];rewards=[];n=0
        for i in rng.choice(8,4,replace=False):
            env=play.Env(**reinforce.TRAIN[i],seed=int(rng.integers(730000,799999)))
            # Common random numbers in the underlying keyboard policy.
            # Only the archive choice draws are resampled across siblings.
            seed=int(rng.integers(2000000,3000000))
            traces=[];rs=[]
            for j in range(6):
                trace=[]
                kb,y,*_=play.run(env,seed,play.selected(),memory='full',adjustment=weights,
                                   memory_trace=trace,choice_seed=seed+179*j)
                r=score(env,kb,y,ref);rs.append(r[0]+.13*math.log(r[-1]));traces.append(trace)
                rewards.append(r);examples+=1;bars+=len(trace);passes+=env.cycles;notes+=len(kb.notes)
            for value,trace in zip(rs,traces):
                advantage=value-(sum(rs)-value)/(len(rs)-1)
                for (x,o,s,b),a,p,q in trace:
                    ratio=np.log(p/q);cost=p@ratio
                    u=-advantage*p-.042*p*(ratio-cost)
                    u[a]+=advantage
                    np.add.at(g,o,x*u[:,None]);n+=1;kl.append(cost)
        g/=n
        m=.9*m+.1*g;v=.999*v+.001*g*g
        weights+=.010*m/(1-.9**step)/(np.sqrt(v/(1-.999**step))+1e-7)
        run=dict(step=step,sampled=np.mean(rewards,0).tolist(),mean_KL=float(np.mean(kl)))
        if step%6==0:
            dev=audit(sets,seeds,ref,weights)
            row=dev['mean'];run['development']=row
            if row[0]>champion and row[-1]>=.985*before['mean'][-1] and row[2]>=.95*before['mean'][2]:
                champion=row[0];best=weights.copy();chosen=step
            print(step,'dev',np.round(row,3),chosen,'seconds',round(time.time()-start),flush=True)
        history.append(run)
    # If regularization did not leave enough diversity, evaluate a
    # conservative interpolation with the imitation policy on development only.
    if chosen==0:
        for mix in (.50,.25,.125):
            row=audit(sets,seeds,ref,weights*mix)['mean']
            history.append(dict(step=steps,weight=mix,development=row))
            if row[0]>champion and row[-1]>=.985*before['mean'][-1] and row[2]>=.95*before['mean'][2]:
                champion=row[0];best=weights.copy()*mix;chosen=str(steps)+' x '+str(mix)
    np.savez('models/variation.npz',adjustment=best)
    result=dict(reference=ref,axes=['return_total','soprano','v7',*AXES,'thread','effective'],initial=before,
       history=history,selected=chosen,episodes=examples,passes=passes,bars=bars,notes=notes)
    Path('results/training8.json').write_text(json.dumps(result,indent=1))
    return result

if __name__=='__main__':train()
