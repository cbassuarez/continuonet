"""Scalar diminution, inflection choice and execution in one feedback loop."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
from statistics import median
import math,json
import numpy as np
import voice12,voice11,scale13,inflect13 as inf,feather13
from keybed import tick,MS
from figures import Slot

AXES=('more space clipping reply through idle final prepare near return_line long_line '
      'scalar direct internal direction after_step offsets expand anticipate turnback '
      'lean bite shake compound curve depart duration ornament repeat recollect '
      'cadence inner_echo contrast late hold_quiet agile accompany alternate lean_time '
      'speed speed_room speed_cad speed_fast speed_recent speed_active speed_slow '
      'speed_turn speed_ornament speed_scalar speed_unfold revive transfer recolor old_step').split()
def vector(**params):return [float(params.get(k,0)) for k in AXES]
@lru_cache(1)
def weights():
    d=json.loads(Path('models/policy13.json').read_text())
    assert d['axes']==AXES
    return np.array(d['weights'])
def trim(x,l,h):return min(h,max(l,x))
@lru_cache(32768)
def supplied(bass,b,beat,d,sig,pcs,must,degrees,m,dest,valid,tempo,bind,return_home,reserve,following):
    # Retain unmodified old candidates and their order, then add the
    # envelopes that are shaped specifically for scalar movement.
    s=Slot(b,bass,0.,d,0,0,'_','_',pcs,must,dict(degrees),sig,beat)
    earlier=voice12.patterns(bass,b,beat,d,sig,pcs,must,degrees,m,dest,
          tuple((k,p) for k,p in valid if abs(k)<=4),tempo,bind,return_home,reserve,following)
    more=scale13.options(s,m,dest,dict(valid),d*tempo,can_bind=bind,
          must_return=return_home,reserved=reserve,following=following,limit=7)
    return earlier+more

def fit_gaps(raw,target,minimum,maximum):
    """Allocate a fixed budget to a curve while pinning constrained notes."""
    if sum(minimum)>target+1e-9 or sum(maximum)<target-1e-9:return None
    low=0.;high=max(maximum)/min(raw)+1.
    for _ in range(24):
        m=(low+high)*.5
        if sum(trim(m*v,a,b) for v,a,b in zip(raw,minimum,maximum))<target:low=m
        else:high=m
    return [trim((low+high)*.5*v,a,b) for v,a,b in zip(raw,minimum,maximum)]

class Player(voice12.Player):
    def __init__(self,env,kb,seed,mode,*,tune=None,trace13=None,draw13=None,scalar=True,
          variety=True,feather=True,macro=True,block_scale=(),level=(),forget_speed=(),omit_cell=(),revival=True,**kw):
        super().__init__(env,kb,seed,mode,**kw)
        self.scalar=scalar;self.variety=variety;self.macro=macro;self.feather=feather
        self.reach=7 if scalar else 4
        self.patterns=supplied if scalar else voice12.patterns
        self.theta13=weights() if tune is None else np.asarray(tune)
        self.draw13=seed if draw13 is None else draw13;self.trace13=trace13
        self.block_scale=set(block_scale);self.level=set(level);self.forget_speed=set(forget_speed)
        self.omit_cell=set(map(tuple,omit_cell));self.revival=revival
        self.clock13={};self.remember13=[];self.index13={};self.feel13=None
        self.X13={};self.last13=None
    def start(self,i):
        super().start(i)
        self.X13={}
        self.log[-1]['clock13']=self.clock13
        self.last13=next((x for x in reversed(self.remember13[-4:]) if i-x['i']<=4),None)
        s=self.env.sl[i]
        self.old13=self.index13.get(s.local,[])
        self.active13=sum(len(x['keys'])-1 for x in self.remember13[-3:] if i-x['i']<=2)
        self.stats13=None
    def hear(self,i):
        super().hear(i)
        row=self.log[-1];kb=self.kb
        # Read attacks from committed keys. Never count a held key at a cut.
        seq=[]
        for r,part in enumerate(row['strikes']):
            if len(part)<2:continue
            ps=tuple(q[0] for q in part)
            delta=[(b-a)for a,b in zip(ps,ps[1:])]
            if not delta or any(abs(z)>4 or z==0 for z in delta):continue
            steps=[0]
            for z in delta:steps.append(steps[-1]+(1 if z>0 else -1)*(1+int(abs(z)>2)))
            if ps[0]%12 not in self.env.sl[i].pcs and ps[1]%12 in self.env.sl[i].pcs:
                steps=[a-steps[1] for a in steps]
            gaps=[kb.sec(y[1]-x[1]) for x,y in zip(part,part[1:])]
            core=[v for v in gaps if .055<=v<=.32]
            if not core:continue
            item=dict(i=i,rank=r,shape=inf.label(tuple(steps)),keys=ps,direction=1 if delta[-1]>0 else -1,
                      last=ps[-1],speed=median(core),gaps=gaps)
            seq.append(item)
        row['heard13']=seq
        if seq:
            self.remember13.extend(seq)
            self.index13.setdefault(self.env.sl[i].local,[]).extend(seq)
        if row.get('steps'):
            path=tuple(row['steps'])
            row.update(inflection=inf.label(path),scalar_span=inf.run(path),
                       support13=inf.model()['examples'].get(path,(0,0)))
    def adjust(self,i,tag,base,ctx):
        x=np.asarray(ctx,dtype=float);b=np.asarray(base,dtype=float)
        z=b+x@self.theta13
        rng=np.random.default_rng([self.draw13,13,i,tag,718])
        j=int(np.argmax(z+rng.gumbel(size=len(z))))
        if self.trace13 is not None and len(b)>1:
            self.trace13.append((x,j,voice12.meter12.soft(z),voice12.meter12.soft(b)))
        return j
    def choose12(self,i,j,base,X):
        ctx=self.X13.get(10+j)
        if ctx is None:return super().choose12(i,j,base,X)
        return self.adjust(i,10+j,np.asarray(base)+np.asarray(X)@self.w12,ctx)
    def decide(self,i,head,base,x):
        if head not in self.X13:return super().decide(i,head,base,x)
        return self.adjust(i,head,np.asarray(base)+np.asarray(x)@self.theta,self.X13[head])
    def prior13(self,i):
        if self.stats13 is None:
            s,n=self.env.sl[i:i+2];prev=self.last13
            self.stats13=inf.prior(self.kb.sec(self.b-self.a),self.kb.mpb/1e6,s.beat==0,s.b,n.b-s.b,
                                       prev['shape'] if prev else None)
        return self.stats13
    def bias13(self,i,base,cands):
        s=self.env.sl[i]
        avail=any(inf.run(tuple(c['source']['steps']))>=4 and c['bind'] for c in cands)
        clip=self.active13>=5;busy=self.last13 is not None
        z=base.copy()
        z[1]+=.34*avail-.42-.50*clip
        if self.spacing:
            p=self.log[-1].get('late_probability',.5)
            z[1]-=.46+.95*(1.-p)
            z[2]+=.57*(1.-p)

        z[2]+=.20*clip
        self.X13[10]=[vector(ornament=.5),vector(more=1,space=min(1,s.d-1),clipping=clip,through=avail,
                 idle=not busy,reply=busy,final=hasattr(s,'approach'),accompany=self.env.cycles==1),
                 vector(hold_quiet=1,late=clip,prepare=hasattr(s,'arrival'))]
        return z
    def retrieve13(self,i):
        # Look for an earlier rhythm at this position in the ground. The
        # third key may have arrived on the following bass. No predictions.
        bank={}
        if not self.revival or self.depth<2 or i in self.hide_rhythm:return bank
        s=self.env.sl[i]
        for group in self.rhythms.get(s.local,[])[-12:]:
            for old in group:
                j=old['slot'];r=old['rank'];ts=old['ticks'];ks=old['keys']
                then=self.env.sl[j];lag=s.cycle-then.cycle
                if lag<3 or (i,j,r) in self.omit_cell:continue
                for k in range(len(ts)-2):
                    ps=ks[k:k+3];a,b,c=ts[k:k+3]
                    if len(set(ps))<3 or not 207<=c-a<=1130 or min(b-a,c-b)<70:continue
                    if abs(ps[1]-ps[0])>4 or abs(ps[2]-ps[1])>2:continue
                    bank.setdefault(voice12.contour(ps),[]).append(dict(slot=j,rank=r,offset=k,
                        lag=lag,keys=ps,phase=a-tick(then.t),length=c-a,split=(b-a)/(c-a)))
        return bank
    def match13(self,c,bank):
        if not bank or 'twice' in c:return None
        ps=c['keys'];ts=(c['a'],*c['attack'][1:])
        best=None;score=0.
        for k in range(int(c['previously']),len(ts)-2):
            part=ps[k:k+3];a,b,d=ts[k:k+3]
            if len(set(part))<3 or abs(part[1]-part[0])>4 or abs(part[2]-part[1])>2:continue
            for ref in bank.get(voice12.contour(part),()):
                phase=abs(ref['phase']-(a-self.a));width=abs(math.log((d-a)/ref['length']))
                split=abs((b-a)/(d-a)-ref['split'])
                if phase>130 or width>.157 or split>.14:continue
                v=1.55-phase/290.-width-1.4*split+.23*(ref['keys']!=part)+.15*(ref['rank']!=c['rank'])
                if v>score:best=dict(ref,at=k,similarity=v);score=v
        return best
    def restore13(self,c,timing):
        # Borrow just the split of two gaps. Preserve the new line's ends,
        # its pickup, the clock, and the rest of its independent timing.
        ref=c['revive'];k=ref['at'];s=self.env.sl[self.log[-1]['slot']]
        out=list(timing['on']);lifts=list(timing['off'])
        if self.kb.memory.feel in ('straight','inegal') or timing['unequal']:return timing
        a,b,d=out[k:k+3]
        if k==0:a=self.kb.sec(c['a']-self.a)
        mid=.82*(a+ref['split']*(d-a))+.18*b
        if min(mid-a,d-mid)<.091 or abs(mid-b)>.074:return timing
        if abs(math.log((d-a)/self.kb.sec(ref['length'])))>.18:return timing
        for p,g in zip(c['keys'][k:k+2],(mid-a,d-mid)):
            if p%12 not in s.pcs and g>.181:return timing
        lifts[k]+=mid-b
        if lifts[k]-a<.048 or lifts[k+1]-mid<.048:return timing
        out[k+1]=mid
        t=dict(timing,on=out,off=lifts,retrieved=dict(ref,previous=b,played=mid))
        if 'feather' in timing:
            f=timing['feather'];u=out[f['active_start']:]
            t['feather']=dict(f,applied=[b-a for a,b in zip(u,u[1:])])
        if timing['pairs']:
            pair=timing['pairs'][-1]
            if pair['i']==k:
                state=dict(timing['state'])
                state['residual']+=(mid-b)/(pair['end']-pair['start']);t['state']=state
        return t
    def mass13(self,i,masses,cands):
        prior=self.prior13(i);s=self.env.sl[i];prev=self.last13
        names=[inf.label(tuple(c['source']['steps'])) for c in cands]
        families=Counter(names);bank=self.retrieve13(i)
        ctx=[];out=[];blocked=[];lengths=[]
        for j,(c,name,z) in enumerate(zip(cands,names,masses)):
            f=c['source'];ps=c['keys'];r=c['rank'];n=len(ps);bound=c['bind']
            span=inf.run(tuple(f['steps']));run=span>=4
            lengths.append(span)
            aim=abs(self.env.path[i+1][r]-ps[0])
            lead=(span>=3 and bound and all(abs(u-v)<=2 for u,v in zip(ps[-3:],ps[-2:])))
            follow=prev is not None and prev['rank']==r and i==prev['i']+1 and abs(prev['last']-ps[0])<=2
            direction=1 if ps[1]>ps[0] else -1
            sustain=follow and direction==prev['direction']
            answer=bool(prev and prev['rank']!=r and prev['shape']==name)
            repeat=bool(prev and prev['rank']==r and ps[:3]==prev['keys'][:3])
            past=any(t['shape']==name and i-t['i']>self.env.n for t in self.old13[-5:])
            # Choose the function before counting the number of fingerings.
            if self.variety:
                z+=.24*math.log(.014+prior[name])-.30*math.log(families[name])
                if name in ('turn','inverse_turn','shake_exit'):z+=1.02
                if c['previously'] and not bound:z-=.34
            if self.scalar:
                z+=.47*lead+.70*sustain+.27*past+.35*answer-.79*repeat
                if run:
                    pp=f.get('scale_probability',.36)
                    z+=.64+.38*math.log(pp/(1.-pp))+.54*(span>=5)+.48*(bound and aim>=4)
                    z-=.69*c['other']+.35*bool(self.active13>=5)+.31*(self.env.cycles==1)
                if span==3 and aim in (3,4) and bound:z+=.58
            ref=self.match13(c,bank)
            if ref:
                c['revive']=ref
                z+=1.38*ref['similarity']
            if i in self.block_scale and (run or lead):blocked.append(j)
            ctx.append(vector(revive=bool(ref),transfer=bool(ref and ref['rank']!=r),
                recolor=bool(ref and ref['keys']!=ps[ref['at']:ref['at']+3]),old_step=bool(ref and run),near=lead,return_line=past,long_line=span>=5,scalar=run,direct=run and aim>=4,
                internal=run and r<2,direction=run*direction,after_step=sustain,offsets=run and c['skip']>0,
                expand=run and bool(prev) and len(prev['keys'])<n,anticipate=run and bound,
                turnback=run and span<n,repeat=repeat,inner_echo=answer,alternate=follow and not sustain,
                curve=name in ('turn','inverse_turn'),agile=run and self.active13>=5))
            out.append(z)
        if len(blocked)<len(out):
            for j in blocked:out[j]=-1.e5
        self.X13[11]=ctx
        self.log[-1]['scale_choices']=sum(n>=4 for n in lengths)
        return out
    def extra_shapes(self,aux):return inf.templates(aux)
    def ornament_groups(self,i,kinds,pool,base):
        prior=self.prior13(i);z=[];x=[]
        for k,b in zip(kinds,base):
            shapes={inf.label(tuple(q[1]['steps'])) for q in pool if q[-1]==k}
            a=sum(prior[name] for name in shapes)
            z.append(b+.38*math.log(.035+a)+.95*(k=='turn')+.49*(k=='trill'))
            x.append(vector(shake=k=='trill',curve=k=='turn',bite=k in ('upper','lower'),depart=k=='line'))
        self.X13[1]=x
        return z
    def ornament_choices(self,i,group,base):
        prior=self.prior13(i);prev=self.last13
        labels=[inf.label(tuple(q[1]['steps'])) for q in group]
        count=Counter(labels);z=[];x=[]
        for label,b,(r,f,ps,bind,_,_,typ) in zip(labels,base,group):
            path=tuple(f['steps']);n=len(ps)
            repeat=prev is not None and prev['shape']==label
            recollect=any(t['shape']==label for t in self.old13[-4:])
            a,bw=inf.model()['examples'].get(path,(0,0))
            lean=path[0]!=0
            u=.55*math.log(prior[label]+.021)-.56*math.log(count[label])
            u+=.16*math.log(1+a)+.08*math.log(1+bw)+.96*lean+.78*(label=='shake_exit')
            u+=.33*recollect+.42*(repeat and prev['rank']!=r)-.71*(repeat and prev['rank']==r)
            z.append(b+u)
            x.append(vector(lean=lean,bite=n==3,shake=typ=='trill',compound=label=='shake_exit',
                         duration=(n-4)/4,recollect=recollect,contrast=bool(prev and not repeat),
                         cadence=hasattr(self.env.sl[i],'approach') and n>=4,
                         lean_time=lean and self.kb.sec(self.b-self.a)>.8))
        self.X13[2]=x
        return z
    def inflect(self,i,ps,steps,span,bound,timing,*,start=0.,pad=.12,written=False):
        # Structural endpoints, tied preparations and any deliberate wait
        # are outside the moving part of a gesture.
        if not self.feather or self.kb.memory.feel=='straight' or len(steps)<2:return timing
        if written and timing.get('unequal'):return timing
        old=list(timing['on']);old[0]=max(start,old[0])
        diffs=[v-u for u,v in zip(old,old[1:])]
        if min(diffs)<.073:return timing
        s=self.env.sl[i];clock=self.clock13
        head=0
        if written and len(diffs)>1 and diffs[0]>max(.287,1.65*median(diffs[1:])):head=1
        if written and ps[0] in [k['m']for k in self.held] and len(diffs)>1:head=1
        if written and (len(diffs)-head<2 or max(diffs[head:])>.365):return timing
        if written and self.kb.memory.feel=='inegal':return timing
        baseline=diffs[head:] if written else timing.get('gaps',diffs)
        if not baseline or len(baseline)!=len(diffs)-head:return timing
        speed=self.last13['speed'] if self.last13 and i not in self.forget_speed else None
        path=tuple(steps)[head:]
        family=inf.label(path)
        scalar=inf.run(path)>=3
        faster=speed is not None and speed<.135
        approaching=hasattr(s,'approach')
        features=[vector(speed=z,speed_room=z*trim(span-1.,-1.,1.),speed_cad=z*approaching,
            speed_fast=z*faster,speed_recent=z*bool(speed),speed_active=z*(self.active13>=4),
            speed_slow=z*(self.kb.mpb>815000),speed_turn=z*(family in ('turn','inverse_turn')),
            speed_ornament=z*(not written),speed_scalar=z*scalar,
            speed_unfold=z*(s.cycle/max(1,self.env.cycles-1)-.5)) for z in (-1,0,1)]
        pace=(.87,1.,1.16)[self.adjust(i,21 if written else 20,[-.38,.34,-.42],features)]
        broad=clock.get('slower',0)
        pace*=math.exp(-.38*broad)
        rng=np.random.default_rng([self.seed,i,1613,int(written)])
        fit=getattr(self,"shape14",feather13.shape)(path,baseline,rng,window=span,beat=self.kb.mpb/1.e6,previous=speed,
                        pace=pace,amount=.59 if written else .82)
        curve=fit['gaps'];n=len(curve)
        if i in self.level:curve=[sum(curve)/n]*n
        minimum=[.084]*n;maximum=[]
        for j in range(head,len(ps)-1):
            high=.43 if written else .21
            if ps[j]%12 not in s.pcs:high=.181 if j==len(ps)-2 and bound else .217
            maximum.append(high)
        if written:
            # Redistribution preserves both boundary attacks and any
            # intentional pickup. Slower and faster readings move the
            # intermediate emphasis while retaining the measured residual.
            extent=sum(diffs[head:])
            if n>=2 and i not in self.level:
                curve=[u*pace**(1.15*(2*j/(n-1)-1)) for j,u in enumerate(curve)]
            offset=old[head]
        else:
            budget=span-(0 if bound else pad)
            if budget<sum(minimum):return timing
            extent=trim(sum(curve),sum(minimum),min(budget,sum(maximum)))
            if bound and steps[0] and span-extent>.105:return timing
            if bound and steps[0]==0 and ps[0]%12 not in s.pcs:return timing
            offset=span-extent if bound else min(max(0.,budget-extent),timing.get('delay',0.))
        gaps=fit_gaps(curve,extent,minimum,maximum)
        if gaps is None:return timing
        on=old[:head]+[offset]
        for g in gaps:on.append(on[-1]+g)
        if not written and not steps[0]:on[0]=0.
        if bound:on[-1]=span
        if len(old)!=len(on):raise AssertionError('incomplete inflection')
        off=[]
        for j,(p,x) in enumerate(zip(ps,on)):
            if j+1==len(ps):off.append(span);break
            gap=on[j+1]-x
            if gap<.08:return timing
            lift=trim(old[j+1]-timing['off'][j],.005,min(.06,gap-.041))
            stop=on[j+1]-lift
            if j+2<len(ps) and ps[j+2]==p:stop=min(stop,on[j+2]-.053)
            if stop-x<.03:return timing
            off.append(stop)
        if ps[0]%12 in s.must and sum(v-u for k,u,v in zip(ps,on,off) if k==ps[0])<.205*span:return timing
        if written and timing['pairs']:
            # The residual stored by V12 must refer to the new physical midpoint.
            state=dict(timing['state'])
            pair=timing['pairs'][-1];j=pair['i']+1
            state['residual']+=float(on[j]-old[j])/(pair['end']-pair['start'])
            timing=dict(timing,state=state)
        fit.update(active_start=head,level=i in self.level,applied=gaps,original=old,slow_log_period=broad)
        if not written:
            timing=dict(timing,unshaped=timing,gaps=gaps,rate=n/sum(gaps),extent=sum(gaps),
                delay=max(0.,offset),motion=on[-1]-on[0],terminal=span-on[-1],
                releases=[v-u for v,u in zip(on[1:],off)])
        return dict(timing,on=on,off=off,feather=fit,active_seconds=sum(gaps),actual_rate=n/sum(gaps))

    def strand13(self,s,t,on,gate,keys,tied):
        # A long two-key motion may be embedded in a previously selected
        # soprano. Shape whole cycles, preserving both ends and the fingers'
        # local long/short split. Do not count a held principal as a strike.
        if not self.feather or self.kb.memory.feel in ('inegal','straight'):return on,gate
        kb=self.kb
        best=None
        for h in range(int(tied),len(keys)-4):
            if abs(keys[h+1]-keys[h]) not in (1,2):continue
            j=h+2
            while j<len(keys) and keys[j]==keys[j-2]:j+=1
            end=h+2*((j-1-h)//2)
            if end-h>=4 and (not best or end-h>best[1]-best[0]):best=h,end
        if not best:return on,gate
        h,end=best;g=[kb.sec(b-a)for a,b in zip(on[h:end],on[h+1:end+1])]
        if min(g)<.083 or max(g)>.27:return on,gate
        index=self.log[-1]['slot']
        prev=self.last13['speed'] if self.last13 and index not in self.forget_speed else None
        steps=[int((p-keys[h])>0)-int((p-keys[h])<0)for p in keys[h:end+1]]
        # An alternation embedded in a line has its own pitch pair.
        if hasattr(self,'pulse20'):
            self.actual20=keys[h:end+1];self.writtenShape20=True
        curve=getattr(self,"shape14",feather13.shape)(steps,g,np.random.default_rng([self.seed,index,379]),window=kb.sec(self.b-self.a),
                   beat=kb.mpb/1.e6,previous=prev,amount=.90)
        raw=curve['gaps'];n=len(g)//2
        period=[sum(raw[2*j:2*j+2]) for j in range(n)]
        flat=index in self.level
        if flat:period=[sum(period)/n]*n
        mean=sum(g)/n
        cycles=fit_gaps(period,sum(g),[max(.18,mean*.72)]*n,[min(.51,mean*1.3)]*n)
        if not cycles:return on,gate
        moved=list(on);lifts=list(gate);cursor=on[h]
        for j,sec in enumerate(cycles):
            k=h+2*j
            frac=g[2*j]/sum(g[2*j:2*j+2])
            if not flat:frac=.73*frac+.27*raw[2*j]/period[j]
            moved[k+1]=round(cursor+kb.ticks(sec*frac))
            cursor+=kb.ticks(sec)
            if k+2<end:moved[k+2]=cursor
        for k in range(h,end):
            if moved[k+1]-moved[k]<kb.ticks(.083):return on,gate
            if keys[k]%12 not in s.pcs and (moved[k]%960<10 or moved[k+1]-moved[k]>kb.ticks(.204)):return on,gate
            ratio=trim((gate[k]-on[k])/(on[k+1]-on[k]),.58,1.)
            lifts[k]=round(moved[k]+ratio*(moved[k+1]-moved[k]))
        for k in range(h,end+1):
            m=keys[k]
            if m in kb.keys and kb.abs(t+moved[k])<max(kb.keys[m]['off']+51*MS,kb.keys[m]['onset']+148*MS):return on,gate
        self.log[-1]['soprano_cycle']=dict(keys=keys[h:end+1],source=curve['source'],
            earlier=on[h:end+1],planned=moved[h:end+1],pairs=cycles,level=flat)
        return moved,lifts
