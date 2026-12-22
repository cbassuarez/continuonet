"""Offer one metrically complete keyboard idea from the prior just played.

Only the local conditional passed the independent-source check. Neither an
old operation table nor a historical performance of a later piano variation
is a source of proposals here. All readings keep the inherited keyboard
realizer, timing, grip, cadence, omission, safety and scoring layers.
"""
from collections import defaultdict
from functools import lru_cache
import numpy as np
import bar26 as bars
import variation,memory8,rhythm,pulse9
from keybed import tick

MODES=('local','unheard','pulse','open','layered')
def pool(beats,cuts,shortest):
    return _pool(beats,tuple(cuts),round(shortest,5))
@lru_cache(maxsize=256)
def _pool(beats,cuts,shortest):
    byshape=defaultdict(lambda:defaultdict(list))
    for tok in bars.policy()['library']:
        s=tuple(tok['shape'])
        if len(s)!=beats:continue
        offsets=tuple(tok['offsets'])
        # A tied voice is handled by the player. A new moving figure must
        # have a real onset on that segment, without shifting late entries
        # or dropping alternates to make a subdivision fit.
        valid=True
        for a,b in zip(cuts,cuts[1:]):
            run=tuple(t for t in offsets if a<=t<b)
            if run and (run[0]!=a or any(y-x<shortest for x,y in zip(run,run[1:]+(b,)))):
                valid=False;break
        if valid:byshape[s][tok['author']].append(tok)
    return dict(byshape)

@lru_cache(maxsize=4096)
def logits(model,position,total,first,beats,previous,shapes):
    n=total-1 if position==total-1 else 0 if not position else 1
    if model=='pulse':
        # An inexpensive same-rhythm preference. If a rhythm is absent,
        # the even half-beat is the reference. No learned terms.
        goal=previous if previous in shapes else (5,)*beats
        return np.array([-2.4*sum(i!=j for i,j in zip(z,goal)) for z in shapes])
    left=() if model=='unheard' else previous
    w=np.asarray(bars.policy()['local'])
    return bars.joint(w,'local',n,total,int(not first),beats,left,(),(),shapes)

def choose(beats,stops,shortest,heard,mode,seed,j,k,total):
    menus=pool(beats,tuple(stops),shortest)
    if not menus:return None,dict(available=0)
    shapes=tuple(sorted(menus))
    previous=heard.shape if heard is not None else ()
    z=logits(mode,k,total,not j,beats,previous,shapes)
    p=np.exp(z-z.max());p/=p.sum()
    rng=np.random.default_rng(np.random.SeedSequence([seed,26185,j,k]))
    # Equal random keys for equal proposal inventories. The number of
    # pitches and the number of copies of a tune cannot inflate its rhythm.
    selection=int(np.argmax(z+rng.gumbel(size=len(p))))
    shape=shapes[selection]
    authors=menus[shape]
    author=sorted(authors)[int(rng.integers(len(authors)))]
    options=authors[author]
    token=options[int(rng.integers(len(options)))]
    line=bars.Bar(beats,shape,tuple(token['offsets']),tuple(token['contour']))
    return line,dict(available=len(shapes),prob=float(p[selection]),shape=shape,
               lead_source=[token[q]for q in ('work','part','turn','bar')],composer=author)

class Player(variation.Player):
    period26=True
    def __init__(self,env,seed,mode,feel,adjustment=None,trace=None,edit=None):
        self.env=env;self.seed=int(seed);self.mode=env.bar26;self.feel=feel
        if mode!='tuned' or adjustment is not None or trace is not None or edit is not None:
            raise ValueError('Legacy memory options cannot be combined with this bar model')
        # variation.Player.place contains the unchanged timing interface.
        # The disabled composer below sets just the pass tendency and RNG.
        self.enabled=False;self.live=True
        self.micro9=pulse9.Player() if env.guarded else None
        self.edges=memory8.cuts(env.qlen,env.meter)
        self.history=[];self.log=[];self.previous=None
        self.guards=sorted({s.t for s in env.sl if s.cycle==0 and s.t<env.qlen})
        self.cells={};self.local=[]
        self.period26=True

    def compose(self,j,style,base,timing_seed):
        self.local=[]
        return super().compose(j,style,[],timing_seed)

    def spare(self,index):
        s=self.env.sl[index]
        if self.mode in ('open','layered') or s.cycle>=self.env.cycles:return False
        if hasattr(s,'approach') or s.part or self.env.leave[index] or self.env.enter[index]:return False
        choices=self.log[s.cycle]['choices']
        return bool(choices and 'shape'in choices[-1] and not choices[-1]['proposed'])

    def completed(self,kb,j,i):
        a,b=self.edges[i:i+2];n=int(b-a)
        if n not in (3,4) or abs(n-(b-a))>1e-6:return None
        return bars.performed(kb.notes,tick(j*self.env.qlen+a),n,self.env.sl)

    def remember(self,kb,j):
        row=[self.completed(kb,j,i)for i in range(len(self.edges)-1)]
        self.history.append(row)
        self.log[j]['heard']=[dict(shape=r.shape,offsets=r.offsets,keys=r.keys)if r else None for r in row]

    def advance(self,kb,j,first,seed,protect):
        e=self.env;offset=j*e.qlen;t=e.sl[first].t-offset
        plan=self.log[j]['choices'];i=len(plan);total=len(self.edges)-1
        while i<total and self.edges[i]<=t+1e-6:
            a,b=self.edges[i:i+2];beats=round(b-a)
            prev=self.completed(kb,j,i-1) if i else None
            line=None;stats={};phrase=[]
            if (beats in (3,4) and abs(b-a-beats)<1e-6 and abs(t-a)<1e-6):
                stops=[g-a for g in self.guards if a<=g<b]+[b-a]
                shortest=.115*max(e.bpm/60,1.e6/kb.mpb)
                line,stats=choose(beats,stops,shortest,prev,self.mode,self.seed,j,i,total)
                if line is not None:
                    phrase=list(line.notes())
            plan.append(dict(start=a,end=b,source=None,lag=None,source_notes=[],
                       action='metric'if phrase else 'release',proposed=phrase,
                       observed_previous=prev.shape if prev is not None else (),
                       decision_tick=tick(e.sl[first].t),**stats))
            self.local=[(tick(offset+a+x),tick(offset+a+u),p)for x,u,p in phrase]
            i+=1
        return self.local
