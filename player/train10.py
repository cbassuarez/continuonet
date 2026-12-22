"""Whole-ground policy gradients. Credit is assigned after hearing all ranks.
No policy ID, latent action labels or MIDI evaluation classifier in the reward.
"""
from pathlib import Path
import json, math
import numpy as np
import play,train9,poly10,reinforce

AXES=['reward','links','dialogue','development','recovery','diversity','density','attacks','gestures']
TRAIN=train9.TRAIN+reinforce.TRAIN[8:]+[
    reinforce.ground('Dm','D3:53 F3:6 G3:53 A2:54 A2:5#3 D3:53',65,1),
    reinforce.ground('A','A2:53*2 D3:53*2 E3:7*2 A2:53*2',94,8)]
DEV=reinforce.DEV
def utility(env,kb,y):
    # Judge only the three streams reconstructed from the played keys.
    cells=[x for x in kb.right.store if not x.get("joined")]
    rows=kb.right.log
    total=len(rows)
    notes=sum(n['hand']=='R' for n in kb.notes)
    count=len(cells)
    links=ans=develop=returning=crowded=0
    rests=set();vocab=set()
    for j,c in enumerate(cells):
        r=c['rank'];h=c['slot'];steps=c['steps'];vocab.add(steps)
        if h+1<total:
            start=rows[h+1]['voices'][r];u=rows[h]['voices'][r][-1]
            if start and abs(start[0][0]-u[0]) in (1,2) and start[0][1]-u[2]<=190:
                links+=1 if start[0][0] not in c['keys'] else .38
        if j>=2 and cells[j-2]['slot']>=h-1:crowded+=1
        seen=set()
        for i in range(j-1,-1,-1):
            other=cells[i];d=h-other['slot'];old=other['steps']
            if d==0:continue
            ratio=c['speed']/other['speed']
            if d<=3 and .66<ratio<1.52:
                if r!=other['rank'] and (r==2 or other['rank']==2) and steps[:3]==old[:3]:
                    if 'dialog' not in seen:ans+=.62+.38*(max(len(old),len(steps))>=4)
                    seen.add('dialog')
                if old!=steps and (steps[:3]==old[:3] or (len(steps)>3 and tuple(-x for x in old[:3])==steps[:3])):
                    if 'change' not in seen:develop+=1
                    seen.add('change')
            if c['local']==other['local'] and steps==old:
                if c['pass']-other['pass']>=3 and .70<ratio<1.45 and 'match' not in seen:
                    returning+=1 if len(steps)>3 else .35
                seen.add('match')
    def sat(n,rate):return 1-math.exp(-n/max(.85,total*rate))
    a,b,c,d=sat(links,.055),sat(ans,.036),sat(develop,.05),sat(returning,.026)
    div=len(vocab)/max(4,count**.76)
    density=len(set(u['slot'] for u in cells))/total
    attack=notes/sum(q.d for q in env.sl)
    penalty=1.1*max(0.,density-.47)+.62*crowded/total+.11*max(0.,attack-3.6)
    gestures=reinforce.effective(np.bincount(y,minlength=24))
    score=.20*a+.26*b+.22*c+.12*d+.11*min(div,1)+.09*min(gestures/9,1)-penalty
    return np.array([score,a,b,c,d,div,density,attack,gestures])
def rollout(e,seed,choice,w):
    trace=[]
    kb,y,_,_=play.run(e,seed,play.selected(),right='coupled',rh_options=dict(trace=trace,delta=w,choice=choice,articulate=False))
    return utility(e,kb,y),trace,len(kb.notes)
def evaluate(w):
    rows=[]
    for cfg in DEV:
        for seed in range(3121,3127):
            rows.append(rollout(play.Env(**cfg,seed=seed),seed,seed,w)[0])
    return np.mean(rows,0)
def fit(steps=80):
    rng=np.random.default_rng(476319)
    w=np.zeros(len(poly10.AXES));m=w.copy();v=w.copy();best=w.copy()
    initial=evaluate(w);top=initial[0];chosen=0
    history=[];episodes=passes=decisions=notes=0
    print('initial',initial.round(3),flush=True)
    for step in range(1,steps+1):
        g=np.zeros_like(w);rows=[];kl=[]
        for k in rng.choice(len(TRAIN),4,replace=False):
            seed=int(rng.integers(30001,79000))
            e=play.Env(**TRAIN[k],seed=seed)
            group=[];traces=[]
            for j in range(5):
                try:stats,trace,n=rollout(e,seed,seed+j*73,w)
                except Exception:
                    print('failed',step,k,seed,j,w.tolist(),flush=True)
                    raise
                rows.append(stats);group.append(stats[0]);traces.append(trace)
                episodes+=1;passes+=e.cycles;notes+=n;decisions+=len(trace)
            for value,trace in zip(group,traces):
                adv=value-(sum(group)-value)/4
                for X,a,p,q in trace:
                    log=np.log(p/q);dist=p@log
                    u=-adv*p-.008*p*(log-dist);u[a]+=adv
                    g+=u@X;kl.append(dist)
        g/=max(1,len(kl))
        m=.89*m+.11*g;v=.985*v+.015*g*g
        w+=.029*m/(1-.89**step)/(np.sqrt(v/(1-.985**step))+1.e-6)
        w=np.clip(w,-1.6,1.6)
        rec=dict(step=step,sample=np.mean(rows,0).tolist(),kl=float(np.mean(kl)))
        if step%10==0:
            dev=evaluate(w);rec.update(dev=dev.tolist(),delta=w.tolist())
            if dev[0]>top and dev[-1]>.94*initial[-1] and dev[-2]<1.20*initial[-2]:
                best=w.copy();top=dev[0];chosen=step
            print(step,dev.round(3),chosen,round(rec['kl'],4),episodes,flush=True)
        history.append(rec)
    Path('models/weave10.json').write_text(json.dumps(dict(axes=poly10.AXES,delta=best.tolist()),indent=1))
    poly10.policy.cache_clear()
    result=dict(axes=AXES,episodes=episodes,decisions=decisions,passes=passes,keys=notes,initial=initial.tolist(),
                selected=chosen,history=history,train=TRAIN,dev=DEV)
    Path('results/train10.json').write_text(json.dumps(result,indent=1))
if __name__=='__main__':fit()
