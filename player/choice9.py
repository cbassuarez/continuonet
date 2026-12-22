"""One decision as the next bar opens. Score only available evidence.
The same function forms the candidate set in fitting and in performance."""
from functools import lru_cache
from pathlib import Path
import json,math
import numpy as np
import memory8 as mm

OPS=(*mm.OPS,'vary')
N=len(OPS)
LOCATION=Path('studies/repeats/tavern')
@lru_cache(None)
def weights():
    with np.load(LOCATION/'context9.npz') as d:return {k:d[k] for k in d.files}
@lru_cache(None)
def residual():
    return np.load('models/update9.npz')['delta']

def closeness(a,b):
    if a is None or b is None:return (0.,)*6
    c,d,_,r=mm.likeness(a,b)
    return (min(1.,abs(a.stats[0]-b.stats[0])),float(bool(a.notes)==bool(b.notes)),
            r,d,c,float(a.usable and a.steps==b.steps and a.rhythm==b.rhythm))

def design(bank,k,n,total,left,previous):
    """bank is the same position in earlier passes. left[i] is its predecessor.
    previous is the already played preceding bar of *this* pass."""
    j=len(bank)
    eligible=[i for i,s in enumerate(bank) if s.usable]
    progress=j/max(1,total-1)
    last=bank[-1].stats if j else (0.,)*6
    a=previous.stats if previous else (0.,)*6
    x=[1.,float(k==0),float(k==n-1),float(j==0),float(j+1==total),progress,
       4*progress*(1-progress),len(eligible)/max(1,j),*last,*a,float(previous is not None),
       *closeness(previous,left[-1] if left else None)]
    groups=[];offset=[];ops=[0,1];src=[-1,-1]
    for i in eligible:
        s=bank[i];lag=j-i
        p=bank[i-1] if i else None
        same=sum(u.rhythm==s.rhythm for u in bank[i+1:])
        # In a later recurrence, does the candidate itself sound like an edit?
        changed=bool(p and p.usable and len(s.steps)>=3 and s.steps[:2]==p.steps[:2] and s.steps!=p.steps)
        tail=[float(i==0),float(lag==1),min(1.,math.log(lag)/2.5),float(lag>=3),
              float(changed),min(1.,same/3),*s.stats,
              *closeness(s,p),*closeness(s,bank[-1] if lag>1 else None),
              *closeness(previous,left[i] if left else None),*closeness(previous,s)]
        actions=[2,3,4,5]
        if len(s.notes)>=5:actions.append(6)
        groups.extend([x+tail]*len(actions));src.extend([i]*len(actions));ops.extend(actions)
    fixed=x+[0.]*36
    counts=np.bincount(ops,minlength=N).clip(1)
    return np.array([fixed,fixed,*groups]),np.array(ops),np.array(src),-np.log(counts[ops])

def probabilities(design,w,mode='live'):
    x,o,src,b=design
    z=(x*w[o]).sum(1)+b
    p=mm.soft(z)
    if mode=='uniform':
        p=np.bincount(o,weights=p,minlength=N)[o]/np.bincount(o,minlength=N)[o]
    return p

def calibrated(p,d,constant,mix,bias,flat_source=False):
    o=d[1]
    prior=probabilities(d,constant)
    marginal=np.bincount(o,weights=p,minlength=N)
    flat=np.bincount(o,weights=prior,minlength=N)
    p=p*np.power(flat[o]/marginal[o],mix)
    p[0]*=np.exp(bias)
    p/=p.sum()
    if flat_source:p=np.bincount(o,weights=p,minlength=N)[o]/np.bincount(o,minlength=N)[o]
    return p

def windows(groups):
    for g,_,passes in groups:
        if g=='couperin3':
            import episodes8
            source=episodes8.src.dcml('couperin','c03n08_chaconne_legere')
            passes=[causal(episodes8.cut(source,t,12),mm.cuts(12,1.5))
                   for t in [0,12,24,36,48,60,72,84,102,114,126,138,150,162,174]]
        for j,row in enumerate(passes):
            if g=='couperin3' and j not in (0,3,7,13,14):continue
            for k,target in enumerate(row):
                bank=[q[k] for q in passes[:j]]
                left=[q[k-1] for q in passes[:j]] if k else []
                yield g,bank,k,len(row),len(passes),left,row[k-1] if k else None,target

def one(events,a,b):
    # A rolled grip crossing the edge cannot retroactively erase an onset.
    row=[(p,t-a,min(u,b)-a) for p,t,u in events if t<b-1e-6 and u>a]
    return mm.cell(mm.skyline(row,b-a),b-a)
def causal(events,cuts):
    return [one(events,a,b) for a,b in zip(cuts,cuts[1:])]
def grouped(works):
    data=[]
    for w in works:
        period=w['meter']
        if isinstance(period,str):period=4 if w['length']%4==0 else 3
        data.append((w['group'],w['id'],[causal(q,mm.cuts(w['length'],period)) for q in w['passes']]))
    return data
def material():
    import episodes8
    return grouped(episodes8.tavern())

def bits(c):
    return np.r_[mm.fingerprint(c),[d>0 for d in ((0,0)+c.steps)[-2:]],
                                  [d<0 for d in ((0,0)+c.steps)[-2:]]]

def surfaces(o,src,bank,means):
    y=means[o].copy()
    f=[bits(c) for c in bank]
    for z,(a,l) in enumerate(zip(o,src)):
        if l<0:continue
        s=f[l]
        if a in (2,3,5,6):y[z,:8]=.93*s[:8]+.07*y[z,:8]
        if a in (2,4):y[z,8:]=.88*s[8:]+.12*y[z,8:]
        if a==5:y[z,8:]=.86*s[[12,13,14,15,8,9,10,11,18,19,16,17]]+.14*y[z,8:]
        if a==6:
            m=min(4,len(bank[l].steps)-2)
            for off in (8,12):
                y[z,off:off+m]=.90*s[off:off+m]+.1*y[z,off:off+m]
    return y

def centers(rows):
    y=np.array([bits(r[-1]) for r in rows])
    u=np.array([r[-1].usable for r in rows])
    mean=y.mean(0)
    means=np.tile(y[u].mean(0),(N,1))
    means[0]=y[~u].mean(0)
    return means

def examples(rows,means,masked=False):
    for g,bank,k,n,t,left,prev,target in rows:
        d=design(bank,k,n,t,[] if masked else left,None if masked else prev)
        x,o,i,b=d
        yield d,surfaces(o,i,bank,means),bits(target)

def fit(rows,means,intercept=False,masked=False,lam=12.,steps=90):
    # Squared forecast error propagated through the complete softmax over
    # both operations and pointer locations. No discrete similarity labels.
    X=[];tags=[];offset=[];starts=[];Y=[];F=[]
    for (x,o,i,b),surfaces_,truth in examples(rows,means,masked):
        starts.append(len(tags));tags.extend(o);X.append(x);offset.extend(b)
        Y.append(truth);F.append(surfaces_)
    x=np.concatenate(X);tags=np.array(tags);y=np.array(Y);f=np.concatenate(F)
    if intercept:x[:,1:]=0
    group=np.repeat(np.arange(len(starts)),np.diff(np.r_[starts,len(tags)]))
    ids=[np.flatnonzero(tags==k) for k in range(N)]
    A=[x[ii] for ii in ids]
    init=np.zeros((N,x.shape[1]))
    init[:,0]=np.log([.17,.43,.10,.10,.07,.028,.102])
    w=init.copy();m=w*0;v=m.copy();z=np.zeros(len(tags))
    scale=np.ones_like(w)*lam
    scale[:,0]=.8
    for step in range(1,steps+1):
        for a,ix in enumerate(ids):z[ix]=A[a]@w[a]
        z+=offset
        e=np.exp(z-np.maximum.reduceat(z,starts)[group])
        p=e/np.add.reduceat(e,starts)[group]
        pred=np.add.reduceat(f*p[:,None],starts,axis=0)
        dz=p*np.einsum('ij,ij->i',(pred-y)[group],f-pred[group])
        grad=scale*(w-init)+np.stack([a.T@dz[ix] for ix,a in zip(ids,A)])
        m=.9*m+.1*grad;v=.999*v+.001*grad**2
        w-=.048*m/(1-.9**step)/(np.sqrt(v/(1-.999**step))+1e-7)
    return w

def evaluate(rows,model,deployed=False):
    means=model['means']
    names=('live','constant','uniform','prefix_free','recent')
    if deployed:
        names+=('tuned','tuned_flat')
        tuning=json.load(open('models/calibration9.json'))
    es={m:[] for m in names}
    for g,bank,k,n,t,left,prev,target in rows:
        if len(bank)<3:continue
        d=design(bank,k,n,t,left,prev)
        f=surfaces(d[1],d[2],bank,means)
        y=bits(target)
        for mode in names:
            if mode=='prefix_free':
                u=design(bank,k,n,t,[],None)
            elif mode=='recent':
                recent=[mm.cell([],c.q) for c in bank[:-1]]+bank[-1:]
                u=design(recent,k,n,t,left,prev)
            else:u=d
            w=model[mode] if mode in ('constant','prefix_free') else model['live']
            p=probabilities(u,w,mode)
            if mode.startswith('tuned'):
                o=u[1]
                p=probabilities(u,w+residual())
                p=calibrated(p,u,model['constant'],tuning['mix'],tuning['bias'],mode=='tuned_flat')
            forecast=p@(f if mode!='recent' else surfaces(u[1],u[2],bank,means))
            es[mode].append((forecast-y)**2)
    if not es['live']:return dict(n=0)
    def metric(v):
        x=np.mean(v,axis=0)
        return dict(mean=float(x.mean()),grid=float(x[:8].mean()),direction=float(x[8:16].mean()),ending=float(x[16:].mean()))
    return dict(n=len(es['live']),**{m:metric(es[m]) for m in es})

def tail_table(rows):
    # Count observed transitions ending an upper bar. Condition on the
    # preceding interval, metrical weight and rate of the figure.
    from collections import Counter
    data=Counter()
    for *_,c in rows:
        if len(c.notes)<5:continue
        x,y,z=c.steps[-3:]
        if not 0<abs(y)<=7 or not 0<abs(z)<=7:continue
        data[(int(np.sign(x)),int(c.rhythm[-1]%12==0),int(len(c.notes)>7),y,z)]+=1
    return np.array([(*key,v) for key,v in sorted(data.items())],float)

def train():
    rows=list(windows(material()))
    means=centers(rows)
    model=dict(tails=tail_table(rows),live=fit(rows,means),constant=fit(rows,means,intercept=True),
               prefix_free=fit(rows,means,masked=True),means=means)
    np.savez(LOCATION/'context9.npz',**model)
    weights.cache_clear()
    import episodes8
    real=list(windows(grouped(episodes8.works())))
    report=dict(training_bars=len(rows),works=len(set(r[0] for r in rows)),test=evaluate(real,model),
      groups={g:evaluate([r for r in real if r[0]==g],model) for g in sorted(set(r[0] for r in real))})
    print(report['test'],flush=True)
    Path('results/choice9.json').write_text(json.dumps(report,indent=1))
if __name__=='__main__':train()
