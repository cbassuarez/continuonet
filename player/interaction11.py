"""Predict one part using evidence from the other two.
Fit consecutive, physically observed three-part windows of ACoRD. Features
stop before the prediction boundary. No performance or work IDs as inputs.
"""
from collections import Counter
from functools import lru_cache
from pathlib import Path
from bisect import bisect_left
import json, math
import numpy as np
import trajectories, poly10

HEADS=dict(move=['same','up','down','leap_up','leap_down'],
           release=['detached','placed','connected','tie'],
           entry=['tied','together','spread','late'])
def motion(p,q):
    d=q-p
    return 0 if not d else 1+int(d<0)+2*int(abs(d)>2)
def state(grip,lines,duration,mask=None,complete=False):
    # Line times are fractions of the figure. Discard evidence after
    # 65 percent (and the last 75 ms of short windows).
    age=1. if complete else min(.65,1-.075/max(.22,duration))
    values=[]
    for j,(p,line) in enumerate(zip(grip,lines)):
        row=[(m,l,min(u,age)) for m,l,u in line if l<age and u>0]
        if not row:row=[(p,0,age)]
        if j==mask:row=[(p,row[0][1],row[-1][2])]
        first,last=row[0],row[-1]
        step=[y[0]-x[0] for x,y in zip(row,row[1:])]
        onset=max(-.12,min(.24,first[1]*duration))
        values.append([float(first[1]<-.06),onset*6,min(1.,max(0.,onset-.045)*10),
                       float(last[2]>=age-1e-6),min(.65,age-last[2])*2,
                       min(3,len(step)),min(.6,max(0,last[1])),
                       float(any(0<abs(d)<=2 for d in step)),float(len(step)>1 and last[0]==first[0]),
                       max(-1.,min(1.,(last[0]-p)/4)),max(-1.,min(1.,(step[-1] if step else 0)/3)),
                       sum(max(0,u-max(0,l)) for _,l,u in row)])
    return values

def design(bass,nextbass,grip,duration,pcs,context,r):
    p=grip[r];di=nextbass-bass
    before=[1.,r==0,r==1,r==2,(p-66)/12,(p-bass)/12,(grip[1]-grip[0])/6,(grip[2]-grip[1])/6,
            (grip[2]-grip[0])/12,(p-bass)%12==0,max(-2.,min(2.,math.log2(duration/.74))),
            max(-2.,min(2.,di/5)),di==0,abs(di)<=2,abs(di) in (5,7),
            (p-nextbass)%12==0,int(p%12 in pcs),*[int((p+d)%12 in pcs) for d in (-2,-1,1,2)],*context[r]]
    others=[]
    for k in ((r+1)%3,(r+2)%3):
        a=context[k];direction=1 if k>r else -1
        before.extend([(grip[k]-p)/8,int(grip[k]%12 in pcs)])
        others.extend([*a, direction*a[9],direction*a[10],(a[1]-context[r][1])**2,
                       a[5]*int(r==2)])
    return before,others
def examples(complete=False):
    scores,takes,midi=trajectories.inputs()
    for take in takes:
        k,who,no=take['piece'],take['player'],take['take']
        score=scores[k];gs=take['groups'];raw=midi[k,who,no]
        anchors={(e['b'],g['t']) for e,g in zip(score,gs)}
        hits={(p,a) for p,a,d in raw}
        keys=sorted((a,p,a+d) for p,a,d in raw if (p,a) not in anchors and d>=.025)
        times=[a for a,p,b in keys]
        old=None
        for idx,e in enumerate(score[:-1]):
            a=gs[idx]['t'];b=gs[idx+1]['t']
            if ((e['b'],a) not in hits or (score[idx+1]['b'],b) not in hits or
                e['do'] is None or e['multi'] or not .235<b-a<4.8):
                old=None;continue
            dur=b-a
            chosen=[(p,(t-a)/dur,(u-a)/dur) for t,p,u in keys[bisect_left(times,a-8):bisect_left(times,b)] if u>a and e['b']<p<=88]
            harmonic=set(e['parts'][0]['tones'])
            anchor=sorted((p,t,u) for p,t,u in chosen if t<=.35<u)
            if len(anchor)!=3 or len({m for m,t,u in anchor})<3 or anchor[-1][0]-anchor[0][0]>12:
                old=None;continue
            grip=tuple(x[0] for x in anchor)
            if not all(p%12 in harmonic for p in grip):
                old=None;continue
            lines=poly10.read(chosen,grip,-.4,1.)
            # Clip very long left-censored common tones to a shared flag.
            for j,row in enumerate(lines):
                if row and row[0][1]<=-.4:row[0]=(row[0][0],-.4,row[0][2])
            ctx=state(grip,lines,dur,complete=complete)
            if old:
                oldbass,G,ref,seconds,history=old
                for j,(q,l,u) in enumerate(anchor):
                    p,t,f=ref[j];gap=(1-f)*seconds
                    tied=p==q and f>1 and l<0 and abs((t-1)*seconds-l*dur)<.001
                    release=3 if tied else 0 if gap>.15 else 1 if gap>.047 else 2
                    entry=0 if tied else 1 if l*dur<=.026 else 2 if l*dur<=.090 else 3
                    loc,other=design(oldbass,e['b'],G,seconds,harmonic,history,j)
                    yield k,who,no,idx,j,loc,other,(motion(p,q),release,entry)
            old=e['b'],grip,anchor,dur,ctx

def sm(a):
    p=np.exp(a-a.max(-1,keepdims=True))
    return p/p.sum(-1,keepdims=True)
def fit(x,y,k,works,base):
    # Multinomial ridge, no intercept penalty. Full batch quasi-Newton.
    count=Counter(works);mass=np.array([len(works)/3/count[w] for w in works])
    targets=np.eye(k)[y]
    reg=np.array([.02]+[18.]*(base-1)+[45.]*(x.shape[1]-base))[:,None]
    def obj(w):
        w=w.reshape(-1,k);p=sm(x@w)
        return -mass@np.log(p[np.arange(len(y)),y])+float((w*w*reg).sum())/2,(x.T@((p-targets)*mass[:,None])+reg*w).ravel()
    w=np.zeros(x.shape[1]*k);H=np.eye(len(w))/len(x);f,g=obj(w)
    for _ in range(140):
        dw=-H@g
        for _ in range(32):
            fn,gn=obj(w+dw)
            if fn<=f+1.e-4*dw@g:break
            dw*=.5
        if abs(f-fn)<1.e-7:break
        dg=gn-g;h=H@dg;eta=dw@dg
        if eta>1.e-15:H+=((1.+h@dg/eta)*np.outer(dw,dw)-np.outer(dw,h)-np.outer(h,dw))/eta
        w+=dw;f,g=fn,gn
    return w.reshape(-1,k)
@lru_cache(None)
def load(complete=False):
    d=json.loads(Path('models/late11.json' if complete else 'models/interaction11.json').read_text())
    return [(np.asarray(a),np.asarray(b)) for a,b in d['weights']]
def predict(bass,nextbass,grip,duration,pcs,ctx,independent=False,complete=False):
    x=np.array([sum(design(bass,nextbass,grip,duration,pcs,ctx,r),[]) for r in range(3)],float)
    return {k:sm(x[:,:a.shape[0]]@a if independent else x@b) for k,(a,b) in zip((['move','entry'] if complete else HEADS),load(complete))}
def train(complete=False):
    rows=list(examples(complete))
    w,who,take,idx,r,local,other,labels=map(np.asarray,zip(*rows))
    X=np.hstack((local,other)).astype(float);D=local.shape[1]
    train=w<=3
    print('pairs by work',Counter(w))
    result=dict(train_rows=int(train.sum()),boundaries=int(train.sum()/3),players=len(set(who[train])),
        sample='Consecutive literal three-key right-hand sonorities at 35% of two single bass figures. Prior history is censored at 65% or 75 ms before its boundary, whichever comes first. Each boundary yields three dependent observations.',
        labels=HEADS,tests={},scope='The local baseline sees the full preceding chord, bass motion, available next tones, target voice history and duration. The larger predictor adds the other two parts. No other next-figure attacks are observed. Intervals resample players within each work.')
    if complete:result.update(sample='After the previous figure finishes, use every committed note clipped at the boundary. Predict only new entries and pitch changes. Release scheduling still uses the early model.',labels={k:HEADS[k] for k in ('move','entry')})
    weights=[]
    for j,(head,names) in enumerate(HEADS.items()):
        if complete and head=='release':continue
        y=labels[:,j];pair=[fit(X[train,:d],y[train],len(names),w[train],D) for d in (D,X.shape[1])]
        weights.append([a.tolist() for a in pair]);data={}
        for k in (4,5):
            test=w==k
            losses=np.stack([-np.log(sm(X[test,:a.shape[0]]@a)[np.arange(test.sum()),y[test]]) for a in pair],1)
            means=losses.mean(0);diff=losses[:,1]-losses[:,0]
            users=who[test];g=np.array([[sum(diff[users==p]),sum(users==p)] for p in sorted(set(users))])
            z=g[np.random.default_rng(181).integers(len(g),size=(2500,len(g)))].sum(1)
            data[k]=dict(n=int(test.sum()),own=float(means[0]),other=float(means[1]),
                change=float(diff.mean()),interval=np.quantile(z[:,0]/z[:,1],[.025,.975]).tolist())
        print(head,data,flush=True)
        result['tests'][head]=data
    Path('models/late11.json' if complete else 'models/interaction11.json').write_text(json.dumps(dict(weights=weights),indent=1))
    Path('results/late11.json' if complete else 'results/interaction11.json').write_text(json.dumps(result,indent=1))
    load.cache_clear()
if __name__=='__main__':train();train(True)
