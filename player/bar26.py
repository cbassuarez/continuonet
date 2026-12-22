"""Metrical shape of a completed upper part and autoregressive rhythm model.

Symbols encode onsets within a beat. A held note and an empty part both have
no attack. Complete observed shapes can compete as proposals for the next bar.
"""
from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
import json,math
from pathlib import Path
import numpy as np

N=17
OTHER=N-1
CODES=np.eye(N,dtype=float)
ZERO=np.zeros(N)
ACTIVITY=np.array([i.bit_count() if i<16 else 3 for i in range(N)])/4.
SIMPLE=np.array([i in (0,1,4,5)for i in range(N)],float)
def mask(points):
    out=0
    for t in points:
        i=int(round(t*4))
        if not 0<=i<=3 or abs(4*t-i)>.01 or (1<<i)&out:return OTHER
        out|=1<<i
    return out

def melody(groups):
    """Pick a connected path through real attacks. No pitch from a tie or a silent voice."""
    if not groups:return ()
    states={None:(0.,())}
    for t,options in groups:
        top=max(options)
        later={}
        for key,weight in sorted(options.items()):
            def extend(p,score,contour):
                jump=0 if p is None else abs(key-p)
                cost=.12*jump+.3*max(0,jump-4)+.6*int(p==key)+.018*(top-key)
                return (score+cost-weight,contour+(key,))
            later[key]=min(extend(p,*v)for p,v in states.items())
        states=later
    return min(states.values())[1]

@dataclass(frozen=True)
class Bar:
    beats:int
    shape:tuple
    offsets:tuple
    keys:tuple

    def contour(self):
        return tuple(p-self.keys[0] for p in self.keys)

    def possible(self):
        # A fine or ternary body is evidence for activity. Leave its actual
        # execution to the dedicated ornament path. Never thin its attacks.
        return (OTHER not in self.shape and
                all(0<abs(a-b)<=7 for a,b in zip(self.keys,self.keys[1:])) and
                (not self.keys or max(self.keys)-min(self.keys)<=12))

    def notes(self):
        # Durations are derived anew on this pulse. Source releases, clipped
        # grace notes and the residues of a rejected attack cannot enter.
        return tuple(zip(self.offsets,self.offsets[1:]+(self.beats,),self.keys))

def encode(beats,options,fine=()):
    groups=sorted((t,p)for t,p in options.items() if 0<=t<beats and p)
    offsets=tuple(t for t,p in groups)
    shape=tuple(OTHER if j in fine else mask(t-j for t in offsets if j<=t<j+1)for j in range(beats))
    return Bar(beats,shape,offsets,melody(groups))

def written(beats,entries):
    options=defaultdict(dict)
    for m,a,b in entries:
        if 0<=a<beats:options[round(a*96)/96][m]=0.
    return encode(beats,options)

def performed(notes,start,beats,slots):
    """Read completed physical contacts. Merge the fingers of a grip.

    Ignore lingering common tones, never infer an attack at a cut. Mark
    unresolved dense pulses as OTHER. A played roll can condition a future
    attack but cannot turn into a string of neighboring sixteenths.
    """
    at=defaultdict(dict);fine=set();occupied=set()
    for n in notes:
        if n['hand']!='R' or not start<=n['a']<start+960*beats:continue
        t=(n['a']-start)/960
        slot=slots[n['i']].t-start/960
        kind=n['kind']
        part=kind=='strand' or kind.startswith('diminution-')
        grip=kind in ('spread','place','resolution','support') and 0<=t-slot<.42
        if grip and slot>=0:t=slot
        pos=round(t*4)*.25
        # The final off-grid note is evidence of a subdivision, never
        # silently transported to the next bar.
        si=math.floor(t)
        if pos>=beats or abs(t-pos)>.113:
            fine.add(si)
            if pos>=beats:continue
        if not grip:
            if pos in occupied:fine.add(si)
            occupied.add(pos)
        m=int(n['m'])
        at[pos][m]=max(at[pos].get(m,0.),.65*part+.12*(not grip))
    return encode(beats,at,fine)

def code(y):return ZERO if y is None else CODES[y]
def mean_code(seq):return sum((CODES[i]for i in seq),ZERO)/max(len(seq),1)
def match(a,b):
    return sum(x==y for x,y in zip(a,b))/len(a) if a and b and len(a)==len(b) else 0.
def summarize(shape):
    return (len(shape)>0,sum(ACTIVITY[v]for v in shape)/max(1,len(shape)),
            sum(SIMPLE[v]for v in shape)/max(1,len(shape)),
            len(set(shape))==1)
def features(mode,k,total,j,beats,prefix,previous,past,left):
    """Only the current proposed prefix, earlier bars actually played and
    the local meter reach this conditional. No future notes or total passes.
    """
    h=len(prefix)
    assert h<beats
    x=[1.]
    if mode=='constant':return x
    x.extend((beats==4,h==0,h==beats-1,h==1,k==0,k==total-1,
              h==0 and k==0,h==beats-1 and k==total-1,j==0))
    if mode=='clock':return x
    before=tuple(previous)+tuple(prefix)
    last=before[-1] if before else None
    now=previous[h] if previous else None
    twice=before[-2] if len(before)>=2 else None
    same=last is not None and last==twice
    x.extend(code(last));x.extend(code(twice));x.extend(code(now))
    x.extend(mean_code(previous));x.extend(summarize(previous))
    x.extend(summarize(prefix))
    x.extend(code(last)*int(same))
    x.extend(code(now)*match(prefix,previous[:h]))
    if mode=='local':return x
    old=past[-1] if past else ()
    parallel=old[h] if old else None
    x.extend(code(parallel));x.extend(code(old[h-1]if h and old else None))
    x.extend(mean_code(old));x.extend(summarize(old))
    x.extend(code(parallel)*match(prefix,old[:h]))
    x.extend(code(parallel)*match(previous,left[-1]if left else ()))
    if mode=='recent':return x
    if mode!='memory':raise ValueError('unknown bar model')
    older=past[:-1]
    x.extend(code(older[-1][h]if older else None))
    x.extend(mean_code([a[h]for a in older]))
    x.extend(mean_code([a[h]for a in older if h and tuple(prefix)==tuple(a[:h])]))
    x.extend(mean_code([a[h]for a,b in zip(older,left) if previous and tuple(previous)==tuple(b)]))
    x.extend((bool(older),min(4,len(older))/4.))
    return x

def probabilities(x,w):
    z=np.asarray(x)@np.asarray(w)
    q=np.exp(z-z.max(axis=-1,keepdims=True))
    return q/q.sum(axis=-1,keepdims=True)

@lru_cache(None)
def policy():
    return json.loads(Path(__file__).with_name('models').joinpath('bar26.json').read_bytes())

def joint(w,mode,k,total,j,beats,previous,past,left,shapes):
    # Share each queried prefix between all continuations of that prefix.
    prefixes={s[:i] for s in shapes for i in range(beats)}
    order=sorted(prefixes)
    X=[features(mode,k,total,j,beats,h,previous,past,left)for h in order]
    logp=dict(zip(order,np.log(probabilities(X,w))))
    return np.array([sum(logp[s[:i]][s[i]] for i in range(beats)) for s in shapes])
