"""A coupled three-part player. Read only committed MIDI for earlier slots.
The current chord's free fingers can respond to an already chosen moving
part. They cannot edit a released attack or a promised future resolution.
"""
from pathlib import Path
from functools import lru_cache
from collections import Counter
import math,json
import numpy as np
from keybed import tick, MS
import poly10, interaction11 as dep, ornament11 as agr, flourish11, cadence9, voices
from poly10 import scale, options, read

AXES='play space accent before after recent crowd treble inside echo length long_space lean lead redirect'.split()
TYPES=('upper','lower','turn','trill','line','flourish')
PROFILES=('auto','gather','relax','arch','steady')
AXES+=list(TYPES)+['cad_'+k for k in TYPES]+list(PROFILES)+['pace','pace_in_space','pace_recent','gather_cad','late','late_counter']
AXES+=[k+'_'+v for k in TYPES for v in ['speed','shape','length','wait']]
@lru_cache(None)
def policy():
    data=json.loads(Path('models/player11.json').read_text())
    assert AXES==data['axes']
    return np.asarray(data['delta'])

def features(**kw):
    return [float(kw.get(k,0)) for k in AXES]

class Player(poly10.Player):
    def __init__(self,env,kb,seed,mode,*,weights=None,learn=None,draw=None,clamp=(),independent=False,mute=(),learned_only=False,post=True,neutral=(),**kw):
        super().__init__(env,kb,seed,'coupled',choice=draw,**kw)
        self.theta=policy() if weights is None else weights
        self.learn=learn;self.clamp=dict(clamp);self.independent=independent
        self.post=post;self.neutral=dict(neutral)
        self.context=None;self.mute=dict(mute);self.learned_only=learned_only
    def decide(self,i,head,base,x):
        X=np.asarray(x);base=np.asarray(base)
        z=base+X@self.theta
        u=np.random.default_rng([self.choice,i,221,head]).gumbel(size=len(z))
        a=int(np.argmax(z+u))
        if self.learn is not None:self.learn.append((X,a,dep.sm(z),dep.sm(base)))
        return a
    def hear(self,i):
        super().hear(i)
        row=self.log[-1];width=self.b-self.a;seconds=self.kb.sec(width)
        # Preserve ties censored by read(). Use the actual note-on tick.
        held={n['m']:n['a'] for n in self.held if n['u']>self.a}
        parts=[[(p,((held.get(p,a) if a==self.a else a)-self.a)/width,(b-self.a)/width)
                 for p,a,b in line] for line in row['voices']]
        self.context=(parts,seconds)
        row['seconds']=seconds
    def forecast(self,i,lines,seconds,mask=None):
        e=self.env;s,t=e.sl[i:i+2];v=e.path[i]
        # Release of the other fingers is decided early. Motion and entry
        # become eligible for a second read only after the cut is committed.
        late=self.post and self.log[-1]['slot']==i+1
        neutral=self.neutral.get(i+1) if late else None
        def run(m,reset=False):
            observed=lines
            if reset:
                observed=list(lines)
                observed[m]=[(v[m],.032/seconds,max(.50,1-.10/seconds))]
            def forecast(complete):
                ctx=dep.state(v,observed,seconds,m,complete)
                return dep.predict(s.b,t.b,v,seconds,t.pcs,ctx,self.independent,complete)
            z=forecast(False)
            if late:z.update(forecast(True))
            return z
        y=run(None)
        hidden=neutral if neutral is not None else mask
        if hidden is not None:
            other=run(hidden,neutral is not None)
            for k in y:other[k][hidden]=y[k][hidden]
            y=other
        return y
    def ending(self,i,protect,y):
        """Choose among resolving grips after the approach actually sounds.
        Replacing a cadence cannot cancel, transpose or substitute its step.
        """
        e=self.env;kb=self.kb;v=e.path[i-1];current=e.path[i]
        a,s=e.sl[i-1:i+1]
        choices,edges,_=e.graph
        row=kb.cad.land.get(i)
        if not row or not row.get('heard') or e.carry[i]:return
        probs=edges[i-1][choices[i-1].index(v)]
        heard=row['heard'];target=row['arrival_target']
        oldsteps=cadence9.motions(a,s,v,current)
        strength=row['strength']
        seq=[]
        for q,w in zip(choices[i],probs):
            if w<1.e-9*probs.max() or w<=0:continue
            if voices.parallel(a,s,v,q) or cadence9.motions(a,s,v,q)!=oldsteps:continue
            if e.enter[i]-set(q) or not all(m in q for m in e.carry[i]):continue
            if cadence9.cost(a,s,v,q)>cadence9.cost(a,s,v,current)+.01:continue
            # A lively penultimate often has the means of its own
            # resolution. Avoid a further displacement of those fingers.
            motion=sum(math.log(.015+y['move'][j,dep.motion(m,q[j])]) for j,m in enumerate(v))
            shared=sum(kb.down(m,self.a) for m in q)
            fullness=(q[-1]-q[0])/12
            cost=.32*math.log(w)+.37*motion+.31*(q==current)
            cost+=shared*(.28+.56*heard['step_motion'])
            cost+=fullness*(strength+min(1.,target['peak_upper_keys']-heard['peak_upper_keys']))
            seq.append((cost,q))
        row['legal_endings']=len(seq)
        if len(seq)<2:return
        rng=np.random.default_rng([self.seed,i,265])
        q=seq[int(np.argmax([f for f,q in seq]+rng.gumbel(size=len(seq))*.52))][1]
        if q==current:return
        l=max(0,i-3)
        enter,leave,carry,cp=protect(e.sl[l:],e.path[l:i]+[q])
        if cp['unprepared'] or cp['parallels'] or any(r[-1] is None for r in cp['required_motion']):return
        if any(leave[j-l]!=e.leave[j] for j in range(max(0,i-2),i)):return
        if enter[i-l]!=e.enter[i] or carry[i-l]!=e.carry[i]:return
        e.path[i]=q
        row['original_ending']=current;kb.count['adaptive_ending']+=1
    def prepare(self,i,protect):
        e=self.env;s=e.sl[i];kb=self.kb
        self.response=None
        if not self.context or not e.guarded:return
        lines,seconds=self.context
        mask=self.clamp.get(i)
        y=self.response=self.forecast(i-1,lines,seconds,mask)
        previous=e.path[i-1]
        if self.learned_only:mask=None
        if mask is not None:self.log[-1]['hidden_from_others']=mask
        self.log[-1]['next']={k:a.round(5).tolist() for k,a in y.items()}
        if self.due:
            super().prepare(i,protect)
            return
        if getattr(self,'reading21',False):return
        if i+1>=len(e.sl):
            self.ending(i,protect,y)
            return
        if (e.carry[i] or getattr(s,'hemi',0) or
            getattr(s,'terminal',False) or getattr(s,'arrival',None)=='phrygian'):return
        # Search the next two harmonies jointly. The future one may still
        # change once its own performance history becomes available.
        choices,edges,_=e.graph
        old,right=e.path[i:i+2];future=e.sl[i+1]
        left=edges[i-1][choices[i-1].index(previous)]
        w=edges[i].copy()
        if i+2<len(e.sl):w*=edges[i+1][:,choices[i+2].index(e.path[i+2])]
        w*=left[:,None]
        cuts=w.max()*1.e-9
        if cuts<=0:return
        directions=[(np.sign(l[-1][0]-l[-2][0]) if len(l)>1 else 0) for l in lines]
        # Prefer one part to breathe while its neighbour is moving.
        # A recent turn can resolve against a stationary voice or a contrary step.
        score=[]
        for r,p in enumerate(previous):
            signals=[d for j,d in enumerate(directions) if d and j!=r and j!=mask and not self.independent]
            q=[]
            for g in choices[i]:
                h=dep.motion(p,g[r])
                lp=math.log(.021+y['move'][r,h])
                if h==0:lp+=.55*math.log(.5+y['release'][r,3]+y['entry'][r,0])
                if signals:
                    lp+=.39*(h==0)+.56*(h in (1,2) and any((g[r]-p)*d<0 for d in signals))-.43*(h>2)
                if self.post and not self.independent:
                    # If a different part has just passed through this
                    # finger's destination, give the vacated key room.
                    for l,path in enumerate(lines):
                        if l==r or l==mask or len(path)<2:continue
                        p1,a1,u1=path[-1]
                        if g[r]==p1 and (1.-u1)*seconds<.075:lp-=1.05
                        if (g[r]-p)*(p1-path[-2][0])<0 and h in (1,2):
                            lp+=.34*(len(path)>=3)
                        if abs(l-r)==1 and (p1-g[r])*(l-r)<0:lp-=.62
                if lines[r]:lp-=.082*max(0,abs(g[r]-lines[r][-1][0])-2)
                q.append(lp)
            score.append(q)
        base=np.sum(score,axis=0)+.41*np.array([v==old for v in choices[i]])
        base=base[:,None]+.26*np.log(np.maximum(1.e-80,w))+.56*np.array([v==right for v in choices[i+1]])
        # One draw per chord. Marginalize over its legal continuations.
        mass=np.exp(base-base.max())*(w>=cuts)
        rng=np.random.default_rng([self.seed,i,851])
        draw=np.log(mass.sum(1)+1e-80)+rng.gumbel(size=len(mass))*.78
        possible=np.where(mass.sum(1)>0)[0]
        self.log[-1]['choices']=int(len(possible))
        if len(possible)<2:return
        a=max(0,i-3);b=min(len(e.sl),i+5)
        for j in possible[np.argsort(-draw[possible])]:
            q=choices[i][j]
            if q==old:return
            if voices.parallel(e.sl[i-1],s,previous,q):continue
            for h in np.argsort(-mass[j]):
                if mass[j,h]<=0:break
                g=choices[i+1][h]
                if getattr(future,'terminal',False) and g!=right:continue
                candidate=e.path[a:i]+[q,g]+e.path[i+2:b]
                enter,leave,carry,proof=protect(e.sl[a:b],candidate)
                if proof['parallels'] or proof['unprepared'] or any(t[-1] is None for t in proof['required_motion']):continue
                if any(leave[k-a]!=e.leave[k] for k in range(max(0,i-2),i)):continue
                if any(not kb.down(m,self.a) for m in carry[i-a]):continue
                if any(kb.down(m,self.a) or (m in kb.keys and kb.abs(self.a)<kb.keys[m]['off']+52*MS)
                       for m in enter[i-a]):continue
                # Preserve the preceding and final cadential voices.
                if i+2==len(e.sl) and hasattr(s,'approach') and cadence9.cost(s,future,q,g)>cadence9.cost(s,future,old,right)+.1:continue
                self.log[-1].update(previous_grip=old,continuation=g)
                kb.count['revoiced_after_motion']+=1
                e.path[i:i+2]=[q,g]
                for l in range(i,min(i+3,len(e.sl))):
                    e.enter[l]=enter[l-a];e.leave[l]=leave[l-a];e.carry[l]=carry[l-a]
                return
    def entry(self,i,events):
        if not self.response:return
        kb=self.kb;e=self.env;v=e.path[i];t=self.a
        mask=None if self.learned_only else self.clamp.get(i)
        for j,(a,u,m,h,kind,required) in enumerate(events):
            if h!='R' or kind not in ('spread','place') or m not in v:continue
            r=v.index(m)
            if m in e.enter[i]|e.carry[i]|e.leave[i] or a-t>kb.ticks(.16):continue
            p=self.response['entry'][r,1:]
            rng=np.random.default_rng([self.seed,i,r,860])
            k=int(np.argmax(np.log(.005+p)+rng.gumbel(size=3)))
            target=(.008,.052,.102)[k]
            if self.post:
                # A blended attack lag keeps continuous differences between
                # two posteriors that choose the same attack bin.
                target=.55*target+.45*float(p@[.010,.055,.133])/p.sum()
            # Actual limit of the last moving neighbour, including a late tail.
            for l,row in enumerate(self.log[-2]['voices']):
                if l==r or l==mask or len(row)<2 or self.independent:continue
                gap=(t-row[-1][2])*self.context[1]/(tick(e.sl[i-1].d))
                if gap<.085:
                    contour_lag=(.003 if e.path[i-1][r]==m else
                                 .077 if row[-1][0]>row[-2][0] else .016)
                    target=.32*target+.68*contour_lag if self.post else contour_lag
            y=round(.38*a+.62*(t+kb.ticks(target)))
            if m in kb.keys and kb.abs(y)<max(kb.keys[m]['off']+50*MS,kb.keys[m]['onset']+147*MS):continue
            if u-y>=kb.ticks(.095):events[j]=(y,u,m,h,kind,required)
    def arrange(self,i,events,quiet,mode):
        """Joint decision for a figure and the spacing of its other fingers."""
        e=self.env;kb=self.kb;s=e.sl[i];v=e.path[i]
        t,end=self.a,self.b;secs=kb.sec(end-t);rng=self.rng
        if not e.guarded or i+1>=len(e.sl) or i in self.omit:return events
        w=e.path[i+1];after=e.sl[i+1]
        if getattr(s,'hemi',0) or getattr(s,'arrival','')=='phrygian':return events
        # Keep the landing silent of ornaments. An approach can move if
        # the required closing note is secure before the end.
        if quiet and not (getattr(s,'to_end',False) and not e.carry[i]):return events
        if secs<.35:return events
        self.entry(i,events)
        fixed=e.leave[i]|e.carry[i]|e.enter[i]
        active={n['m']:n for n in self.held if n['u']>t}
        held={m:(t,n['u']) for m,n in active.items()}
        starts={}
        right=[]
        for j,(a,b,m,h,tag,req) in enumerate(events):
            if h!='R':continue
            right.append((a,b,m))
            if tag in ('strand','head','ornament','tremolo'):continue
            if m in v:held[m]=(a,b);starts[m]=j
        for a,b,m in right:
            # A continuation of the original strand can itself start with
            # a tied extension. Never schedule a second part on that key.
            if m in active:held.pop(m,None)
        if self.post and any(h=='R' and tag=='strand' for _,_,_,h,tag,_ in events):
            # The strand can begin on an extended key, with no new
            # principal attack in events. Never allocate that finger twice.
            held.pop(getattr(self,'lead21',None) or v[2],None)
        if not held:return events
        nxt={after.b}
        if after.event in e.extra:nxt.add(after.b+12)
        low=s.b+12*(s.event in e.extra)
        prior=self.source;oldsteps=prior['steps'] if prior else ()
        recent=bool(prior and prior['slot']==i-1)
        info=self.log[-1]
        # Avoid entering another finger's run. Check against all planned
        # pitches, even those currently on release, and against the next bass.
        pool=[]
        templates={tuple(d['steps']):d for d in options(oldsteps)}
        cad=hasattr(s,'approach')
        arriving=hasattr(s,'arrival')
        occ=agr.predict(secs,s.b,after.b,s.beat==0,cad,recent)
        bias=kb.cad.ornament(i)
        seen=set()
        on_top=any(q[2]>=v[-1] for q in right if q[2] not in v)
        sounded={x[2] for x in right}|set(active)|set(v)
        banned=cadence9.excluded(s)
        for r,m in enumerate(v):
            if getattr(self,'support21',None) and m not in self.support21:continue
            if m not in held or m in e.carry[i] or m in e.enter[i] and m in e.leave[i]:continue
            if self.log[-1]['prior'] and r==self.log[-1]['prior'][0]:continue
            a,b=held[m];span=kb.sec(end-a)
            if span<.35:continue
            # Preserve the original onset of the structural finger. The
            # lower part can speak while the treble is occupied and vice versa.
            other=sounded-{m}
            lo=max(low,max(other)-13,max((q for q in other if q<m),default=low))
            hi=min(85,min(other)+13,min((q for q in other if q>m),default=85))
            if not lo<m<hi:continue
            dest=w[r];step=abs(m-dest) in (1,2)
            can_bind=(m not in e.leave[i] and dest not in sounded and
                      dest not in nxt and dest not in e.carry[i+1] and not getattr(after,'hemi',0)
                      and dest not in {s.b,low} and not getattr(after,'terminal',False))
            pitches=scale(s,m)
            valid={k:q for k,q in pitches.items() if lo<q<hi and q%12 not in banned and
                   (q==m or q not in nxt and q not in other and
                    (q not in kb.keys or kb.keys[q]['off']<=kb.abs(a)+10*MS))}
            if len(valid)<2:continue
            # The low-latency single note layer, small transferred motives,
            # and longer score-derived passages share the same hand budget.
            aux=m not in fixed and m not in active and a-t<kb.ticks(.09)
            candidates=list(templates.values())
            for c in agr.shapes(span,aux):
                if c not in templates:
                    candidates.append(dict(steps=c,weight=.037,relation='variant'))
            if getattr(self,'variety',False):candidates.extend(self.extra_shapes(aux))
            if span>.64 and not on_top:
                candidates.extend(flourish11.options(s,m,dest,valid,span,can_bind=can_bind,
                   must_return=m in e.leave[i],reserved=nxt|e.enter[i+1],
                   following=w,previous=oldsteps,limit=5))
            for f in candidates:
                steps=tuple(f['steps']);n=len(steps)
                if getattr(self,'school','continuo')!='continuo' and n>=4 and steps[0]==steps[2] and steps[1]==steps[3]:
                    # Do not substitute a generic legacy trill for the
                    # principal/upper choice of a named keyboard reading.
                    continue
                flourish='id' in f
                if steps[0] and not aux:continue
                if (n-1)*.083+(.185 if m in nxt|e.enter[i+1] or m in e.leave[i] else .116)>span:continue
                if steps[-1] not in pitches:continue
                goal=pitches[steps[-1]]
                bind=can_bind and goal==dest and abs(goal-pitches.get(steps[-2],-100))<=2
                if goal!=m and not bind and (goal%12 not in s.pcs or m in e.leave[i]):continue
                if goal!=m and not bind and (goal in e.enter[i+1] or goal in nxt):continue
                part=steps[:-1] if bind else steps
                if any(k not in valid for k in part):continue
                ps=tuple(pitches[k] for k in steps)
                if any((abs(x-y)>2 and (x%12 not in s.pcs or y%12 not in s.pcs))
                       for x,y in zip(ps,ps[1:])):continue
                if bind and ps[-2] in w and ps[-2]!=dest:continue
                if bind and ps[-2]==m and m in fixed:continue
                if any(q in e.enter[i+1] or q in nxt for q in ps[1:-1]):continue
                if steps[0] and (ps[0] in e.enter[i+1] or ps[0] in nxt or bind):continue
                if flourish and bind!=f['bind']:continue
                if (r,ps) in seen:continue
                seen.add((r,ps))
                if m in e.leave[i] and (bind or goal!=m):continue
                if m in e.enter[i] and (ps[0]!=m or span<.48):continue
                if not bind and ps[-1]!=m and abs(ps[-1]-dest)>4:continue
                # Reserve enough of the principal sound for explicit figures.
                if span<.54 and n>3 and m%12 in s.must:continue
                relation=f['relation']
                imitate=bool(prior and steps==oldsteps and r!=prior['rank'])
                develop=bool(prior and steps!=oldsteps and
                         (steps[1:3]==oldsteps[1:3] or steps==tuple(-x for x in oldsteps)))
                link=bool(prior and prior['rank']==r and abs(m-prior['keys'][-1])<=2)
                ago=bool(prior and prior['local']==s.local and s.cycle-prior['pass']>=2)
                bg=bool(r!=2 and on_top)
                busy=bool(self.store and self.store[-1]['slot']==i-1)
                x=[float(bool(prior) and r!=prior['rank'] and (r==2 or prior['rank']==2)),
                   float(n>3)*min(1.,secs-1),float(step and prior is not None),float(imitate),float(step),float(r<2),
                   float(bg),float(imitate and recent),float(ago and (imitate or develop)),float(develop),
                   (n-3)/3.,float(bind),float(recent and steps==oldsteps),float(hasattr(s,'approach') and r==2),
                   float(link),float(i==0 and r==2),float(busy and n>3),float(len(held)<=2 and r<2)]
                # Weight families sublinearly so that one very common
                # three-note chain cannot crowd out longer observed variants.
                z=.46*math.log(f['weight']+1.e-8)+.43*step+.47*bind+.1*(r==1)-.22*(r==0)
                z+=.87*(n>3)-.32*(n>5)+.55*develop+.70*imitate+.47*(imitate and recent)
                if prior and r!=prior['rank'] and (r==2 or prior['rank']==2) and steps[:3]==oldsteps[:3]:
                    z+=.78
                if bind and n>=4 and len(set(ps))>=3:z+=.47
                z-=.51*bg+.55*(not bind and goal!=m)
                if recent and link and steps==oldsteps:z-=.68
                if self.pred and r==2:z+=.24*math.log(.7+10*self.pred['again'])
                if len(oldsteps)>0 and oldsteps==steps and sum(x['steps']==steps for x in self.store[-4:])>=2:z-=1.65
                typ='flourish' if flourish else agr.family(steps)
                if not flourish:z+=.58*math.log(agr.weight(steps,span)+1.e-5)
                z+=.64*float(x@self.delta)
                z+=.30*(cad and m in e.leave[i])-.38*bool(steps[0])
                z-=.18*max(0,n-6) if span<1.2 else 0
                if not flourish and typ=='trill':z+=.45*(n>=7 and span>1.25)
                if cad and m in e.leave[i] and typ=='trill':z+=.88
                if m in e.enter[i]:z-=.65
                pool.append((r,f,ps,bind,x,z,typ))
        if not pool:return events
        crowd=len({x['slot'] for x in self.store if x['slot']>=i-3 and not x.get('joined')})
        space=float(np.clip(secs-1,-.65,1.2))
        density=.21*math.sin(math.pi*(s.cycle+.5)/e.cycles)-.52*(e.cycles>=4 and s.cycle==0)
        # Accompaniment labels give relative odds. The solo prior sets the
        # intercept. Avoid multiplying the ornament rate by vocabulary size.
        z=-.80+.30*space+.45*(mode=='ornament')-.48*on_top-.41*(mode=='divide')
        z+=.20*recent+bias-.37*e.organ+.51*occ['log_bias']+density-.71*max(0,crowd-1)
        if self.post:
            # Allocate more of the solo budget to replies beneath the
            # moving soprano and to real motifs retained from earlier passes.
            z+=.28+.44*recent+.56*on_top+.34*(prior is not None and not recent)
            z+=.40*(secs>1.2)-.35*(crowd>1)
        info.update(play_logit=round(z,4),occurrence=occ['play'])
        if not self.decide(i,0,[0,z],[features(),features(play=1,space=space,accent=s.beat==0,
            before=cad,after=arriving,recent=recent,crowd=crowd/3)]):return events
        kinds=[];base=[];ctx=[]
        for typ in TYPES:
            if not any(q[-1]==typ for q in pool):continue
            kinds.append(typ)
            z=.60*math.log(occ['families'].get(typ,.135))
            if typ=='trill':z+=.71*space+.58*cad-.62*(secs<.65)
            if typ=='flourish':z+=.48*space-.78*cad-.37*e.organ
            if typ=='line':z+=.23
            if typ=='turn':z+=.62
            if prior and agr.family(oldsteps)==typ:z+=.44
            if len(self.log)>=3 and all(a.get('type')==typ for a in self.log[-3:-1]):z-=1.10
            if self.post:
                # Restore the conditional mass of playable answers dropped
                # when splitting the old joint policy into family and shape.
                candidates=[q for q in pool if q[-1]==typ]
                if prior:
                    available=max(.73*q[4][3]+.36*q[4][9]+.32*q[4][0]+.64*q[4][8] for q in candidates)
                    z+=available
                z+=.59*(typ=='trill')+.67*(typ=='flourish')+.43*(typ=='turn')
                z+=.45*any(q[3] for q in candidates)
            base.append(z);ctx.append(features(**{typ:1,'cad_'+typ:cad}))
        if getattr(self,'variety',False):
            base=self.ornament_groups(i,kinds,pool,base)
        typ=kinds[self.decide(i,1,base,ctx)]
        group=[q for q in pool if q[-1]==typ]
        base=[];ctx=[]
        for r,f,ps,bind,x,z,_ in group:
            n=len(ps);length=(n-3)/6.
            if self.post:
                z+=.72*x[3]+.55*x[9]+.56*x[11]+.74*x[0]+.48*x[8]
                z+=.65*(n>5 and secs>1.05)+.38*(r!=2)
            base.append(z)
            ctx.append(features(treble=r==2,inside=r==1,echo=x[3]+x[9],length=length,
                long_space=length*space,lean=bool(f['steps'][0]),lead=bind,redirect=x[0],**{typ+'_length':length}))
        if getattr(self,'variety',False):
            base=self.ornament_choices(i,group,base)
        r,f,ps,bind,x,_,typ=group[self.decide(i,2,base,ctx)]
        m=v[r];a,b=held[m];n=len(ps);rank='TAS'[r];span=kb.sec(end-a)
        rng=np.random.default_rng([self.seed,i,212])
        pad=.185 if m in e.leave[i]|e.enter[i+1]|nxt else .116
        if typ=='flourish':
            on=f['on']
            timing=dict(source=f['source'],profile=f['source']['profile'],on=list(on),
                        rate=(n-1)/(on[-1]-on[0]),gaps=np.diff(on).tolist())
            off=[y-.016 for y in on[1:]]+[span]
        else:
            shapes=PROFILES if n>=4 else ('auto','steady')
            p=self.decide(i,3,[.42 if k=='auto' else .37 if k=='relax' and cad else 0 for k in shapes],
                 [features(**{k:1,typ+'_shape':int(k=='gather')-int(k=='relax')},gather_cad=(k=='gather')*cad) for k in shapes])
            speed=self.decide(i,4,[-.24,.13,-.18],[features(pace=j,pace_in_space=space*j,pace_recent=recent*j,**{typ+'_speed':j}) for j in (-1,0,1)])
            delay=None
            if not bind and not f['steps'][0] and span>.54:
                late=self.decide(i,5,[.42,-.33+.54*cad+.48*on_top],[features(),features(late=1,late_counter=on_top,**{typ+'_wait':1})])
                if late:delay=max(0,span-.11*(n-1)-pad)*rng.uniform(.52,.95)
            timing=agr.execute(f['steps'],span,rng,bind=bind,final_pad=pad,pace=(.84,1.,1.17)[speed],
                profile=shapes[p],recent=prior['gaps'] if prior else None,delay=delay)
            if not timing:return events
            on=timing['on'];off=timing['off']
        if hasattr(self,'inflect'):
            timing=self.inflect(i,ps,f['steps'],span,bind,dict(timing,on=on,off=off),pad=pad)
            on,off=timing['on'],timing['off']
        attacks=[a+kb.ticks(q) for q in on]
        if bind:attacks[-1]=end
        if m in fixed and kb.sec(attacks[1]-a)<.078:return events
        if m in e.leave[i] and kb.sec(end-attacks[-1])<.115:return events
        # No surprise delayed keys. Check the actual action before altering
        # the existing principal, including where an auxiliary strikes first.
        seq=[];ready={}
        for j in range(n-int(bind)):
            p=ps[j];start=attacks[j]
            if j<n-1:
                u=min(attacks[j+1]-1,a+kb.ticks(off[j]))
            elif p in e.leave[i] or (p in w and p not in nxt|e.enter[i+1]):u=end
            elif p in nxt|e.enter[i+1]:u=end-kb.ticks(.057)
            else:u=end-kb.ticks(rng.uniform(.009,.038))
            if p%12 not in s.pcs:u=min(u,start+kb.ticks(.167))
            if bind and j==n-2:u=max(u,end-min(50,kb.ticks(.023)))
            if kb.sec(u-start)<.026:return events
            if not j and m in active:pass
            else:
                if p in kb.keys:
                    key=kb.keys[p]
                    if kb.abs(start)<max(key['off']+50*MS,key['onset']+147*MS):return events
                if kb.abs(start)<ready.get(p,-1):return events
            ready[p]=max(kb.abs(u)+50*MS,kb.abs(start)+147*MS)
            if p in nxt|e.enter[i+1] and ready[p]>kb.abs(end):return events
            seq.append((start,u,p,'R','voice-'+rank,True))
        if m in active:
            active[m].update(u=seq[0][1],off=kb.abs(seq[0][1]))
        else:events[starts[m]]=seq[0]
        events+=seq[1:]
        if bind:self.due=(r,ps[-1])
        kb.count['figures_'+rank]+=1
        info.update(action='bind' if bind else 'line',rank=r,steps=f['steps'],keys=ps,
                    onsets=attacks,relation=f['relation'],family=f.get('family',typ),type=typ,timing=timing)
        return events

    def support(self,i,events,quiet):
        e=self.env;kb=self.kb;s=e.sl[i];t,end=self.a,self.b
        if not self.articulate or i+1>=len(e.sl) or not e.guarded:return events
        if quiet and not getattr(s,'to_end',False) or e.carry[i] or getattr(s,'hemi',0):return events
        v=e.path[i];seconds=kb.sec(end-t)
        if seconds<.38:return events
        keys=[(m,a,u) for a,u,m,h,*_ in events if h=='R']
        keys.extend((x['m'],x['a'],x['u']) for x in self.held if x['u']>t)
        lines=read(keys,v,t,end)
        if not any(len(row)>1 for row in lines):return events
        width=end-t
        rel=[[(p,(a-t)/width,(u-t)/width) for p,a,u in line] for line in lines]
        mute=self.mute.get(i)
        probs=self.forecast(i,rel,seconds,mute)['release']
        avoid=e.enter[i]|e.leave[i]|e.carry[i]|e.enter[i+1]|{e.sl[i+1].b}
        if e.sl[i+1].event in e.extra:avoid.add(e.sl[i+1].b+12)
        moves={r:part[-1][1] for r,part in enumerate(lines) if len(part)>1}
        for j,(a,u,m,h,kind,required) in enumerate(events):
            if h!='R' or m not in v or kind not in ('spread','place','division') or m in avoid:continue
            r=v.index(m)
            if r in moves or len(lines[r])!=1:continue
            common=m in e.path[i+1]
            y=probs[r]
            logits=np.log(y+.014)+[0,.09,0,.87 if common else -70]
            anchor=max((a for r,a in moves.items() if self.learned_only or r!=mute),default=t)
            if not self.independent and anchor>t:
                # A turn can claim a common-tone pedal, or leave one
                # outer finger space to breathe as the other returns.
                logits[2]+=.73*(anchor>t+.55*width)
                logits[3]+=1.12*common
                logits[0]+=.44*(r==0 and anchor<t+.4*width)
            rng=np.random.default_rng([self.seed,i,927,r])
            if self.post and common and not self.independent:
                # Keep one point of contact through a busy neighbour's
                # departure, leaving a deliberate lift if the hand clears
                # early. A held common tone does not require a new attack.
                heard=[l for l,part in enumerate(lines) if l!=r and len(part)>1 and
                       (self.learned_only or l!=mute)]
                late=any(lines[l][-1][1]>=t+.48*width or len(lines[l])>=4 for l in heard)
                if late:logits[3]+=.88
                elif not heard:logits[3]-=.68
                else:logits[3]-=.36
            k=int(np.argmax(logits+rng.gumbel(size=4)))
            gap=(min(.23,.26*seconds),.092,.022,0)[k]
            if self.post and k<3:
                gap=.66*gap+.34*float(y@[min(.25,.30*seconds),.096,.022,0.])
            if common and k!=3:gap=max(gap,.058)
            if e.organ and k==0:gap=min(gap,.104)
            z=end-kb.ticks(gap)
            if anchor>t+.48*width and not self.independent:
                z=max(z,min(end-kb.ticks(.058 if common and k!=3 else 0),anchor+kb.ticks(.052)))
            if z-a<kb.ticks(.10) or z-t<width*(.74 if required else .55):continue
            events[j]=(a,z,m,h,kind,required)
            self.log[-1].setdefault('supports',[]).append(dict(rank=r,pitch=m,before=u,after=z,proposed=z,
                release=dep.HEADS['release'][k],prob=y.round(4).tolist()))
        return events
