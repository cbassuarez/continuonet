"""Pretrained choice and attack-by-attack ornament timing on V19's keybed.
Proposals are speculative. Only the successful segment advances memory."""
import math
from statistics import median
import numpy as np
import choice20 as ch,pulse20 as p,voice15,voice13,ornament11,acord14
from pulse20 import clamp
from voice15 import Blocked

def total_lift(prob,rate):
    def odds(x):return math.log((1-x)/x)
    return clamp(odds(prob[0])-odds(rate[0]),-2,2)
def projections(r):
    k=r['kind']
    if k in ('shake','tremblement','tremolo'):return 1
    if k in ('neighbor','pince','quiebro','tremoletto'):return 2
    return 0

class Player(voice15.Player):
    def __init__(self,*args,context20='full',clock20='full',skip20=(),contrast20=None,**kw):
        super().__init__(*args,**kw)
        if context20 not in ('off','static','recent','full') or clock20 not in ('off','static','prefix','recent','full'):
            raise ValueError('Unknown ornament ablation')
        self.placement=context20;self.clock=clock20
        self.ignore20=set(skip20);self.contrast20={int(k):v for k,v in (contrast20 or {}).items()}
        self.past20=ch.Archive(3);self.written20=ch.Archive(5);self.pulse20=p.Trace()
        self.periods=[];self.lastKeys=None;self.guard18=True
        self.profile20=self.school in ('continuo','couperin')
    def prepare(self,i,protect):
        super().prepare(i,protect)
        e=self.env;s=e.sl[i];b=e.sl[i+1]if i+1<len(e.sl)else None
        beat=median(self.periods[-6:])if self.periods else .7
        self.current20=i;self.pool20=[];self.executions20={}
        self.window20=ch.performance(s.b,s.d,beat,e.sl[i-1].b if i else None,b.b if b else None,s.beat==0,s.role)
        self.descriptors=[]
        for r,m in enumerate(e.path[i]):
            # The planned harmonic destination is available. The new
            # onset, duration, ornament and actual next key are not.
            before=m-min(self.lastKeys,key=lambda z:abs(m-z))if self.lastKeys else None
            after=e.path[i+1][r]-m if b else None
            self.descriptors.append(ch.descriptor(m,s.b,s.d,before,after,s.beat==0,s.text))
        mode=self.placement
        if mode=='off':return
        a=self.past20.predict('opportunity',self.window20,mode)
        sign=[self.written20.predict('signs',x,mode) for x in self.descriptors]
        lift=ch.relative('opportunity',a)
        self.colour=np.array([ch.relative('signs',y)for y in sign])
        starts=[total_lift(y,p.weights('signs')['rates']) for y in sign]
        # The source is annotated upper writing, much of it ensemble
        # music. Transfer its relative preferences with bounded influence.
        self.colour=np.clip(self.colour-np.array(starts)[:,None],-2,2)
        self.room20=clamp(.17*lift[0]+.14*lift[1],-.52,.52)
        self.begin20=clamp(.26*starts[-1]+.10*sum(starts[:2])+self.room20,-.86,.86)
        self.voices20=np.array(starts)
        self.log[-1]['choice20']=dict(window=a.round(6).tolist(),signs=np.round(sign,6).tolist(),
            lift=round(self.begin20,6),observed=len(self.past20.events),alternations=self.pulse20.count)
    def segment(self,i,*args):
        super().segment(i,*args)
        # Every local retry is finished. Recover attacks from the accepted
        # contacts. A sustained key across a boundary contributes no strike.
        s=self.env.sl[i];kb=self.kb;row=self.log[-1];d=kb.sec(self.b-self.a)
        if i in self.ignore20:
            row['heard20']=dict(masked=True)
            return
        notes=sorted([(n['m'],kb.sec(n['a']-self.a),kb.sec(n['u']-self.a))
            for n in kb.notes[self.initial:] if n['hand']=='R' and self.a<=n['a']<self.b],key=lambda q:q[1])
        y,k,g=ch.detected(notes,s.pcs,s.b,d)
        raw=[(m,a,min(d,b)-a)for m,a,b in notes]
        bodies=[]
        for chain in acord14._chains(raw,set()):
            aa=[raw[j][1] for j in chain]
            gaps=[b-a for a,b in zip(aa,aa[1:])]
            bodies.append((aa[-1],gaps,raw[chain[0]][0]))
        if bodies:y=2;k=1
        remembered=(y,k,bodies)
        # For paired history tests, replace only the observation supplied
        # to these new heads, after the keys are committed. Never alter the
        # earlier sounding material or V19's memory of it.
        if i in self.contrast20:
            control=self.contrast20[i]
            if control=='plain':remembered=(0,0,[])
            elif control=='even':remembered=(y,k,[(end,[sum(g)/len(g)]*len(g),m)for end,g,m in bodies])
            else:raise ValueError('Bad memory control')
        for end,gs,m in sorted(remembered[2]):self.pulse20.add(gs)
        v=self.env.path[i]
        home=bodies[0][2] if bodies else g['keys'][0] if g else v[-1]
        r=min(range(len(v)),key=lambda r:(abs(v[r]-home),-r))
        self.past20.add(self.window20,remembered[0]);self.written20.add(self.descriptors[r],remembered[1])
        self.periods.append(d/s.d)
        actual=[(m,z)for m,a,z in notes]+[(n['m'],kb.sec(n['u']-self.a))for n in self.held if n['u']>self.a]
        self.lastKeys=sorted({m for m,z in actual if z>=d*.6})or sorted({m for m,_ in actual})
        row['heard20']=dict(activity=y,family=k,voice=r,beats=[list(map(float,x[1]))for x in bodies],attacks=len(notes))
        if row.get('fork') and row['rank'] in self.executions20:
            row['continuation20']=self.executions20[row['rank']]
    def proposals(self,i,events):
        self.pool20=list(super().proposals(i,events))
        yield from self.pool20
    def decide14(self,i,head,base,features):
        z=list(base)
        if self.placement!='off':
            if head==1:
                z[1]-=.56*self.room20
                if len(z)>2:z[2]+=self.begin20
            if head==2 and len(z)==len(self.pool20) and self.profile20:
                for j,q in enumerate(self.pool20):
                    v=q['rank'];lab=projections(q)
                    z[j]+=.25*self.voices20[v]+(.28*self.colour[v,lab-1]if lab else 0)
        return super().decide14(i,head,z,features)
    def decide(self,i,head,base,x):
        z=list(base)
        if self.placement!='off' and head==0 and len(z)==2:z[1]+=.60*self.begin20
        return super().decide(i,head,z,x)
    def ornament_groups(self,i,kinds,pool,base):
        z=super().ornament_groups(i,kinds,pool,base)
        if self.placement=='off' or not self.profile20:return z
        for j,k in enumerate(kinds):
            idx={'upper':1,'lower':1,'turn':2,'trill':0}.get(k)
            if idx is not None:z[j]+=.35*self.colour[2,idx]
        return z
    def ornament_choices(self,i,group,base):
        z=super().ornament_choices(i,group,base)
        if self.placement=='off' or not self.profile20:return z
        for j,(r,f,ps,bind,_,_,typ)in enumerate(group):
            kind=3 if len(ps)==2 else {'upper':1,'lower':1,'turn':2,'trill':0}.get(typ)
            if kind is not None:z[j]+=.18*self.colour[r,kind]+.15*self.voices20[r]
        return z
    def step20(self,m,n,prefix,rng,high=.177):
        # No final attack count, future speed or selected donor enters.
        mu=self.pulse20.next(m,n,prefix,self.clock)
        resid=p.weights('pulse')['moving' if prefix else 'opening']
        value=mu*math.exp(.57*float(np.interp(rng.random(),np.linspace(0,1,len(resid)),resid)))
        # Soft shoulders keep fast attacks distinct near the action limit.
        def softplus(x):return float(np.logaddexp(0,x/.009)*.009)
        value=.084+softplus(value-.084)-softplus(value-high)
        return self.kb.sec(self.kb.ticks(value))
    def prefix(self,i,r,d,valid,dest):
        old=super().prefix(i,r,d,valid,dest)
        if not old or not self.profile20 or self.without_time or i in self.level:return old
        name,steps,gs,src=old
        rng=np.random.default_rng([self.seed,i,r,2082])
        french=self.school=='couperin'
        choices=[]
        if french:
            if -1 in valid:choices.append(('pince',[0,-1,0],math.log(.22),1))
            if 1 in valid and d>.53:choices.append(('tremblement',[1,0,1,0],math.log(.78),0))
        else:
            for u in [1,-1]:
                if u not in valid:continue
                short=clamp(1.5-1.48*d,.10,.90)
                sign=math.log(.65 if u>0 else .35)
                choices.append(('neighbor',[0,u,0],math.log(short)+sign,1))
                if d>.59:choices.append(('shake',[0,u,0,u,0],math.log(1-short)+sign,0))
        if not choices:return old
        if self.placement!='off':
            v=[prior+.55*self.colour[r,k] for _,_,prior,k in choices]
            name,steps,_,lab=choices[int(np.argmax(np.array(v)+rng.gumbel(size=len(v))))]
        else:
            steps=steps[:4 if french else 5]
        m,n=valid[steps[0]],valid[steps[1]]
        if len(steps)<4:
            if self.clock=='off' and len(gs)==2:return name,steps,gs,src
            gaps=self.small20(steps,gs[:2],d)
            return name,steps,gaps,None
        if self.clock=='off':
            if len(gs)>=len(steps):
                return name,[steps[k%2] for k in range(len(gs)+1)],gs,src
            return old
        budget=min(d-.122,max(.55*d,d-.28 if d<.92 else .69*d))
        gaps=[];trace=[]
        for k in range(len(steps)-1):
            top=.206 if k==0 and french else .177
            gaps.append(self.step20(m,n,gaps,rng,top))
        if sum(gaps)>budget:
            # Prefer a short turn to squeezing another beat into the slot.
            if french:
                if sum(gaps)>d-.12:return None
            else:return 'neighbor',steps[:3],self.small20(steps[:3],gaps[:2],d),None
        while len(gaps)+2<=12:
            prob=self.pulse20.next(m,n,gaps,self.clock,True)
            draw=float(rng.random())
            trace.append(dict(after=len(gaps),prob=round(prob,6),draw=round(draw,6),available=round(budget-sum(gaps),5)))
            if draw>=prob or budget-sum(gaps)<.172:break
            proposed=gaps.copy()
            for _ in range(2):proposed.append(self.step20(m,n,proposed,rng))
            if sum(proposed)>budget:break
            gaps=proposed
        self.executions20[r]=trace
        return name,[steps[k%2] for k in range(len(gaps)+1)],gaps,None
    def small20(self,steps,original,span):
        if self.clock=='off' or len(steps)<2:return list(original)
        g=[]
        for v in original:
            # The short-figure fit transferred poorly beyond the prefix.
            # Keep the original shape and condition gently on earlier taps.
            predicted=p.shortgap(steps,span,self.kb.mpb/1e6,g,None,None,'static' if self.clock=='static'else 'prefix')
            g.append(clamp(float(v)**.77*predicted**.23,.084,.19))
        return g
    def inflect(self,i,ps,steps,span,bound,timing,**kw):
        self.actual20=ps;self.writtenShape20=kw.get('written',False)
        return super().inflect(i,ps,steps,span,bound,timing,**kw)
    def shape14(self,steps,gaps,rng,**args):
        fit=super().shape14(steps,gaps,rng,**args)
        if self.clock=='off' or not self.profile20 or self.without_time or self.current20 in self.level:return fit
        ps=self.actual20[-len(steps):]
        k=2
        while k<len(steps)and steps[k]==steps[k-2]:k+=1
        old=list(fit['gaps'])
        if len(old)!=len(steps)-1 or not old:return fit
        if k>=4 and abs(steps[0]-steps[1])==1:
            g=[]
            for _ in range(k-1):g.append(self.step20(ps[0],ps[1],g,rng,.19 if not g else .177))
            new=g+old[k-1:]
            fit=dict(fit,body_source='pulse20',body_count=k)
        elif not self.writtenShape20:
            new=self.small20(steps,old,args['window'])
        else:return fit
        return dict(fit,gaps=new,first=new[0],last=new[-1])
