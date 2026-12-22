"""A performed interval of figured bass. Only pitches and clipped contact times, no identities."""
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
import math,json
import numpy as np

def clip(x,b=1.):
    return max(-b,min(x,b))
def mean(x):
    return sum(x)/max(1,len(x))
def sign(x):
    return int(x>0)-int(x<0)
def rank(keys,m):
    if len(keys)<2:return 0
    return -1 if m<=keys[0] else 1 if m>=keys[-1] else 0

class Cell:
    """notes are (pitch, onset, release) in seconds relative to the cut.
    A fresh-only candidate prevents a carried note revealing its own source.
    An accepted prefix includes holds up to the end of its last completed cell.
    """
    def __init__(self,bass,role,quarters,seconds,notes,*,fresh_only=False):
        self.bass=bass
        self.role=role if role!='_' else '53'
        self.q=quarters
        rows=sorted((max(0.,a),min(seconds,b),m,a<0) for m,a,b in notes
                    if m>bass and m<=90 and min(seconds,b)-max(0.,a)>=.018 and (a>=0 or not fresh_only))
        attacks=[r for r in rows if not r[3]]
        mass=defaultdict(float)
        for a,b,p,h in rows:mass[p]+=(b-a)/seconds+.07
        def main(t):
            anchor=sorted(set(p for a,b,p,h in rows if a<=t*seconds<b))
            primary=sorted(anchor or mass.keys(),key=lambda p:(-mass[p],p))[:3]
            return tuple(sorted(primary))
        self.grip=main(.35)
        self.peaks=tuple(sorted(sorted(mass.keys(),key=lambda p:(-mass[p],p))[:3]))
        self.head=tuple(sorted(set(p for a,b,p,h in rows if a<.33*seconds)))
        self.tail=tuple(sorted(set(p for a,b,p,h in rows if b>.68*seconds)))
        self.live=tuple(sorted(set(p for a,b,p,h in rows if seconds-b<.052)))
        self.top=max(self.peaks,default=None)
        self.at=tuple(sorted(mass))
        self.center=mean(self.peaks) if mass else None
        self.start=min([a for a,b,p,h in attacks],default=seconds)/seconds
        self.stop=max([b for a,b,p,h in rows],default=0)/seconds
        # Match melodic steps and returns. An ongoing upper part can cover a moving middle one.
        edges=[]
        for j,(a,b,p,h)in enumerate(rows):
            for k in range(j+1,len(rows)):
                t,u,m,_=rows[k]
                if t-a>.78:break
                if abs(p-m)>4 or m==p or t-a<.053 or not -.042<=t-b<=.165:continue
                edges.append((abs(t-b)+.014*abs(m-p),j,k))
        prev={};nxt={}
        for cost,j,k in sorted(edges):
            if j in nxt or k in prev:continue
            nxt[j]=k;prev[k]=j
        line=sorted((k,j)for k,j in prev.items())
        self.motion=tuple((rows[j][2],rows[k][2]) for k,j in line)
        self.lastdir=sign(self.motion[-1][1]-self.motion[-1][0]) if line else 0
        self.firstdir=sign(self.motion[0][1]-self.motion[0][0]) if line else 0
        self.lastmoving=self.motion[-1][-1] if line else None
        self.firstmoving=self.motion[0][0] if line else None
        self.heading=rank(self.peaks,self.firstmoving) if line else 0
        self.ending=rank(self.peaks,self.lastmoving) if line else 0
        self.rebound=any(j in prev and rows[prev[j]][2]==rows[k][2] for k,j in line)
        self.scale=any(j in prev and (rows[j][2]-rows[prev[j]][2])*(rows[k][2]-rows[j][2])>0
                       and max(abs(rows[j][2]-rows[prev[j]][2]),abs(rows[k][2]-rows[j][2]))<=2 for k,j in line)
        groups=[]
        for a,b,p,h in attacks:
            if not groups or a-groups[-1]>.065:groups.append(a)
        self.pattern=tuple(sorted(set(min(11,round(12*t/seconds))for t in groups if t>.14*seconds)))
        self.cells=tuple(1. if j in self.pattern else 0. for j in range(1,12))
        self.density=clip((len(groups)-1)/max(.65,quarters)/3)
        self.roll=clip((max([a for a,b,p,h in attacks if a<min(.21,.3*seconds)],default=0.)-
                        min([a for a,b,p,h in attacks if a<min(.21,.3*seconds)],default=0.))/.14)
        self.shape=(clip((len(attacks)-3)/3),clip((len(self.grip)-3)/2),self.density,
                    clip((self.start-.05)*4),clip((self.stop-.84)*3),self.roll,
                    clip((sum(b-a for a,b,p,h in rows)/seconds-2)/2),
                    clip(len(self.pattern)/3),float(bool(line)),float(self.rebound),float(self.scale),
                    self.ending,self.lastdir,clip((len(attacks)-len(set(z[2]for z in attacks)))/2))
    def json(self):
        return dict(grip=self.grip,main=self.peaks,tail=self.tail,live=self.live,motion=self.motion,
                    rebound=self.rebound,scale=self.scale,rhythm=self.pattern,role=self.role,bass=self.bass)

def shared(a,b):
    return len(set(a).intersection(b))/3
def near(a,b):
    return mean([clip(min(abs(x-y)for y in b)/8)for x in a]) if a and b else 0.
def within(a,b):
    return mean([float(any(0<abs(x-y)<=2 for y in b))for x in a])
def position(a,b):
    if not a or not b:return [0.]*14
    moves=[b[-1]-a[-1],b[0]-a[0],b[len(b)//2]-a[len(a)//2]]
    return [near(a,b),near(b,a),shared(a,b),within(a,b),abs(len(a)-len(b))/3,
            *[clip(abs(m)/8) for m in moves], *[float(0<abs(m)<3)for m in moves],
            float(moves[0]*moves[1]<0),float(moves[0]==moves[1]),
            clip(abs((a[-1]-a[0])-(b[-1]-b[0]))/9)]
def motion(a,c):
    x=a.lastmoving;y=c.firstmoving
    both=x is not None and y is not None
    a2=(c.head or c.peaks);d=min((abs(x-z)for z in a2),default=20)if x is not None else 20
    h=shared(a.live,c.head);ds=(y-x if both else 0)
    return [shared(a.tail,c.head),within(a.tail,c.head),near(a.tail,c.head),near(c.head,a.tail),
            shared(a.at,c.at),h,h*(1-c.start),float(d==0),float(d in (1,2)),float(d>4 and x is not None),
            float(both and abs(ds)<=2),float(both and abs(ds)>5),
            float(both and a.ending==c.heading),float(both and a.ending!=c.heading),
            a.lastdir*c.firstdir,sign(ds)*a.lastdir,float(both and ds==0),
            float(x is not None and x in a.live and x in c.head),
            float(y is not None and y in a.tail),float(y is not None and y in a.live),
            a.rebound*c.density,a.density*c.rebound,a.scale*c.rebound,
            a.rebound*c.scale, a.roll*c.density,a.density*c.roll,
            (a.stop-.7)*c.start,a.density*(c.start-.05),float(bool(a.motion))*shared(a.peaks,c.peaks)]
def compared(a,b):
    return [x*y for x,y in zip(a.shape,b.shape)]+[min(1,len(set(a.pattern)&set(b.pattern))/2),
            float(bool(a.pattern) and a.pattern==b.pattern),abs(a.density-b.density),
            abs(a.roll-b.roll),abs(a.stop-b.stop),abs(a.start-b.start),
            shared(a.peaks,b.peaks),near(a.peaks,b.peaks),within(a.peaks,b.peaks),
            clip(abs(a.center-b.center)/10)if a.center and b.center else 0.,
            float(bool(a.motion)and bool(b.motion) and a.ending==b.heading),
            a.lastdir*b.firstdir]
class Written:
    """A written destination is a set of possibilities, never performed notes."""
    def __init__(self,bass,role,pcs,required=()):
        self.bass=bass;self.role=role if role!='_' else '53'
        self.pcs=frozenset(pcs);self.required=frozenset(required)
    @classmethod
    def slot(cls,s):
        return cls(s.b,s.role,s.pcs,s.must)

def destinations(p,c,n):
    # All terms involving the next figure are interactions. A feature shared
    # by all rival takes cannot by itself identify one of them.
    if n is None:return [0.]*40
    direction=sign(n.bass-c.bass)
    def routes(m,pcs):
        return tuple(k for k in (0,-1,1,-2,2) if (m+k)%12 in pcs and m+k>n.bass)
    out=[]
    for j in (0,-1,1):
        if min(len(c.peaks),len(p.peaks))<=j or not c.peaks or not p.peaks:
            out.extend([0.]*8);continue
        a=p.peaks[j];b=c.peaks[j];d=sign(b-a);options=routes(b,n.pcs)
        out.extend([int(not d and 0 in options),int(d!=0 and 0 in options),
                    int(d!=0 and any(k*d>0 for k in options)),int(any(k*d<0 for k in options)),
                    int(d!=0 and a-b in options),int(0 in options and b in p.live),
                    int(any(k!=0 for k in routes(b,n.required)) and abs(b-a)<=2),
                    d*direction])
    x=p.lastmoving
    for keys in (c.tail,c.live):
        keep=mean([float(m%12 in n.pcs) for m in keys])
        step=mean([float(any(k for k in routes(m,n.pcs))) for m in keys])
        out.extend([p.density*keep,p.density*step,keep*shared(p.live,keys),
                    step*within(p.tail,keys),float(x in keys and x%12 in n.pcs)])
    moving=c.lastmoving
    options=routes(moving,n.pcs)if moving is not None else ()
    out.extend([p.lastdir*c.lastdir*direction, p.lastdir*int(any(k*c.lastdir>0 for k in options)),
                p.density*c.density*int(n.role==c.role),p.rebound*c.density*int(c.bass==n.bass),
                c.rebound*p.density*int(c.role==p.role==n.role),
                c.scale*shared(p.tail,c.head)*int(abs(n.bass-c.bass)<=2)])
    return out

class Prefix:
    """One past performance, one present proposal, one written destination."""
    def __init__(self,p,n):
        self.p=p;self.next=n
    def features(self,c):
        p=self.p
        if p is None:return [0.]*DIMS['three']
        simple=position(p.grip,c.grip)
        last=position(p.peaks,c.peaks)+motion(p,c)+compared(p,c)
        future=destinations(p,c,self.next)
        assert (len(simple),len(last),len(future))==(14,69,40)
        return simple+last+future

DIMS=dict(position=14,previous=83,three=123)
@lru_cache(None)
def weights():
    return json.loads((Path(__file__).parent/'models/continuation.json').read_text())

def score(prefix,c,which='selected'):
    if prefix.p is None or which=='off':return 0.
    bundle=weights()
    name=bundle['selected'] if which=='selected' else which
    w=bundle['fits'][name]['coefficients']
    return sum(v*x for v,x in zip(w,prefix.features(c)[:DIMS[name]],strict=True))
