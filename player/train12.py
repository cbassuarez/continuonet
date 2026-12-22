"""Five complete matched performances per prompt. Score after the last lift.
The optimizer reads actual key intervals, never the independent MIDI audit.
"""
from collections import Counter,defaultdict
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import math,json,os
import numpy as np
import play,voice12,train11
TRAIN=train11.TRAIN
DEV=train11.DEV
AXES=['utility','crossings','answers','altered_answers','return','halving',
      'continuity','vocabulary','dense','attacks_per_quarter','inner','pass_variation','answer_rate','return_rate']
def judge(e,kb):
    slots=kb.right.log
    N=len(slots)
    attacks=sum(n['hand']=='R' for n in kb.notes)
    opportunities=possible=matched_returns=0
    current=0;links=echo=change=revive=double=inner=0
    onset=[];positions=defaultdict(list)
    inventory=Counter();dense=0
    duration=sum(s.d for s in e.sl)
    bpm=[]
    for i,(s,row) in enumerate(zip(e.sl,slots)):
        t=round(s.t*960);width=round(s.d*960)
        ticks=[(x,m) for line in row['voices'] for m,x,u in line if x>t+77]
        onset.append([n[1] for n in row['heard_beats']])
        simultaneous=sum(y-x<59 for x,y in zip(sorted(x for x,m in ticks),sorted(x for x,m in ticks)[1:]))
        dense+=max(0,len(ticks)-s.d*3.4)*.43+simultaneous*.36
        for r,line in enumerate(row['strikes']):
            if not line:continue
            following=slots[i+1]['strikes'][r] if i+1<N else []
            joined=line[:]
            if following:
                a,x,u=line[-1];b,y,v=following[0]
                if y-u<=165 and 0<abs(a-b)<=2 and y-x<690:
                    joined.append(following[0])
                    if len(line)>=2 and len({k[0] for k in joined})>=3:
                        links+=1;inner+=r<2
            if len(joined)<3:continue
            current+=1
            # Keep one musical utterance per rank and segment, starting
            # at the first change of direction or first passing motion.
            pitches=tuple(a for a,x,u in joined)
            gaps=[b[1]-a[1] for a,b in zip(joined,joined[1:])]
            if min(gaps)<65 or max(gaps[:2])>1080:continue
            if not any(1<=abs(x-y)<=2 for x,y in zip(pitches,pitches[1:])):continue
            if len(set(pitches))<3:continue
            sign=voice12.contour(pitches[:3])
            scale=sum(gaps[:2]);ratio=gaps[0]/scale
            inventory[round(2*math.log2(scale/480)),round(6*ratio)]+=1
            responded=changed=earlier=fast=False
            target=joined[0][1]
            can=again=match=False
            for k,old,q,b,v,j in positions['recent'][::-1]:
                if i-k>3:break
                if i==k or target-j>2800:continue
                if j+b>target+30:continue
                can=True
                if abs(math.log(scale/b))<.205 and abs(ratio-v)<.085:
                    responded=True;changed|=(r!=q or pitches[:3]!=old[:3])
            for k,old,q,b,v,j in positions[s.local]:
                if k>=i or abs(target-t-(j-round(e.sl[k].t*960)))>145:continue
                again=True
                if voice12.contour(old[:3])!=sign:continue
                if abs(ratio-v)>.086:continue
                if abs(math.log(2*scale/b))<.21:fast=True
                if abs(math.log(scale/b))<.205:
                    match=True
                    if s.cycle-e.sl[k].cycle>=2:earlier=True
            opportunities+=can;possible+=again;matched_returns+=match
            echo+=responded;change+=changed;revive+=earlier;double+=fast
            item=(i,pitches,r,scale,ratio,target)
            positions[s.local].append(item);positions['recent'].append(item)
    beat=[p for seq in onset for p in seq]
    active=[k for k in beat if k not in ('rest','single','offbeat')]
    straight=sum(x==y and x in ('four','split','triple','even','late','early')
                 for x,y in zip(beat,beat[1:]))
    vocab=min(1.,len(inventory)/max(3.,sum(inventory.values())**.68))
    patterns=defaultdict(list)
    for s,seq in zip(e.sl,onset):patterns[s.cycle].extend(seq)
    rates=[sum(k in ('four','triple','split','rapid') for k in q)/max(1,len(q)) for q in patterns.values()]
    variation=min(1.,float(np.std(rates))/.19) if len(rates)>1 else 0.
    def sat(n,r):return 1-math.exp(-n/max(.78,N*r))
    parts=[sat(links,.135),sat(echo,.065),sat(change,.055),sat(revive,.047),
           sat(double,.018),sat(straight,.145),vocab,dense/N,attacks/duration,sat(inner,.070),variation]
    score=np.dot(parts,[.155,.095,.155,.093,.083,.084,.125,-.185,0,.12,.09])
    score-=.32*max(0,attacks/duration-3.35)+.05*max(0,len(active)/max(1,len(beat))-.78)
    # Shrink short sequences toward a neutral prior. Reward conditional
    # uptake so that manufacturing more candidates is not enough.
    rate=(echo+1)/(opportunities+3)
    retained=(matched_returns+1)/(possible+4)
    score+=.38*(rate-1/3)+.22*(retained-.25)
    return np.array([score,*parts,rate,retained])

def rollout(e,seed,draw,w):
    trace=[]
    kb,y,*_=play.run(e,seed,play.selected(),right='division',rh_options=dict(params=w,spacing=False,draw12=draw,decisions=trace))
    return judge(e,kb),trace,len(kb.notes)

def episode(args):
    cfg,seed,w,n=args;e=play.Env(**cfg,seed=seed)
    runs=[rollout(e,seed,seed+j*109,w) for j in range(n)]
    rows=np.array([r for r,t,k in runs])
    grad=np.zeros_like(w);kl=[];total=0
    if n>1:
        for value,t,notes in runs:
            adv=(value[0]-rows[:,0].mean())*n/(n-1)
            total+=notes
            for X,a,p,q in t:
                log=np.log(p/q);dist=p@log
                u=-adv*p-.007*p*(log-dist);u[a]+=adv
                grad+=u@X;kl.append(dist)
    return rows,grad,len(kl),sum(kl),total,n*e.cycles

def evaluate(pool,w):
    return np.mean([res[0][0] for res in pool.map(episode,
        [(cfg,seed,w,1) for cfg in DEV for seed in range(19400,19406)])],axis=0)

def fit(pool,steps=60):
    rng=np.random.default_rng(650139)
    w=np.zeros(len(voice12.AXES));m=w.copy();v=w.copy();best=w.copy()
    initial=evaluate(pool,w);top=initial[0];chosen=0
    history=[];episodes=passes=decisions=notes=0
    print('initial',initial.round(3),flush=True)
    for step in range(1,steps+1):
        batch=[(TRAIN[k],int(rng.integers(31001,77130)),w,5) for k in rng.choice(len(TRAIN),4,replace=False)]
        rows,g,counts,kl,attacks,loops=zip(*pool.map(episode,batch))
        episodes+=20;passes+=sum(loops);notes+=sum(attacks);decisions+=sum(counts)
        g=np.sum(g,axis=0)/max(1,sum(counts))
        m=.89*m+.11*g;v=.985*v+.015*g*g
        w+=.031*m/(1-.89**step)/(np.sqrt(v/(1-.985**step))+1.e-6)
        w=np.clip(w,-1.20,1.20)
        rec=dict(step=step,sample=np.vstack(rows).mean(0).tolist(),kl=float(sum(kl)/max(1,sum(counts))))
        if step%10==0:
            dev=evaluate(pool,w);rec.update(dev=dev.tolist(),delta=w.tolist())
            if dev[0]>top and dev[9]<1.105*initial[9] and dev[8]<=1.14*initial[8]:
                best=w.copy();top=dev[0];chosen=step
            print(step,dev.round(3),chosen,round(rec['kl'],4),episodes,flush=True)
        history.append(rec)
    model=dict(axes=voice12.AXES,weights=best.tolist(),selected=chosen)
    report=dict(training=TRAIN,dev=DEV,episodes=episodes,passes=passes,decisions=decisions,keys=notes,
            axes=AXES,initial=initial.tolist(),history=history,model=model)
    Path('models/policy12.json').write_text(json.dumps(model,indent=1))
    Path('results/train12.json').write_text(json.dumps(report,indent=1))
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=int(os.environ.get('WORKERS','4'))) as workers:fit(workers)
