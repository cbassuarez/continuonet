"""Whole-piece group-relative policy gradients using post-execution notes."""
import json,math,time
from pathlib import Path
import numpy as np
import play,reinforce,choice9,teach,memory8 as mm
from reinforce import ground
TRAIN=reinforce.TRAIN[:8]+[
    ground('F','F3:53*3 C3:7*3',101,12),
    ground('Am','A2:53*3 F2:53*3 D3:53*2 E3:54*2 E3:5#3*2 A2:53*3',94,9),
    ground('D','D3:53*3 G2:53*3 A2:4-3*3 D3:53*3',82,11),
    ground('Gm','G2:53*3 F2:6*3 Eb3:6*3 D3:5#3*3',85,13)]
DEV=reinforce.DEV+[
    ground('E','E3:53*3 B2:7*3',87,16),
    ground('Dm','D3:53*3 C3:6*3 Bb2:53*3 A2:5#3*3',84,11)]
AXES=['reward','reference','related','developed','return','revised_return','small_vocab','motion','gesture_count']
def music(seq):
    # All measures are computed on post-projection cells. Credit variant
    # families and continued ideas separately from exact repeats.
    active=same=alter=revive=revised=small=total=0
    for col in zip(*seq):
        edits=set()
        for j,y in enumerate(col):
            total+=1
            if not y.usable:continue
            active+=1
            if len(y.notes)>=4 and len(set(y.pitches))<3:small+=1
            if len(y.notes)<4:continue
            for i in range(j-1,-1,-1):
                x=col[i]
                if not x.usable or len(x.notes)<4:continue
                a,c,m,r=mm.likeness(x,y)
                similarity=.34*a+.32*c+.34*r
                if i==j-1:
                    if similarity>.74:same+=1
                    if (x.steps!=y.steps and len(set(y.pitches))>=3 and
                        ((x.steps[:2]==y.steps[:2] and r>.58) or
                         (c>.62 and .30<a<.93) or (r>.86 and .36<c<.81))):
                        alter+=1;edits.add(j)
                if similarity>.74:
                    if j-i>=3:
                        revive+=1
                        revised+=int(i in edits)
                    break
    return [1-math.exp(-x/max(1,total*goal)) for x,goal in zip((same,alter,revive,revised),(.058,.043,.060,.018))]+[small/max(1,active),active/total]
def score(env,kb,y,ref):
    a,b,c,d,e,f=music(kb.memory.history)
    v=teach.score(env,kb,y,ref)
    value=.35*v[0]+.13*a+.19*b+.09*c+.12*d-.11*e+.12*min(1.,f/.73)
    return np.array([value,v[0],a,b,c,d,e,f,v[-1]])
def evaluate(w,ref):
    rows=[]
    for c in DEV:
        for seed in range(641,647):
            env=play.Env(**c,seed=seed)
            kb,y,*_=play.run(env,seed,play.selected(),memory="live",adjustment=w)
            rows.append(score(env,kb,y,ref))
    return np.mean(rows,0)
def fit(steps=80):
    rng=np.random.default_rng(519)
    ref=teach.references()
    w=np.zeros_like(choice9.weights()['live'])
    champion=w.copy();m=w.copy();v=w.copy()
    initial=evaluate(w,ref)
    best=initial[0];chosen=0
    print('start',initial.round(4),flush=True)
    history=[];episodes=passes=decisions=notes=0
    for step in range(1,steps+1):
        g=w*0;rows=[];kl=[];n=0
        for k in rng.choice(len(TRAIN),4,replace=False):
            seed=int(rng.integers(170000,290000))
            env=play.Env(**TRAIN[k],seed=seed)
            group=[];traces=[]
            for j in range(6):
                trace=[]
                kb,y,*_=play.run(env,seed,play.selected(),memory="live",adjustment=w,memory_trace=trace,choice_seed=seed+j*193)
                r=score(env,kb,y,ref)
                rows.append(r);group.append(r[0]+.12*math.log(r[-1]));traces.append(trace)
                episodes+=1;passes+=env.cycles;notes+=len(kb.notes);decisions+=len(trace)
            for val,trace in zip(group,traces):
                advantage=val-(sum(group)-val)/5
                for (x,o,s,b),a,p,q in trace:
                    log=np.log(p/q);cost=p@log
                    u=-advantage*p-.030*p*(log-cost)
                    u[a]+=advantage
                    np.add.at(g,o,x*u[:,None]);n+=1;kl.append(cost)
        g/=n
        m=.9*m+.1*g;v=.999*v+.001*g**2
        w+=.009*m/(1-.9**step)/(np.sqrt(v/(1-.999**step))+1e-7)
        run=dict(step=step,sampled=np.mean(rows,0).tolist(),kl=float(np.mean(kl)))
        if not step%10:
            check=evaluate(w,ref)
            run['development']=check.tolist()
            if check[0]>best and check[-1]>=.96*initial[-1] and check[-2]>=.92*initial[-2]:
                champion=w.copy();best=check[0];chosen=step
            print(step,check.round(4),chosen,flush=True)
        history.append(run)
    if chosen==0:
        for mix in (.6,.4,.25,.125):
            check=evaluate(w*mix,ref)
            history.append(dict(step=steps,weight=mix,development=check.tolist()))
            if check[0]>best and check[-1]>=.96*initial[-1] and check[-2]>=.92*initial[-2]:
                champion=w*mix;best=check[0];chosen=f'{step} x {mix}'
            print(mix,check.round(4),chosen,flush=True)
    np.savez('models/update9.npz',delta=champion)
    choice9.residual.cache_clear()
    result=dict(axes=AXES,episodes=episodes,passes=passes,keys=notes,decisions=decisions,
        reference=ref,initial=initial.tolist(),history=history,selected=chosen)
    Path('results/train9.json').write_text(json.dumps(result,indent=1))
if __name__=='__main__':fit()
