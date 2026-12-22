"""Key occupancy until the following attack in one moving line.

All times in integer microseconds. Past observations are computed on contacts
bounded by the current cut. Bar positions and player identity are never labels.
"""
from functools import lru_cache
import bisect,math
import numpy as np
EDGES=(-65000,-15000,0,15000,45000,90000) # gap in microseconds, overlap is negative
MODES=('plain','gap','shape','history')
HORIZON=8000000
N=8
def clamp(x,a=-1.,b=1.):return min(b,max(a,float(x)))
def target(v):return bisect.bisect_right(EDGES,v)
def link(m,p,gap):return 72000<=gap<=455000 and 0<abs(p-m)<=7
def completed(notes,cut):
    """Consecutive attacks in the preceding eight seconds. No unplayed lifts."""
    a=[(x,min(y,cut),m)for x,y,m in notes if cut-HORIZON<=x<cut]
    a.sort()
    out=[]
    for i,((x,y,m),(z,u,n))in enumerate(zip(a,a[1:])):
        if i and x-a[i-1][0]<47000:continue
        if i+2<len(a)and a[i+2][0]-z<47000:continue
        if cut-z<47000 or not link(m,n,z-x):continue
        out.append((z,z-x,m,n,min(1.,(y-x)/(z-x))))
    return out[-N:]
def event(m,n,gap,bass,pcs,prev=None):
    return dict(gap=int(gap),m=int(m),n=int(n),b=int(bass),chord=m%12 in pcs,to=n%12 in pcs,
                prev=int(prev) if prev is not None else None)
def features(x,history,at,mode):
    a=[1.]
    if mode=='plain':return a
    dt=x['gap'];d=x['n']-x['m'];p=x['prev']
    q=clamp(math.log(dt/180000)/.9)
    edge=int(x.get('boundary',False))
    a.extend([q,q*q,max(0.,q),max(0.,-.3-q),edge,edge*q])
    if mode=='gap':return a
    back=0 if p is None else x['m']-p
    step=abs(d)<=2
    a.extend([clamp(d/6),abs(d)/7,step,d>0,abs(d)>=5,clamp((x['m']-x['b']-18)/12),
        bool(x['chord']),bool(x['to']),x['chord'] and x['to'],p is not None,
        p==x['n'],back*d>0,back*d<0,clamp(back/6),abs(back)in(1,2),
        q*step,q*x['chord'],q*(p==x['n'])])
    if mode=='shape':return a
    if mode!='history':raise ValueError(mode)
    # Center at 0.8 solely to keep the numerical scales comparable.
    h=[(w,g,i,j,v)for w,g,i,j,v in history if w<=at and at-w<=HORIZON][-N:]
    for subset in (h[-1:],h,[(w,g,i,j,v)for w,g,i,j,v in h if abs(math.log(g/dt))<.43]):
        n=len(subset);s=sum(r[-1]-.8 for r in subset)/(n+1)
        a.extend([min(1.,n*.33),3*s,3*s*q,sum(r[-1]<.55 for r in subset)/(n+1),
                  sum(r[-1]>=.975 for r in subset)/(n+1)])
    return a
def predict(design,x,history,at):
    a=np.asarray(features(x,history,at,design['mode']),float)
    z=a@design['w']
    f=np.exp(z-z.max());return f/f.sum()
@lru_cache(None)
def weights():
    from lab10 import study
    study.verify('touch25.json')
    return study.read('touch25.json')
