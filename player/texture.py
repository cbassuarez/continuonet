"""Estimate texture and local leadership from keyboard contacts.

A clear cue is a melodic connection involving a structural key, while
another part is present. Vertical order is a feature, never the label.
"""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import json,math
import numpy as np

def clip(x,lim=1.):return min(lim,max(-lim,x))
def direction(x):return int(x>0)-int(x<0)
@dataclass(frozen=True)
class Written:
    b:int
    role:str
    pcs:tuple
    must:tuple
    d:float
    accent:bool
    @classmethod
    def slot(cls,s):
        return cls(s.b,'53' if s.role=='_' else s.role,tuple(s.pcs),tuple(s.must),s.d,s.beat==0)

@dataclass
class Heard:
    bass:int
    support:tuple
    paths:dict
    live:tuple
    cues:tuple
    held:tuple
    lead:int|None=None
    def line(self):
        return self.paths.get(self.lead,())
    def chosen(self,m):
        self.lead=m;return self

def listen(s,dt,notes,guide=None):
    """notes are (MIDI, start, end) relative to a single bass segment.
    Infer an anchor sonority from stable simultaneous contacts when no
    played structural anchors are provided. Use a contact at most once.
    """
    ns=sorted((max(0,x),min(dt,y),m,x<0)for m,x,y in notes if
              s.b<m<=90 and min(dt,y)-max(0,x)>=.018)
    if guide is None:
        # Sum dwell of each sounding combination instead of taking the
        # loudest instant in a roll. Ignore short transitional overlaps.
        changes=sorted(set(t for x,y,m,h in ns for t in (x,y)))
        masses={}
        for a,b in zip(changes,changes[1:]):
            keys=tuple(sorted({m for x,y,m,h in ns if x<=a and y>=b and m%12 in s.pcs
                               and y-x>=min(.095,.17*dt)}))
            if not keys:continue
            masses[keys]=masses.get(keys,0.)+(b-a)*(1.+.15*(a<.45*dt))
        support=max(masses,key=lambda k:(masses[k]*len(k)**.84,len(k),k),default=())
    else:
        support=tuple(sorted(set(guide)&{m for x,y,m,h in ns}))
    # Link a step to the nearest available release. A rolled chord or
    # two overlapping sustained chord tones cannot become a melodic cue.
    edges=[]
    for j,(a,b,p,h) in enumerate(ns):
        for k in range(j+1,len(ns)):
            t,u,m,z=ns[k]
            if t-a>1.95:break
            if z or t-a<.062 or not -.043<=t-b<=.151 or not 0<abs(p-m)<=2:continue
            if p in support and m in support:continue
            if min(u-t,b-a)<.047:continue
            edges.append((abs(t-b)+.009*abs(m-p),j,k))
    prev={};nxt={}
    for cost,j,k in sorted(edges):
        if j not in nxt and k not in prev:nxt[j]=k;prev[k]=j
    chains={m:[] for m in support};cues=[]
    for j in range(len(ns)):
        if j in prev:continue
        ids=[j]
        while ids[-1]in nxt:ids.append(nxt[ids[-1]])
        anchors={ns[k][2] for k in ids}&set(support)
        if len(anchors)!=1:continue
        home=next(iter(anchors))
        chains[home].extend(ids)
        if len(ids)==1:continue
        # Independent support during at least one melodic connection.
        if any(x<=ns[k][0]<y and p in support and p!=home
               for k in ids[1:] for x,y,p,h in ns):cues.append(home)
    paths={m:tuple(ns[k][2] for k in sorted(js))or(m,) for m,js in chains.items()}
    live=tuple(sorted({p for x,y,p,h in ns if dt-y<.045}))
    held=tuple(sorted({p for x,y,p,h in ns if h and y>=min(.09,.20*dt)}))
    cues=tuple(sorted(set(cues)))
    return Heard(s.b,support,paths,live,cues,held,cues[0]if len(cues)==1 else None)

def global_features(prev,s,t):
    # Tempo is withheld. Duration is the value on the page in quarter notes.
    f=[1.,clip(math.log2(s.d)/2),float(s.accent),clip((s.b-48)/10),
       len(s.must)/3,*(float(s.role==role)for role in ('6','7','4','64','65','43','42','9'))]
    if t is None:f.extend([0.]*5)
    else:
        f.extend([float(s.b==t.b),clip(abs(t.b-s.b)/7),len(set(s.pcs)&set(t.pcs))/3,
                  float(s.role==t.role),float(s.d>t.d)])
    if prev is None:return f,[0.]*12
    p=prev
    return f,[1.,*(float(len(p.support)==n)for n in (1,2,3)),float(len(p.support)>=4),
              float(p.lead is not None),min(len(p.live),4)/4,len(p.held)/4,
              float(p.bass==s.b),clip(abs(s.b-p.bass)/7),
              sum(m%12 in s.pcs for m in p.live)/4,
              sum(m%12 in s.pcs for m in p.support)/4]

def anchor_features(prev,s,t,keys,m):
    r=keys.index(m);n=len(keys)
    top=float(r==n-1);low=float(r==0);center=1-top-low
    left=clip((m-keys[r-1])/5) if r else 1.
    right=clip((keys[r+1]-m)/5) if r+1<n else 1.
    keep=bool(t and m%12 in t.pcs)
    step=bool(t and any((m+d)%12 in t.pcs for d in (-2,-1,1,2)))
    f=[top,low,float(n==2)*top,float(n>=4)*top,clip((m-67)/12),left,right,min(left,right),
       float(m%12 in s.must),float((m-s.b)%12==0),float((m-s.b)%12 in (3,4)),
       float((m-s.b)%12 in (8,9)),float(keep),float(step),float(keep and center),float(s.accent)*top]
    if prev is None or not prev.support:return f,[0.]*14
    p=prev
    dist=min(abs(m-z)for z in p.support)
    old=p.line()
    approach=m-old[-1] if old else None
    return f,[clip(dist/7),float(dist==0),float(dist in (1,2)),float(m in p.live),
              float(m in p.held),float(top and m in p.live),
              float(bool(old)and m==p.lead),float(approach==0),float(approach in (-2,-1,1,2)),
              clip(abs(approach)/8) if old else 0,float(bool(old) and m==keys[min(range(n),key=lambda i:abs(keys[i]-old[-1]))]),
              float(bool(old) and top),float(bool(old) and center),
              direction(approach)*direction(old[-1]-old[-2]) if len(old)>1 else 0.]

def features(head,prev,s,t,keys=()):
    if head=='lead':return [anchor_features(prev,s,t,keys,m) for m in keys]
    stat,past=global_features(prev,s,t)
    if head=='cue':
        stat+=[float(len(keys)==k) for k in (2,3,4)]
        stat+=[clip((keys[-1]-keys[0])/12),clip((keys[-1]-68)/10)]
        if prev:
            past+=[len(set(keys)&set(prev.live))/4,len(set(keys)&set(prev.support))/4]
        else:past+=[0.,0.]
    # Reference category is the first. The remaining classes have separate parameters.
    size=4 if head=='count' else 2
    def block(x,j):
        return [v if k==j else 0. for k in range(1,size)for v in x]
    return [(block(stat,j),block(past,j))for j in range(size)]

@lru_cache(None)
def load():
    return json.loads((Path(__file__).parent/'models/texture.json').read_text())

def probabilities(head,prev,s,t,keys=(),mode='selected'):
    if head=='lead' and len(keys)==1:return np.ones(1)
    model=load()['heads'][head]
    name=model['use'] if mode=='selected' else mode
    if name=='marginal':
        if head=='lead':return np.array([float(m==keys[-1]) for m in keys])
        return np.asarray(model['marginal'])
    w=np.asarray(model[name]['w'])
    x=np.array([a+b for a,b in features(head,prev,s,t,keys)])
    z=x[:,:len(w)]@w;z=np.exp(z-z.max());return z/z.sum()
