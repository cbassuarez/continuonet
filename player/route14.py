"""Choice after a step arrives. Notated endings, held-out groups and
independent MIDI checks. No use of piano performances or score velocities."""
import json,math
from collections import Counter
from pathlib import Path
from functools import lru_cache
from itertools import groupby
from statistics import median
import numpy as np
import score14,track14,space12

NAMES=('space','back','through')
def features(keys,gaps,phase=None):
    # Nothing after the arrival may enter a feature, including its release.
    m=keys[-1];delta=m-keys[-2]
    direction=1 if delta>0 else -1
    neighbor=len(keys)>2 and keys[-3]==m
    leap=len(keys)>2 and abs(keys[-2]-keys[-3])>2
    continued=len(keys)>2 and (keys[-2]-keys[-3])*direction>0
    pos=(m-69)/12
    quick=min(2.,max(-2.,math.log2(.32/gaps[-1])))
    extent=min(2.,max(-2.,math.log2(gaps[-1]/gaps[-2]))) if len(gaps)>1 else 0.
    down=phase is not None and abs(phase-round(phase))<.085
    return [1.,direction,abs(delta)==1,neighbor,continued,leap,pos,pos*direction,
        quick,extent,quick*extent,down,down*quick,neighbor*quick,neighbor*direction,
        len(keys)>3 and keys[-4]==keys[-2] and neighbor,
        len(keys)>3 and (keys[-3]-keys[-4])*direction>0,quick*direction]
def passages(voices):
    # Maximum newly attacked upper note. Do not promote an inner attack
    # when a previous soprano sustains. Reset on a large leap or rest.
    seq=[];until=-10
    for t,g in groupby(voices,key=lambda x:x[1]):
        group=list(g);m,t,u=max(group)
        if t<until-1.e-4:continue
        until=t+u;seq.append((m,t,u))
    for i in range(1,len(seq)-1):
        m,t,g=seq[i];q,a,z=seq[i-1];b=t-a
        if abs(m-q) not in (1,2) or not .055<=b<=.76 or t-a-z>.05:continue
        j=i-1
        while j>0 and i-j<5 and seq[j][1]-sum(seq[j-1][1:])<=.055 and abs(seq[j][0]-seq[j-1][0])<=5:j-=1
        keys=[p for p,x,d in seq[j:i+1]]
        gaps=[y[1]-x[1] for x,y in zip(seq[j:i],seq[j+1:i+1])]
        n,s,u=seq[i+1]
        if s-t>=max(.49,1.8*median(gaps[-2:])) or s-t-g>.18:y=0
        elif i+2<len(seq) and abs(n-m) in (1,2) and (n-m)*(m-q)>0 and s-t-g<.05:
            v,h,k=seq[i+2]
            if h-s-u>.05 or h-s>max(.5,1.7*b) or abs(v-n) not in (1,2):continue
            if v==m:y=1
            elif (v-n)*(n-m)>0:y=2
            else:continue
        else:continue
        yield features(keys,gaps,t),y
def soft(z):
    a=np.exp(z-z.max(-1,keepdims=True))
    return a/a.sum(-1,keepdims=True)
def fit(x,y):
    w=np.zeros((x.shape[1],3));t=np.eye(3)[y]
    pen=np.eye(len(w))*11.;pen[0,0]=0.
    inv=np.linalg.inv(x.T@x*.5+pen)
    for j in range(90):w-=inv@(x.T@(soft(x@w)-t)+pen@w)
    return w
def metrics(p,y):
    return dict(n=len(y),labels=np.bincount(y,minlength=3).tolist(),log_loss=float(-np.mean(np.log(p[np.arange(len(y)),y]))),
        correct=int(sum(p.argmax(1)==y)),brier=float(np.mean(np.sum((p-np.eye(3)[y])**2,axis=1))))
def scores(pred,y,x):
    return {key:[metrics(p[mask],y[mask]) for p in pred] for key,mask in [('steps',x[:,0]>0),('neighbor',x[:,3]>0)] if mask.any()}
def external(data,w,rate):
    subset=[]
    for raw in data:
        for q in track14.detect(raw):
            if q['exit']=='unknown':continue
            keys=[raw[k][0]for k in q['ids']]
            subset.append((features(keys,[a/.7 for a in q['gaps']]),NAMES.index(q['exit'])))
    if not subset:return {}
    x,y=map(np.array,zip(*subset));return scores([np.tile(rate,(len(y),1)),soft(x@w)],y,x)['neighbor']
def train():
    rows=[];counts=Counter()
    for group,name,v in score14.streams():
        counts[group]+=1
        rows.extend((group,x,y)for x,y in passages(v))
    g,x,y=map(np.array,zip(*rows))
    idx=np.arange(len(y));out=[np.zeros((len(y),3)) for j in range(2)]
    for group in sorted(set(g)):
        tr=g!=group;k=~tr
        out[0][k]=np.bincount(y[tr],minlength=3)/sum(tr)
        out[1][k]=soft(x[k]@fit(x[tr],y[tr]))
    w=fit(x,y);rate=np.bincount(y,minlength=3)/len(y)
    rep=dict(classes=NAMES,groups=counts,held_out=scores(out,y,x),
         by_group={j:scores([a[g==j]for a in out],y[g==j],x[g==j])for j in sorted(set(g))},
         columns=['frequency','context'],notes='Written upper motion after a step, restricted to holds, returns via the next neighbor, and two more steps in the same direction. Predict without observing the duration of the arriving key. Leave one whole concert or keyboard collection out. Neighbor means ABA immediately before the choice. Overlapping contexts are dependent. External checks use a .7 second reference quarter and unknown phase. These proxies cannot identify intent.')
    import trajectories,harp14
    scores0,takes,midi=trajectories.inputs()
    rep['checks']={}
    for work in [4,5]:
        lines=[]
        for t in takes:
            if t['piece']!=work:continue
            anchors={(s['b'],a['t'])for s,a in zip(scores0[work],t['groups'])}
            lines.append([q for q in midi[work,t['player'],t['take']]if (q[0],q[1])not in anchors and q[0]>=48])
        rep['checks'][work]=external(lines,w,rate)
    for composer,group in groupby(harp14.streams(),lambda z:z[0].split('/')[0]):
        rep['checks'][composer]=external((r[2]for r in group),w,rate)
    # Optional motion before an opening is a different event from a hold
    # at the end of a gesture. Evaluate it on real negative opportunities.
    g,x,y=map(np.array,zip(*space12.cases()));sel=g<4
    beta=space12.fit(x[sel],y[sel]);entry={}
    for k in (4,5):
        v=g==k;p=space12.logistic(x[v]@beta);a=y[v]
        entry[k]=dict(n=int(sum(v)),late=int(sum(a)),brier=[float(np.mean((a-pred)**2))for pred in (np.mean(y[sel]),p)])
    rep.update(opening=entry,opportunities=int(sum(sel)),no_late=int(sum(y[sel]==0)))
    Path('results/route14.json').write_text(json.dumps(rep,indent=1,allow_nan=False))
    Path('models/route14.json').write_text(json.dumps(dict(beta=w.tolist(),rate=rate.tolist(),start=beta.tolist()),indent=1))
    print(rep['held_out'],rep['checks'],entry,flush=True)
@lru_cache(None)
def params():return json.load(open('models/route14.json'))
def predict(keys,gaps,phase):
    x=features(keys,gaps,phase)
    return soft(np.asarray(x)@params()['beta'])
def start(x,d,prev):return float(space12.logistic(np.dot(space12.features(x,d,prev),params()['start'])))
if __name__=='__main__':train()
