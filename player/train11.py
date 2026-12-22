"""End-of-performance policy gradients with matched seed groups.
All musical rewards are computed from post-action keys. No test work in
the optimizer or in the checkpoint search. The utility is an explicit
engineering preference, not a listener rating or probability of human play.
"""
from pathlib import Path
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
import json,math,os
import numpy as np
import poly10,play,train10,voice11,ornament11 as agr

TRAIN=train10.TRAIN
DEV=train10.DEV
AXES=['utility','thread','exchange','development','reprise','coordination',
      'pace_fit','variation','rate','right_per_quarter','motion','vocabulary']
@lru_cache(None)
def donors():
    # Compare local rate and fractional extent to measured examples of
    # the same broad technique, allowing for the instrument action floor.
    d=agr.model()['donors']
    return {k:np.array([describe(row['gaps'],row['window']) for row in rows]) for k,rows in d.items()}

def describe(gaps,d):
    mid=np.median(gaps[1:] or gaps)
    active=[min(g,mid*1.55) for g in gaps]
    return [math.log(max(.08,mid)),sum(active)/d,
            math.log(max(.05,active[-1])/max(.05,active[0]))]

def judge(env,kb,y):
    v=train10.utility(env,kb,y)
    rows=kb.right.log
    mix=[];timing=[];pulse=[];shapes=set();motion=0;over=0
    for i,row in enumerate(rows):
        lines=row['voices']
        start=round(env.sl[i].t*960)
        width=round(env.sl[i].d*960)
        for r,part in enumerate(lines):
            if len(part)<2:continue
            motion+=1
            if len(part)>2:
                gaps=[(b[1]-a[1])/width*row['seconds'] for a,b in zip(part,part[1:])]
                steps=poly10.contour([m for m,a,u in part])
                kind=agr.family(steps) if steps else 'line'
                d=describe(gaps,row['seconds']);pulse.append((i,d[0]))
                distances=(donors()[kind]-d)/[.40,.32,.55]
                timing.append(float(np.exp(-.5*(distances**2).sum(1)).mean()))
                shapes.add((kind,len(steps)))
            # A moving voice supported by a common tone or a contrary step.
            # Reward the support sounding through the last moving onset,
            # release before a wide leap, room between busy gestures.
            anchor=part[-1][1]
            neighbors=0;responses=0
            for j,other in enumerate(lines):
                if r==j:continue
                if any(a<=anchor<b for m,a,b in other):neighbors+=1
                if len(other)>2 and any(abs(u-a)<.02*width for _,u,_ in other[1:] for _,a,_ in part[1:]):over+=1
                if i+1<len(rows) and other and rows[i+1]['voices'][j]:
                    b=rows[i+1]['voices'][j][0]
                    d=b[0]-other[-1][0];sign=part[-1][0]-part[-2][0]
                    if not d and b[1]==other[-1][2]:responses+=1
                    if d*sign<0 and abs(d)<=2:responses+=1
            mix.append(.54*min(neighbors,1)+.46*min(1,responses))
    def sat(x,r):return 1-math.exp(-x/max(1,len(rows)*r))
    coord=sum(mix)/max(2,len(mix))*sat(motion,.13)
    pace=sum(timing)/max(3,len(timing))
    differ=sum(.055<=abs(a-b)<.43 for (i,a),(j,b) in zip(pulse,pulse[1:]) if 0<j-i<5)
    varied=.6*sat(differ,.068)+.4*min(1,len(shapes)/max(3,len(rows)**.45))
    rate=motion/len(rows)
    # A two-note move is not a full decoration. Penalize clusters of
    # four or more attacks instead of penalizing ordinary stepwise replies.
    dense=sum(len(part)>=4 for row in rows for part in row['voices'])/len(rows)
    score=.54*v[0]+.16*coord+.23*pace+.22*varied-.86*max(0,dense-.24)-.74*over/len(rows)
    return np.array([score,*v[1:5],coord,pace,varied,rate,v[-2],motion,len(shapes)])

def rollout(e,seed,draw,w,post=False):
    trace=[]
    kb,y,*_=play.run(e,seed,play.selected(),right='ensemble',rh_options=dict(post=post,learn=trace,draw=draw,weights=w))
    return judge(e,kb,y),trace,len(kb.notes)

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
        [(cfg,seed,w,1) for cfg in DEV for seed in range(9270,9280)])],axis=0)

def fit(pool,steps=80):
    rng=np.random.default_rng(522133)
    w=np.zeros(len(voice11.AXES));m=w.copy();v=w.copy();best=w.copy()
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
            if dev[0]>top and dev[9]<1.17*initial[9] and dev[8]<=1.03*initial[8]:
                best=w.copy();top=dev[0];chosen=step
            print(step,dev.round(3),chosen,round(rec['kl'],4),episodes,flush=True)
        history.append(rec)
    model=dict(axes=voice11.AXES,delta=best.tolist(),selected=chosen)
    report=dict(training=TRAIN,dev=DEV,episodes=episodes,passes=passes,decisions=decisions,keys=notes,
            axes=AXES,initial=initial.tolist(),history=history,model=model)
    Path('models/player11.json').write_text(json.dumps(model,indent=1))
    Path('results/train11.json').write_text(json.dumps(report,indent=1))
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=int(os.environ.get('WORKERS','4'))) as workers:fit(workers)
