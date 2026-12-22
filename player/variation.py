"""A new variation is a sequence of decisions over a bank of played bars."""
from functools import lru_cache
from pathlib import Path
import math,json
import numpy as np
import memory8 as mm
import rhythm,strands
from keybed import tick

@lru_cache(None)
def residual():
    return np.load('models/variation.npz',allow_pickle=False)['adjustment']

def heard(kb,j,q):
    base=tick(q*j);end=tick(q*(j+1))
    return [(n['m'],(n['a']-base)/960,(min(n['u'],end)-base)/960)
            for n in kb.notes if n['hand']=='R' and n['a']<end and n['u']>base]

def material(op,source,donor,length):
    if op==0:return []
    if op==1:return donor
    n=source.notes
    pitches=source.pitches
    grid=n
    if op==3:
        # Keep the placing of attacks, write a different answer above them.
        if len(donor)>1:
            alt=[r[2] for r in donor]
            pitches=[alt[i%len(alt)] for i in range(len(n))]
        else:pitches=[2*n[0][2]-p for p in pitches]
    if op==4:
        # Change the rhythm while keeping the source's sequence of intervals.
        # Rank-transfer donor durations to the number of source notes.
        weights=[b[0]-a[0] for a,b in zip(donor,donor[1:])]
        if len(weights)<2 or max(weights)-min(weights)<.04:
            weights=[1.5,.5,1.,1.]
        d=[weights[i%len(weights)] for i in range(len(n))]
        t=0.;grid=[]
        for w in d:
            u=t+length*w/sum(d)
            grid.append((t,u,0));t=u
    if op==5:pitches=[2*n[0][2]-p for p in pitches]
    return [(a,b,p) for (a,b,_),p in zip(grid,pitches)]

def tidy(line,length):
    out=[]
    for i,(a,b,p) in enumerate(line):
        end=line[i+1][0] if i+1<len(line) else length
        if a+.06>=end:continue
        out.append((a,min(end,max(a+.061,b)),int(p)))
    return out

class Player:
    def __init__(self,env,seed,mode,feel,adjustment=None,trace=None,edit=None):
        self.env=env;self.seed=seed;self.mode=mode;self.feel=feel;self.edit=edit
        self.base=mm.weights()
        if mode=='transfer':
            self.base=np.load('studies/repeats/tavern/dense.npz',allow_pickle=False)['bc']
            if adjustment is None:adjustment=0
        self.w=self.base+(residual() if adjustment is None else adjustment)
        import pulse9
        self.micro9=pulse9.Player() if env.guarded else None
        self.live=False
        self.edges=mm.cuts(env.qlen,env.meter)
        self.history=[];self.log=[];self.previous=None;self.trace=trace
        self.guards=sorted({s.t for s in env.sl if s.cycle==0 and s.t<env.qlen})
        self.cells={}
        self.enabled=env.cycles>1 and mode!='off'

    def remember(self,kb,j):
        line=heard(kb,j,self.env.qlen)
        cells=mm.segment(line,self.edges)
        self.history.append(cells)
        self.log[j]['heard']=[c.raw for c in cells]

    def compose(self,j,style,base,timing_seed):
        env=self.env
        rng=np.random.default_rng(np.random.SeedSequence([self.seed,47411,j]))
        if self.enabled and not base:
            base=strands.line(0,env.qlen,rng)
        plan=[]
        composed=[]
        previous,link=0,-1
        if self.enabled:
            for k,(a,b) in enumerate(zip(self.edges,self.edges[1:])):
                # Interventions change the retrieved memory only. They cannot
                # change the already played notes or the intervening states.
                bank=[row[k] for row in self.history]
                if self.edit is not None:
                    bank=self.edit(j,k,list(bank))
                if self.mode=='recent':
                    bank=[mm.cell([],c.q) for c in bank[:-1]]+bank[-1:]
                if self.mode=='shuffle' and j>=3:
                    bank=[row[(k+1)%len(row)] for row in self.history[:-1]]+bank[-1:]
                design=mm.design(bank,k,len(self.edges)-1,env.cycles,previous,link)
                x,o,src,_=design
                z=mm.logits(design,self.w)
                # Consume noise by operation and source age even when the
                # action set shrinks. Match samples between ablations.
                noise=rng.gumbel(size=(j+1,mm.N))
                ix=int(np.argmax(z+noise[src+1,o]))
                op=int(o[ix]);ptr=int(src[ix])
                old=bank[ptr] if ptr>=0 else None
                if self.trace is not None:
                    self.trace.append((design,ix,mm.soft(z),mm.soft(mm.logits(design,self.base))))
                donor=[(t-a,min(b,u)-a,p) for t,u,p in base if a-1e-6<=t<b-1e-6]
                # Re-articulate short light notes at their current phrase pace.
                phrase=material(op,old,donor,b-a)
                composed.extend((t+a,u+a,p) for t,u,p in tidy(phrase,b-a))
                previous,link=op,ptr
                probs=mm.soft(z);op_prob=np.bincount(o,weights=probs,minlength=mm.N)
                plan.append(dict(action=mm.OPS[op],source=ptr if ptr>=0 else None,
                        lag=j-ptr if ptr>=0 else None,prob=float(probs[ix]),op_probs=op_prob.tolist(),
                        start=a,end=b,source_notes=old.raw if old else []))
        else:composed=base
        # Choose a persistent pulse tendency once per pass. Pair eligibility
        # is tested later, only after the pitch path is actually known.
        self.timing_rng=np.random.default_rng(np.random.SeedSequence([int(timing_seed),6864]))
        _,diag=rhythm.shape([],env.qlen,env.bpm,self.timing_rng,mode=self.feel,meter=env.meter,
                            previous=self.previous)
        diag['residual']=self.previous.get('residual',0.) if self.previous else 0.
        self.previous=diag
        self.log.append(dict(pass_index=j,choices=plan,timing=diag))
        return tidy(composed,env.qlen)

    def place(self,t,d,kb,on,gate,strand,start):
        record=self.log[-1];diag=self.previous;env=self.env
        base=tick(record['pass_index']*env.qlen)
        if t-base>=tick(env.qlen):return on,gate
        # Do not treat a finger carried from the previous bass as the first
        # of two articulated notes. All following figures use the live pulse.
        skip=int(start)
        a=[(t+x-base)/960 for x in on]
        motion=[(s,min((t+min(d,u)-base)/960,a[j+1] if j+1<len(a) else env.qlen),m)
                for j,(s,u,m) in enumerate(zip(a,gate,strand)) if j>=skip]
        mode=self.feel if self.feel!='auto' else ('inegal' if diag['feel'] else 'micro')
        fn=self.micro9.shape if self.micro9 else rhythm.shape
        args={'kb':kb,'base':base} if self.micro9 else {}
        timed,info=fn(motion,env.qlen,60000000/kb.mpb,self.timing_rng,mode=mode,
                     meter=env.meter,previous=diag,boundaries=self.guards,**args)
        diag['pairs'].extend(info['pairs'])
        for f in ('eligible','unequal','moved'):diag[f]+=info[f]
        if 'residual' in info:diag['residual']=info['residual']
        for j,(s,u,p) in enumerate(timed,skip):
            on[j]=tick(s)+base-t
            gate[j]=tick(u)+base-t
        return on,gate
