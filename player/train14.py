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
import voice14,train13
NAMES+=['alternating_resolved','held_after','departure','return_motion','transformed_recall','saturation']
def judge(e,kb):
    # Global reward evaluated after playing the final chord. These are
    # compositional preferences. These labels are never taken from a plan.
    base=train13.judge(e,kb)
    memory={};chain=stop=departure=turn=echo=excess=0;recent=[]
    for i,(s,row) in enumerate(zip(e.sl,kb.right.log)):
        for rank,line in enumerate(row['strikes']):
            if len(line)<3:continue
            m=[q[0] for q in line]
            if m[0]!=m[2] or abs(m[0]-m[1]) not in (1,2):continue
            j=3
            while j<len(m) and m[j]==m[j-2]:j+=1
            if m[j-1]%12 not in s.pcs:continue
            chain+=1
            if j>=4 and recent and i-recent[-1]<=1:excess+=1
            if j>=4:recent.append(i)
            tail=list(m[j-2:])
            # Rank tracking can assign the last key of a descent to the
            # vacated inner part. Count it only when both the lift and the
            # actual new attack are present in the committed strikes.
            if len(tail)==3 and 'handoff' in row:
                h=row['handoff']
                if (h['landing']>line[-1][1] and
                    any(q==h['key'] and b==h['release'] for part in row['strikes'] for q,a,b in part) and
                    any(q==h['key'] and a==h['landing'] for part in row['strikes'] for q,a,b in part)):
                    tail.append(h['key'])
            if i+1<len(e.sl) and len(tail)==3:
                nxt=kb.right.log[i+1]['strikes'][rank]
                if nxt and nxt[0][1]-line[-1][2]<=85:tail.append(nxt[0][0])
            if len(tail)==2:
                shape=0
                if line[-1][2]-line[-1][1]>.23*960*s.d:
                    stop+=1.+.26*bool(getattr(s,'approach',None))
            elif len(tail)>=4 and all(1<=abs(p-q)<=2 for p,q in zip(tail,tail[1:])):
                dif=np.diff(tail)
                if np.all(dif>0) or np.all(dif<0):
                    shape=1;departure+=1.+.30*(i+1<len(e.sl) and (e.sl[i+1].b-s.b)*dif[0]<0)
                elif tail[1]==tail[3] and dif[0]*dif[1]>0:
                    shape=2;turn+=1
                else:continue
            else:continue
            past=memory.setdefault(s.local,[])
            if any(a==shape and (b!=rank or c!=m) and s.cycle-z>=2 for a,b,c,z in past[-6:]):echo+=1
            if past and (shape,rank,m,s.cycle-1)==past[-1]:excess+=1
            past.append((shape,rank,m,s.cycle))
    N=len(e.sl)
    sat=lambda k,f:1-math.exp(-k/max(.85,N*f))
    extra=[chain,stop,departure,turn,echo,excess]
    base[0]+=.085*sat(stop,.082)+.16*sat(departure,.038)+.107*sat(turn,.045)+.093*sat(echo,.052)
    base[0]-=.132*sat(excess,.063)+.41*max(0,chain/N-.30)
    return np.r_[base,extra]
def episode(args):
    cfg,seed,w,n=args;e=play.Env(**cfg,seed=seed)
    rows=[];traces=[];keys=0;control=None
    for j in range(n):
        trace=[]
        opts=dict(w14=w,trace14=trace,choice14=seed+j*2027,school=('couperin','continuo','diruta','santamaria')[seed%4])
        kb=play.run(e,seed,play.selected(),right='practice',rh_options=opts)[0]
        rows.append(judge(e,kb));traces.append(trace);keys+=len(kb.notes)
        if n>1 and control is None:
            legal=[(i,r['fork']) for i,r in enumerate(kb.right.log)
                if 'fork' in r and len(r['fork']['names'])>=2]
            if not legal:continue
            pool=[x for x in legal if len(x[1]['names'])==3] or legal
            i,f=pool[int(np.random.default_rng([seed,14,j]).integers(len(pool)))]
            control=(i,f,opts,trace[kb.right.trace_ids[i]],rows[-1][0])
    rows=np.array(rows);grad=w*0;kl=[];alternatives=0;arms=0
    if n>1:
        for v,trace in zip(rows,traces):
            a=(v[0]-rows[:,0].mean())*n/(n-1)
            for x,j,p,q in trace:
                log=np.log(p.clip(1e-60,None)/q.clip(1e-60,None))
                cost=p@log;delta=-p*(a+.005*(log-cost));delta[j]+=a
                grad+=delta@x;kl.append(cost)
    # Conditional policy gradient. At one actual decision replay all other
    # endings through the final release, with the same exogenous draws.
    # The prefix, the gate and the selected rank get no counterfactual
    # credit. The earlier stochastic gradient still covers them.
    if control:
        i,f,opts,(x,k,p,q),value=control
        returns=[]
        for ix,name in enumerate(f['names']):
            if k==ix:returns.append(value);continue
            altered=dict(opts,overrides=[(i,name)],trace14=None)
            alt=play.run(e,seed,play.selected(),right='practice',rh_options=altered)[0]
            keys+=len(alt.notes);alternatives+=1
            returns.append(judge(e,alt)[0])
        arms=len(returns)
        grad+=3.0*(p*(returns-p@returns))@x
    return rows,grad,len(kl),float(sum(kl)),keys,(n+alternatives)*e.cycles,alternatives,arms

def evaluate(pool,w):
    return np.mean([r[0][0] for r in pool.map(episode,[(cfg,seed,w,1) for cfg in DEV for seed in range(7823,7830)])],axis=0)

def train(pool,steps=60):
    w=np.zeros(len(voice14.AXES));v=w.copy();m=w.copy()
    rng=np.random.default_rng(1412097)
    initial=evaluate(pool,w);top=initial[0];chosen=0;best=w.copy()
    loops=notes=count=forks=full=extra=0;records=[]
    print('Initial',initial.round(3),flush=True)
    for step in range(1,steps+1):
        args=[(TRAIN[j],int(rng.integers(81000,118000)),w,5)for j in rng.choice(len(TRAIN),4,replace=False)]
        y,G,t,kl,k,p,a,b=zip(*pool.map(episode,args))
        g=np.sum(G,axis=0)/max(1,sum(t))
        v=.985*v+.015*g*g;m=.89*m+.11*g
        w+=.035*m/(1-.89**step)/(np.sqrt(v/(1-.985**step))+1.e-6)
        w=np.clip(w,-1.1,1.1)
        rec=dict(round=step,means=np.vstack(y).mean(0).tolist(),distance=sum(kl)/max(1,sum(t)))
        loops+=sum(p);notes+=sum(k);count+=sum(t)
        extra+=sum(a);forks+=sum(j>0 for j in b);full+=sum(j==3 for j in b)
        if step%10==0:
            dev=evaluate(pool,w)
            if dev[0]>top and dev[9]<=1.06*initial[9] and dev[8]<=1.18*initial[8]:
                best=w.copy();chosen=step;top=dev[0]
            rec.update(dev=dev.tolist(),weights=w.tolist())
            print(step,chosen,dev.round(3),count,flush=True)
        records.append(rec)
    policy=dict(axes=voice14.AXES,weights=best.tolist(),selected=chosen)
    report=dict(training=TRAIN,dev=DEV,episodes=steps*20+extra,alternative_episodes=extra,forks=forks,three_way=full,passes=loops,keys=notes,choices=count,axes=NAMES,
                initial=initial.tolist(),history=records,policy=policy)
    Path('models/policy14.json').write_text(json.dumps(policy,indent=1))
    Path('results/train14.json').write_text(json.dumps(report,indent=1))
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=int(os.environ.get('WORKERS',4))) as pool:train(pool)
