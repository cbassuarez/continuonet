"""Retrieve an earlier utterance at the instant a bar becomes due."""
import numpy as np
import choice9 as m
import variation,voicing8,memory8 as mm
from keybed import tick

MODES=('tuned','tuned_flat','tuned_before','live','uniform','constant','prefix_free','before')
def change(source,table,rng):
    notes=source.notes
    pitches=source.pitches
    code=np.array([np.sign(source.steps[-3]),source.rhythm[-1]%12==0,len(notes)>7])
    w=table[:,-1]*np.exp(-np.abs(table[:,:3]-code)@np.array([.85,.49,.46]))
    # Preserve the opening, draw a new ending from conditional interval pairs.
    a,b=table[:,3],table[:,4]
    shift=a+b
    mask=((a!=source.steps[-2])|(b!=source.steps[-1]))&(np.abs(shift)<=7)
    w=w*mask
    if not np.any(w):return notes
    idx=int(rng.choice(len(w),p=w/w.sum()))
    x=pitches[-3]+int(a[idx])
    return [*notes[:-2],(*notes[-2][:2],x),(*notes[-1][:2],x+int(b[idx]))]

class Player(variation.Player):
    def __init__(self,env,seed,mode,feel,adjustment=None,trace=None,edit=None):
        super().__init__(env,seed,mode,feel,0,None,edit)
        weights=m.weights()
        self.base=weights[mode] if mode in ('constant','prefix_free') else weights['live']
        self.mix=None
        if mode.startswith('tuned'):
            if adjustment is not None:adjustment,self.mix,self.bias=adjustment
            else:
                import json
                d=json.load(open('models/calibration9.json'))
                self.mix=d['mix'];self.bias=d['bias']
                adjustment=m.residual() if mode!='tuned_before' else 0
            self.constant=weights['constant']
        self.trace=trace
        if adjustment is None:adjustment=m.residual() if mode in ('live','uniform') else 0
        self.w=self.base+adjustment
        self.live=self.enabled

    def remember(self,kb,j):
        material=variation.heard(kb,j,self.env.qlen)
        row=m.causal(material,self.edges)
        self.history.append(row)
        self.log[j]['heard']=[c.raw for c in row]

    def compose(self,j,style,base,timing_seed):
        # One-pass prompts retain the keyboard policy and expressive clock.
        if not self.enabled:return super().compose(j,style,base,timing_seed)
        self.enabled=False
        super().compose(j,style,base,timing_seed)
        self.enabled=True
        if not base:
            base=variation.strands.line(0,self.env.qlen,np.random.default_rng(
                      np.random.SeedSequence([self.seed,47411,j])))
        self.donor=base
        self.local=[]
        return []

    def preceding(self,kb,j,k):
        if not k or self.mode=='prefix_free':return None
        start=tick(j*self.env.qlen+self.edges[k-1])
        end=tick(j*self.env.qlen+self.edges[k])
        seq=[(r['m'],(r['a']-start)/960,(min(end,r['u'])-start)/960)
             for r in kb.notes if r['hand']=='R' and r['a']<end and r['u']>start]
        return m.one(seq,0.,(end-start)/960)

    def advance(self,kb,j,first,seed,protect):
        env=self.env;offset=j*env.qlen
        t=env.sl[first].t-offset
        plan=self.log[-1]['choices'];i=len(plan)
        if i>=len(self.edges)-1 or self.edges[i]>t+1e-6:return self.local
        # A written figure may straddle a bar. Do not invent a new bass or
        # ask for a choice in the middle of the already committed event.
        while i+1<len(self.edges) and self.edges[i]<=t+1e-6:
            a,b=self.edges[i:i+2]
            bank=[r[i] for r in self.history]
            left=[r[i-1] for r in self.history] if i and self.mode!='prefix_free' else []
            if self.edit:bank=self.edit(j,i,list(bank))
            prev=self.preceding(kb,j,i)
            d=m.design(bank,i,len(self.edges)-1,env.cycles,left,prev)
            x,o,src,_=d
            p=m.probabilities(d,self.w,self.mode)
            if self.mix is not None:
                # Take the geometric mean of operation odds only. A variant
                # remains a choice of a particular earlier line.
                p=m.calibrated(p,d,self.constant,self.mix,self.bias,self.mode=='tuned_flat')
            if hasattr(kb.right,'link18'):
                p=kb.right.link18(p,src,o,plan,bank,left,prev)
            rng=np.random.default_rng(np.random.SeedSequence([self.seed,8253,j,i]))
            noise=rng.gumbel(size=(j+1,m.N))
            ix=int(np.argmax(np.log(p)+noise[src+1,o]))
            op=int(o[ix]);ptr=int(src[ix])
            if self.trace is not None:self.trace.append((d,ix,p,m.probabilities(d,self.base)))
            source=bank[ptr] if ptr>=0 else None
            donor=[(u-a,min(b,v)-a,q) for u,v,q in self.donor if a-1e-6<=u<b-1e-6]
            raw=change(source,m.weights()['tails'],rng) if op==6 else variation.material(op,source,donor,b-a)
            phrase=variation.tidy(raw,b-a)
            plan.append(dict(action=m.OPS[op],source=ptr if ptr>=0 else None,lag=j-ptr if ptr>=0 else None,
                prob=float(p[ix]),op_probs=np.bincount(o,weights=p,minlength=m.N).tolist(),
                source_prob=np.bincount(src+1,weights=p,minlength=j+1).tolist(),start=a,end=b,
                observed_previous=prev.raw if prev else None,source_notes=source.raw if source else [],
                decision_tick=tick(env.sl[first].t),proposed=phrase))
            self.local=[(tick(offset+a+u),tick(offset+a+v),q) for u,v,q in phrase]
            if b>t+1e-6 and phrase:
                last=first
                while (last+1<len(env.sl) and env.sl[last+1].t<offset+b-1e-6):last+=1
                voicing8.refine(env,kb,j,[(u+a,v+a,q) for u,v,q in phrase],seed,protect,window=(first,last,i))
            i+=1
        return self.local
