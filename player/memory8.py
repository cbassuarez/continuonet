"""A memory of audible upper lines at like positions in successive variations.
No current or future upper notes enter the candidate features. Labels are
operational relations in written scores, not claims about composer intent.
"""
from dataclasses import dataclass
from pathlib import Path
from functools import lru_cache
import numpy as np,math,json

OPS=('release','new','retain','rhythm','contour','answer')
N=len(OPS)
@dataclass
class Cell:
    q:float
    raw:tuple
    notes:tuple
    pitches:tuple
    steps:tuple
    rhythm:tuple
    stats:tuple
    @property
    def usable(self):return len(self.notes)>=3 and len(set(self.pitches))>=2

def skyline(notes,length):
    # Only a newly sounded top key counts. A sustained high voice masks
    # a division below it. Collapse fingers landing together to the top.
    live=[];out=[]
    for m,a,u in sorted(notes,key=lambda z:(z[1],-z[0])):
        if a>=length-1e-6 or u<=0:continue
        live=[(p,b) for p,b in live if b>a+.016]
        visible=not live or m>=max(p for p,_ in live)
        live.append((m,u))
        if a<0 or not visible:continue
        if out:
            p,t,b=out[-1]
            if a-t<.164 and b>a+.074 and m>p:
                out[-1]=(m,t,min(length,u));continue
            if a-t<.063:continue
            if m==p and a-b<.13:
                out[-1]=(m,t,min(length,u));continue
        out.append((int(m),float(a),float(min(u,length))))
    return out

def cell(raw,q):
    raw=tuple(raw)
    # The score grid is retained separately from the performed ticks.
    # Infer a simple underlying lattice before giving a memory fresh timing.
    notes=[];times=[]
    for i,(p,a,b) in enumerate(raw):
        t=round(a*4)/4
        if abs(t-a)>.091:t=round(a*6)/6
        if t>=q-.045 or times and t<=times[-1]+.06:continue
        if notes and notes[-1][2]==p and a-notes[-1][1]<.25:continue
        times.append(t);notes.append((t,max(t+.05,min(q,b)),int(p)))
    pitch=tuple(x[2] for x in notes)
    steps=tuple(b-a for a,b in zip(pitch,pitch[1:]))
    beats=tuple(round(a*12) for a in times)
    span=max(pitch)-min(pitch) if pitch else 0
    trend=pitch[-1]-pitch[0] if pitch else 0
    turn=sum(a*b<0 for a,b in zip(steps,steps[1:]))/max(1,len(steps)-1)
    stats=(min(2,len(notes)/(q*2)),min(1.5,span/10),min(1.,abs(trend)/8),turn,
           (sum(abs(d) in (1,2) for d in steps)/max(len(steps),1)),
           sum(t%6!=0 for t in beats)/max(len(beats),1))
    return Cell(q,raw,tuple(notes),pitch,steps,beats,stats)

def cuts(length,meter):
    if length<=1e-8:raise ValueError('Empty ground')
    count=max(1,math.ceil(length/meter-1e-8))
    # Retain a partial closing measure instead of shifting the whole grid.
    return [j*meter for j in range(count)]+[length]

def segment(notes,edges):
    line=skyline(notes,edges[-1])
    return [cell([(p,t-a,min(b,u)-a) for p,t,u in line if a-1e-6<=t<b-1e-6],b-a)
            for a,b in zip(edges,edges[1:])]

def likeness(s,t):
    # Independent tests for rhythm, contour and an interval-preserving
    # transposition. Reward small edits while distinguishing inversion.
    if not (s.usable and t.usable):return (0.,)*4
    l,r=s.steps,t.steps
    common=sum(a==b for a,b in zip(l,r))/max(len(l),len(r))
    direction=sum(a*b>0 and abs(a-b)<=3 for a,b in zip(l,r))/max(len(l),len(r))
    mirror=sum(a*b<0 and abs(a+b)<=3 for a,b in zip(l,r))/max(len(l),len(r))
    overlap=len(set(s.rhythm)&set(t.rhythm))/max(len(s.rhythm),len(t.rhythm))
    return common,direction,mirror,overlap

def label(sources,current):
    if not current.usable:return 0,-1
    best=(0.,1,-1)
    for i,s in enumerate(sources):
        if not s.usable:continue
        exact,shape,mirror,beat=likeness(s,current)
        if beat>=.80 and shape>=.74 and (exact>=.38 or shape==1):
            x=(4+exact+shape+beat,2,i)
        elif shape>=.74 and (exact>=.38 or len(s.steps)>3):
            x=(2+shape+.4*exact,4,i)
        elif mirror>=.78 and beat>.57 and len(s.steps)>=3:
            x=(2+mirror+.25*beat,5,i)
        elif beat>=.84 and len(s.steps)>=3:
            x=(1+beat+.13*shape,3,i)
        else:continue
        best=max(best,x)
    return best[1:]

def design(sources,index,n,total,prev_op=0,prev_src=-1,version='full'):
    j=len(sources)
    eligible=[i for i,s in enumerate(sources) if s.usable]
    if version=='recent':eligible=[i for i in eligible if i==j-1]
    if version=='off':eligible=[]
    latest=sources[-1] if j else None
    progress=j/max(1,total-1)
    rec=latest.stats if latest else (0.,)*6
    usable=sum(s.usable for s in sources)
    common=[1.,float(index==0),float(index==n-1),float(j==0),float(j+1==total),progress,
         4*progress*(1-progress),float(bool(eligible)),usable/max(1,j),*rec,
         *(float(index>0 and k==prev_op) for k in range(N))]
    rows=[common+[0.]*14,common+[0.]*14]
    ops=[0,1];idx=[-1,-1]
    for i in eligible:
        src=sources[i];lag=j-i
        recent=sources[i+1:]
        relation=likeness(src,latest) if lag>1 else (0.,)*4
        echoes=sum(z.rhythm==src.rhythm for z in recent)
        tail=[float(i==0),float(lag==1),min(1.,math.log(lag)/2.5),float(lag>2),
              float(index>0 and i==prev_src),min(1.,echoes/3),relation[1],relation[3],*src.stats]
        rows.extend([common+tail]*(N-2));ops.extend(range(2,N));idx.extend([i]*(N-2))
    # Give the family of retrievals stable prior mass as the archive grows.
    base=np.zeros(len(rows));base[2:]=-math.log(max(1,len(eligible)))
    return np.array(rows),np.array(ops),np.array(idx),base

def logits(design,w):
    x,o,idx,base=design
    return (x*w[o]).sum(1)+base

def soft(z):
    p=np.exp(z-z.max())
    return p/p.sum()

def distributions(d,w):
    x,o,idx,_=d
    p=soft(logits(d,w))
    return p,np.bincount(o,weights=p,minlength=N)

@lru_cache(None)
def weights():
    return np.load('models/recall.npz',allow_pickle=False)['bc']

def data():
    import episodes8
    sets=[]
    for w in episodes8.works():
        q=w['length']
        meter=w.get('meter',4 if q%4==0 and q%3 else 3)
        if isinstance(meter,str):meter=4 if q%4==0 else 3
        edges=cuts(q,meter)
        phrases=[segment(notes,edges) for notes in w['passes']]
        if len(phrases)>=2:sets.append((w['group'],w['id'],phrases))
    return sets

def refrain_context():
    # Keep actual intervening music in the archive. Contrasting episodes
    # supply history only, never extra supervised copies of the refrain.
    import episodes8
    full=episodes8.src.dcml('couperin','c03n08_chaconne_legere')
    times=[0,12,24,36,48,60,72,84,102,114,126,138,150,162,174]
    return [segment(episodes8.cut(full,t,12),cuts(12,1.5)) for t in times]

def training(sets):
    rows=[]
    for group,w,phrases in sets:
        if group=='couperin3':phrases=refrain_context()
        for j,variation in enumerate(phrases):
            if group=='couperin3' and j not in (0,3,7,13,14):continue
            prev,ptr=0,-1
            for k,y in enumerate(variation):
                past=[phrase[k] for phrase in phrases[:j]]
                op,src=label(past,y)
                rows.append((group,past,k,len(variation),len(phrases),prev,ptr,y,op,src))
                prev,ptr=op,src
    return rows

def fit(rows,lam=2.8,intercept_only=False):
    features=[];tags=[];start=[];targets=[];logprior=[]
    for _,past,k,n,passes,prev,ptr,y,op,src in rows:
        x,o,i,base=design(past,k,n,passes,prev,ptr)
        start.append(len(tags))
        targets.append(len(tags)+int(np.flatnonzero((o==op)&(i==src))[0]))
        features.extend(x);tags.extend(o);logprior.extend(base)
    x=np.array(features);tags=np.array(tags);start=np.array(start)
    group=np.repeat(np.arange(len(start)),np.diff(np.r_[start,len(tags)]))
    ids=[np.where(tags==op)[0] for op in range(N)]
    if intercept_only:x[:,1:]=0
    X=[x[ix] for ix in ids];z=np.zeros(len(tags))
    w=np.zeros((N,x.shape[1]));m=w.copy();v=w.copy()
    for step in range(1,151):
        for a,ix in enumerate(ids):z[ix]=X[a]@w[a]
        z+=logprior
        e=np.exp(z-np.maximum.reduceat(z,start)[group]);p=e/np.add.reduceat(e,start)[group]
        p[targets]-=1
        g=lam*w+np.stack([A.T@p[ix] for ix,A in zip(ids,X)])
        m=.9*m+.1*g;v=.999*v+.001*g*g
        w-=.062*m/(1-.9**step)/(np.sqrt(v/(1-.999**step))+1e-7)
    return w

def fingerprint(cell):
    times=set(round(t*8/(12*cell.q)) for t in cell.rhythm)
    return np.array([*(j in times for j in range(8)),
        *(cell.steps[j]>0 if j<len(cell.steps) else False for j in range(4)),
        *(cell.steps[j]<0 if j<len(cell.steps) else False for j in range(4))],float)

def priors(train):
    Y=np.stack([fingerprint(r[7]) for r in train]);types=np.array([r[8] for r in train])
    avg=Y.mean(0)
    means=np.stack([(Y[types==i].sum(0)+10*avg)/((types==i).sum()+10) for i in range(N)])
    return avg,means

def surfaces(o,i,features,avg,means):
    candidates=means[o].copy()
    for z,(a,l) in enumerate(zip(o,i)):
        if l<0:continue
        f=features[l]
        if a in (2,3,5):candidates[z,:8]=.9*f[:8]+.1*avg[:8]
        if a in (2,4):candidates[z,8:]=.83*f[8:]+.17*avg[8:]
        if a==5:candidates[z,8:]=.83*np.r_[f[12:],f[8:12]]+.17*avg[8:]
    return candidates

def predict_test(train,test,w):
    # Forecast actual contour and grid features rather than the choice label.
    # Back off to corpus marginals when choosing a fresh or spare variation.
    avg,means=priors(train)
    result=[]
    flat=fit(train,intercept_only=True)
    variants=('full','recent','off','intercept')
    used={}
    for group,past,k,n,total,prev,ptr,actual,op,src in test:
        if len(past)<3:continue
        target=fingerprint(actual)
        features=[fingerprint(c) for c in past]
        errors=[]
        for v in variants:
            # No oracle for earlier bars of the target pass. Each model
            # conditions on its own modal decision, including the control.
            prev,ptr=used.get(v,(0,-1)) if k else (0,-1)
            available=past if v in ('full','intercept') else [cell([],c.q) for c in past[:-1]]+past[-1:]
            if v=='off':available=[cell([],c.q) for c in past]
            x,o,i,b=d=design(available,k,n,total,prev,ptr,v)
            prob=soft(logits(d,flat if v=='intercept' else w));candidates=surfaces(o,i,features,avg,means)
            mode=int(prob.argmax());used[v]=int(o[mode]),int(i[mode])
            estimate=prob@candidates
            errors.append((estimate-target)**2)
        result.append(errors)
    if not result:return dict(n=0)
    err=np.mean(result,0)
    def metric(x):return dict(zip(variants,x.mean(1).tolist()))
    return dict(n=len(result),brier=metric(err),attack=metric(err[:,:8]),direction=metric(err[:,8:]))

def fit_all():
    from collections import Counter
    sets=data();rows=training(sets);checks={}
    for group in sorted(set(x[0] for x in sets)):
        train=[x for x in rows if x[0]!=group];test=[x for x in rows if x[0]==group]
        checks[group]=predict_test(train,test,fit(train))
    w=fit(rows)
    hist=Counter(OPS[r[-2]] for r in rows)
    lag=Counter(len(r[1])-r[-1] for r in rows if r[-1]>=0)
    report=dict(works=[dict(group=g,id=n,passes=len(p),bars=len(p[0])) for g,n,p in sets],
        aligned_cells=len(rows),supervision=hist,selected_lag=lag,
        leave_group_out=checks,interpretation='Proxy labels inferred from note order and onset grid. Forecasts use earlier variations and the model’s own preceding choice in the target pass. Contrasting Couperin episodes are context only, excluding the six-quarter link and coda. Equal error weights across 8 temporal and 8 melodic bits.')
    np.savez('models/recall.npz',bc=w)
    Path('results/memory-fit.json').write_text(json.dumps(report,indent=1))
    print(len(rows),hist,lag,checks,flush=True)
if __name__=='__main__':fit_all()
