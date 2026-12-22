"""The observation at the middle of the present bass, shared by score, MIDI and inference.
Times are relative to the previous bass onset in real seconds. Keep no unseen lift.
"""
from math import log2
import numpy as np

POSITION=.55
VISIBLE=1.60
def heard(bass,next_bass,pcs,next_pcs,written,next_written,strong,next_strong,span,notes):
    """notes = (MIDI, initial contact, release), excluding the written bass."""
    at=span*POSITION
    past=sorted(((int(m),round(max(-VISIBLE,a),6),None if z>at else round(z,6))
         for m,a,z in notes if a<=at and z>-VISIBLE and z>a), key=lambda n:(n[0],n[1]))
    # The observation contains clipped contacts only. Simultaneous reuse
    # of the same pitch is not a keyboard observation we can interpret.
    now=sorted(m for m,a,z in past if z is None)
    if len(set(now))!=len(now):return None
    if len(now)<1 or len(now)>5 or now[-1]-now[0]>15 or min(now)<=bass:return None
    possible=sorted(m for m in now if m>next_bass and m%12 in pcs and m%12 in next_pcs)
    if not possible:return None
    return dict(bass=int(bass),after=int(next_bass),pcs=sorted(set(map(int,pcs))),
        next_pcs=sorted(set(map(int,next_pcs))),written=float(written),following=float(next_written),
        strong=bool(strong),next_strong=bool(next_strong),span=round(span,6),
        notes=past,available=possible)

def clip(x,scale=1.):
    return max(-1.,min(1.,x/scale))

def summary(i,x,held):
    pitches=tuple(x['available'])
    return (int(i),pitches,tuple(sorted(held)),
            int(x['after']-x['bass']),tuple((m-x['bass'])%12 for m in pitches),
            x['written'], x['next_strong'])
def past_score(memory,m,degree,x,i):
    """Up to eight resolved observations. Exclude the two immediately preceding slots."""
    old=[q for q in memory if 2<i-q[0]<=30][-8:]
    def signed(q):return 2*len(q[2])/len(q[1])-1
    def typical(rows):
        return sum(signed(q)for q in rows)/(len(rows)+3)
    same=typical([q for q in old if q[3]==x['after']-x['bass'] and degree in q[4]])
    reuse=[2*int(m in q[2])-1 for q in old if m in q[1]]
    avg=typical(old)
    return [avg,typical([q for q in old if q[5]==x['written']]),
        typical([q for q in old if q[6]==x['next_strong']]),same,
        sum(reuse)/(len(reuse)+3),avg*x['next_strong'],avg*int(len(x['available'])>1)]
def observation(x,m,i,memory):
    """Only facts available at POSITION. Every lift after the cut is a missing value."""
    b,f=x['bass'],x['after']
    d=x['span'];at=d*POSITION;k=x['available']
    notes=x['notes'];now={p:t for p,t,u in notes if u is None}
    a=now[m];move=f-b;deg=(m-b)%12;goal=(m-f)%12
    L=sorted(now);lo,hi=m==min(L),m==max(L)
    accent=x['next_strong'];n=len(k)
    clock=[1,clip(log2(d),2),clip(log2(x['written']),2),clip(log2(x['following']),2),
        x['strong'],accent,x['following']<x['written'],x['following']>x['written'],d<.47,d>1.05]
    shape=[clip(move,7),clip(abs(move),7),move==0,abs(move)<=2,
        len(set(x['pcs'])&set(x['next_pcs']))/4,set(x['pcs'])==set(x['next_pcs']),
        n==1,n>=3,clip(m-b,24),clip((m-f)-14,12),m==min(k),m==max(k)]
    for pc in (deg,goal):
        shape.extend([pc==0,pc in {3,4},pc==7,pc in {8,9},pc in {1,2,5,10,11}])
    # A bass may enter under a sounding chord. For the local model censor
    # all entries older than the bass and all earlier releases.
    active=[(p,max(0.,t)) for p,t in now.items()]
    current=[(p,t,u)for p,t,u in notes if t>=0 and u is not None]
    arrivals=[t for p,t in active]
    later=[p for p,t in active if t>max(0.,a)+.06]
    pace=clip((at-max(0.,a))/d);block=n==len(L)
    local=[lo,hi,not(lo or hi),len(L)==2,len(L)>3,block,clip(len(L)-n,3),
        clip(L[-1]-L[0],12),sum(p<m for p in L)/4,
        clip(max(0.,a),.24),pace,clip(max(arrivals)-min(arrivals),.24),
        a>.075, bool(later),any(p>m for p in later),any(p<m for p in later),
        clip(len(current),4),any(p==m for p,t,u in current),
        any(abs(p-m)in (1,2)for p,t,u in current),any(t>max(0.,a)+.06 for p,t,u in current),
        lo*accent,hi*accent,block*accent,(1-block)*clip(log2(d),2),lo*block,hi*block,
        min(1.,sum(p%12 not in x['pcs']for p in L)/2)]
    # Distinguish already holding from recent articulation. The observation
    # excludes identity, piece number, take, and the ordinal of the score.
    before=[(p,t,u)for p,t,u in notes if t<0]
    lifts=[(p,t,u)for p,t,u in before if u is not None]
    repeated=[(t,u)for p,t,u in lifts if p==m and u<=a]
    gap=max(0.,a-max(u for t,u in repeated)) if repeated else 2.
    old=[p for p,t in now.items()if t<-.135]
    busy=clip(len(lifts),7);stale=a<-.135
    adjacent=[(p,u)for p,t,u in lifts if abs(p-m)in (1,2) and -.24<u<=a+.08]
    prev=[q for q in memory if 1<=i-q[0]<=2]
    prev_same=[q for q in prev if m in q[1]]
    recent=[stale,clip(min(0.,a),.9),a<-.56,clip(len(old),3),bool(old)and not stale,
        a<-.025,any(p>m for p in old),any(p<m for p in old),busy,
        clip(sum(-.2<u<0 for p,t,u in lifts),3),clip(sum(0<=u for p,t,u in lifts),3),
        bool(repeated),gap<.09,gap<.28,clip(len(repeated),3),
        any(p<m for p,u in adjacent),any(p>m for p,u in adjacent),
        clip(sum(t<-.08 and u>=-.08 for p,t,u in lifts),3),
        stale*hi,stale*lo,stale*accent,stale*block,stale*clip(log2(d),2),stale*(move==0),
        busy*lo,busy*hi,
        sum(2*len(q[2])/len(q[1])-1 for q in prev)/2,
        sum(2*int(m in q[2])-1 for q in prev_same)/2]
    return clock,shape,local,recent,past_score(memory,m,deg,x,i)

MODES=('clock','score','current','recent','independent','memory','habit')
def design(x,i,history,mode='memory'):
    """Conditional distribution over whole subsets. Label bit j is for the jth lowest common pitch."""
    if mode not in MODES:raise ValueError(mode)
    keys=x['available'];n=len(keys)
    parts=[observation(x,m,i,history)for m in keys]
    depth={'clock':1,'score':2,'current':3,'recent':4,'habit':3}.get(mode,5)
    feats=[sum(p[:depth],[]) for p in parts]
    if mode=='habit':
        feats=[z+p[4][:1]for z,p in zip(feats,parts)]
    masks=np.arange(1<<n)[:,None]>>np.arange(n)&1
    base=masks@np.asarray(feats,dtype=float)
    if mode=='independent':return base
    # Joint interactions become zero with a single possible key.
    c=masks.sum(axis=1)
    all_keys=c==n
    div=(c!=0)&~all_keys
    shared=[n==2,n>2,float(n>1)*clip(log2(x['span']),2),n>1 and x['next_strong']]
    if depth>=2:shared+= [n>1 and x['bass']==x['after'],n>1 and abs(x['after']-x['bass'])<=2]
    if depth>=3:
        active=sum(u is None for m,a,u in x['notes'])
        shared+=[n>1 and active>n,n>1 and active>3]
    if depth>=4:shared+=[n>1 and any(p[3][0]for p in parts),n>1 and all(p[3][0]for p in parts)]
    if depth>=5:shared+=[(n>1)*parts[0][4][0]]
    return np.hstack((base,np.asarray(shared)[None,:]*div[:,None]))

def law(row,x,i=0,memory=()):
    a=design(x,i,memory,row['mode'])
    scores=a@np.asarray(row['weights'],float)
    p=np.exp(scores-max(scores))
    return p/p.sum()

def members(code,options):
    return [m for j,m in enumerate(options)if code>>j&1]
