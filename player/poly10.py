"""Causal three-part right hand. All proposal times are ticks before Bed.commit.
A pickup can bind the next grip. Its destination then outranks any new proposal.
Only the committed keys enter the store, including common tones across the cut.
"""
from functools import lru_cache
import json, math
from pathlib import Path
import numpy as np
from keybed import tick, MS
import cadence9, voices, figures

AXES=('opposite_register','room_for_length','motion_then_step','neighbor_in_other_part','continuation',
      'inner','shadow','answer','recall','changed','long','bind','shape_recent',
      'approach_in_top','return_to_same_rank','start_in_top','busy_long','sparse_inner')
@lru_cache(None)
def policy():
    d=json.loads(Path('models/weave10.json').read_text())
    assert tuple(d['axes'])==AXES
    return np.array(d['delta'])

@lru_cache(None)
def shape_index():
    from figura10 import model
    return {tuple(x['steps']):i for i,x in enumerate(model()['shapes'])}

def unit(m):
    return int(m>0)-int(m<0)
def contour(p):
    c=[0]
    for a,b in zip(p,p[1:]):
        if a==b or abs(a-b)>4:return ()
        c.append(c[-1]+unit(b-a)*(1+int(abs(a-b)>2)))
    return tuple(c)
def read(keys,grip,a,b):
    """Recover the parts from the sounding pitches and structural chord.
    Resolve ambiguous auxiliary keys by proximity to a released neighbour.
    Takes plain (pitch,onset,release), independent of performance tags.
    """
    lines=[[],[],[]]
    for m,t,u in sorted(keys,key=lambda x:(x[1],x[0])):
        if u<=a or t>=b:continue
        if m in grip:j=grip.index(m)
        else:
            allow=[j for j in range(3) if not lines[j] or lines[j][-1][2]<=t]
            if not allow:continue
            def cost(j):
                seq=lines[j]
                d=abs(m-grip[j])
                return d if not seq else .25*d+.75*abs(seq[-1][0]-m)+min(3.,(t-seq[-1][2])/65)
            j=min(allow,key=cost)
        lines[j].append((m,max(a,t),min(u,b)))
    return lines

def motifs(lines,a,b,seconds):
    items=[]
    for r,line in enumerate(lines):
        if len(line)<3:continue
        # Prefer a complete chain to any of its contained triples.
        for j in range(len(line)-2):
            best=None
            for size in range(3,min(8,len(line)-j)+1):
                sub=line[j:j+size]
                p=tuple(x[0] for x in sub);c=contour(p)
                if not c or max(c)-min(c)>4:break
                if any((n[1]-s[2])*seconds/(b-a)>.17 for s,n in zip(sub,sub[1:])):break
                if not any(abs(x-y)<=2 for x,y in zip(p,p[1:])):continue
                gaps=[(n[1]-s[1])*seconds/(b-a) for s,n in zip(sub,sub[1:])]
                if min(gaps)<.043 or min(gaps)>.34:continue
                best=dict(rank=r,steps=c,keys=p,speed=min(.23,sum(min(x,.26) for x in gaps)/len(gaps)),
                          onset=sub[0][1],end=sub[-1][1],gaps=gaps)
            if best:
                items.append(best)
                break
    return items

@lru_cache(8192)
def options(source):
    from figura10 import options
    return options(source or None,limit=40)

def scale(s,home,limit=4):
    # Spell one scale tone per letter. A chromatically altered chord member
    # replaces its diatonic counterpart for the entire occupied segment.
    by_letter=[(x+figures.accidental(l,s.sig))%12 for x,l in zip(figures.NAT,figures.LET)]
    base=figures.LET.index(s.bass[0])
    by_letter[base]=s.b%12
    for deg,pc in s.degrees.items():by_letter[(base+deg-1)%7]=pc
    if home%12 not in by_letter:return {}
    r=by_letter.index(home%12)
    result={0:home}
    for sign in (-1,1):
        for k in range(1,limit+1):
            distance=(sign*(by_letter[(r+sign*k)%7]-by_letter[(r+sign*(k-1))%7]))%12
            if distance not in (1,2):break
            result[sign*k]=result[sign*(k-1)]+sign*distance
    return result

def scores_for_change(pred,old,new,has_inner):
    x=old[-1];m=old[1];y=new[-1];n=new[1]
    a=pred['stay'] if x==y else pred['up'] if y-x in (1,2) else pred['down'] if x-y in (1,2) else 1-pred['close']
    b=pred['hold']+pred['repeat'] if m in new[:-1] else pred['step'] if abs(n-m)<=2 else 1-pred['step']-pred['hold']-pred['repeat']
    return math.log(.09+max(a,0))+(.8*math.log(.09+max(b,0)) if has_inner else 0.)

class Player:
    def __init__(self,env,kb,seed,mode,*,delta=None,trace=None,choice=None,mask=(),omit=(),replay=None,conceal=(),endpoint=(),plain_support=(),articulate=True):
        if mode not in ('coupled','local','untrained'):raise ValueError('Unknown right hand')
        self.kb=kb;self.env=env;self.mode=mode
        self.coupled=mode!='local'
        self.delta=(np.zeros(len(AXES)) if mode=='untrained' else policy()) if delta is None else delta
        self.trace=trace;self.log=[];self.mask=set(mask);self.omit=set(omit)
        self.seed=int(seed);self.choice=self.seed if choice is None else choice
        self.endpoint=set(endpoint)
        self.plain_support=set(plain_support);self.articulate=articulate
        self.conceal={tuple(pair) for pair in conceal}
        self.store=[];self.due=None;self.replay=replay
        self.last=None
    def start(self,i):
        e=self.env;s=e.sl[i]
        self.a=tick(s.t);self.b=tick(s.t+s.d)
        self.initial=len(self.kb.notes)
        self.held=[n for n in self.kb.keys.values() if n['hand']=='R' and n['u']==self.a]
        self.log.append(dict(slot=i,prior=self.due,action='base'))
        self.rng=np.random.default_rng([self.seed,i,12041])
        self.select=np.random.default_rng([self.choice,i,132])
        self.pred=None;self.source=None
        # The same-location memory competes with a short-lived imitation.
        if self.coupled:
            bank=[u for u in self.store if i-u['slot']<=2 or u['local']==s.local]
            if bank:
                def strength(v):
                    lag=i-v['slot'];gap=s.cycle-v['pass']
                    return (.55 if lag==1 else .19 if lag==2 else
                            .24 if gap==1 else .17/math.sqrt(max(1,gap-1)))*(1+.20*(len(v['steps'])>3))
                weights=np.array([strength(x) for x in bank])
                self.source=bank[int(self.rng.choice(len(bank),p=weights/weights.sum()))]
                self.log[-1]['source']=[self.source['slot'],self.source['rank']]
                self.log[-1]['reading']={k:self.source[k] for k in ('keys','onset','end','steps','gaps')}
                if (i,self.source['slot']) in self.conceal:
                    self.log[-1]['concealed']=True
                    self.source=None
        self.rng=np.random.default_rng([self.seed,i,1343])
    def prepare(self,i,protect):
        e=self.env;s=e.sl[i];kb=self.kb
        if self.due:
            rank,landing=self.due
            assert e.path[i][rank]==landing
            e.enter[i].add(landing)
            self.due=None
            kb.count['bound_landings']+=1
            return
        if not self.coupled or not self.last or not e.guarded:return
        top,inner,secs=self.last
        if len(top)<2 and not self.source:return
        import evidence10
        prev=e.sl[i-1]
        self.pred=evidence10.predict(prev.b,s.b,top[-1:] if i in self.endpoint else top,inner,secs)
        if i in self.endpoint:self.log[-1]['endpoint_only']=True
        self.log[-1]['forecast']={k:round(float(v),5) for k,v in self.pred.items()}
        if (i+1==len(e.sl) or getattr(s,'hemi',0) or hasattr(s,'approach') or
            getattr(s,'arrival',None) in ('authentic','phrygian') or e.carry[i]):return
        # Reprice legal alternative spacings given the realized last voice.
        # Keep the earlier and next grips fixed. Never erase a previous tie.
        choices,edges,_=e.graph
        left,old,right=e.path[i-1:i+2]
        odds=edges[i-1][choices[i-1].index(left)]*edges[i][:,choices[i+1].index(right)]
        last=[*left[:2],top[-1]]
        if inner is not None:last[1]=inner
        valid=[];cost=[]
        for q,w in zip(choices[i],odds):
            if w<1.e-7*max(odds):continue
            if any(kb.down(m,self.a) and m not in q for m in e.carry[i]):continue
            if voices.parallel(prev,s,left,q) or voices.parallel(s,e.sl[i+1],q,right):continue
            price=.39*math.log(max(1.e-48,w))+.87*scores_for_change(self.pred,last,q,inner is not None)+.46*(q==old)
            if self.source and self.source['slot']==i-1:
                r=self.source['rank']
                x=self.source['keys'][-1];d=q[r]-x
                price+=.77*(abs(d) in (1,2))-.10*abs(d)
            valid.append(q);cost.append(price)
        if len(valid)<2:return
        q=valid[int(np.argmax(np.array(cost)+self.rng.gumbel(size=len(cost))))]
        if q==old:return
        a=max(0,i-3);b=min(len(e.sl),i+4)
        updated=e.path[a:i]+[q]+e.path[i+1:b]
        enter,leave,carry,proof=protect(e.sl[a:b],updated)
        if proof['parallels'] or proof['unprepared'] or any(m[-1] is None for m in proof['required_motion']):return
        if any(leave[j-a]!=e.leave[j] for j in range(max(0,i-2),i)):return
        if any(not kb.down(m,self.a) for m in carry[i-a]):return
        if any(kb.down(m,self.a) or (m in kb.keys and kb.abs(self.a)<kb.keys[m]['off']+52*MS)
               for m in enter[i-a]):return
        self.log[-1]['previous_grip']=old;kb.count['revoiced_after_motion']+=1
        e.path[i]=q
        for j in range(i,min(i+2,len(e.sl))):
            e.enter[j]=enter[j-a];e.leave[j]=leave[j-a];e.carry[j]=carry[j-a]
    def hear(self,i):
        a,b=self.a,self.b;kb=self.kb;e=self.env;s=e.sl[i]
        keys=[(n['m'],n['a'],n['u']) for n in self.held+kb.notes[self.initial:] if n['hand']=='R' and n['u']>a and n['a']<b]
        if self.replay is not None:
            assert sorted((m,max(t,a),min(u,b)) for m,t,u in keys)==sorted(self.replay[i])
            # MIDI windows are clipped at the boundary. A tied key still
            # precedes a new strike at that tick. Recover its old onset
            # only from the already checked, continuously held contact.
            held={n['m']:n['a'] for n in self.held if n['u']>a}
            keys=[(m,held.get(m,t) if t==a else t,u) for m,t,u in self.replay[i]]
        raw=read(keys,e.path[i],a,b)
        info=self.log[-1];secs=kb.sec(b-a)
        info['voices']=raw
        info['grip']=e.path[i]
        if info['prior']:
            m=info['prior'][1]
            assert any(t==a and p==m for p,t,u in keys),('late resolution',i,m)
        if i in self.mask:
            info['masked']=True;self.last=None;return
        if raw[2]:
            self.last=([n[0] for n in raw[2]],next((line[-1][0] for line in raw[1::-1] if line),None),secs)
        else:self.last=None
        # Complete a melodic statement over a change of harmony. Include
        # the real fourth note and its timing even when it ended the gesture.
        if i and i-1 not in self.mask:
            prev=self.log[i-1]['voices']
            for r,part in enumerate(raw):
                if not part or not prev[r]:continue
                m,t,u=part[0];p,x,z=prev[r][-1]
                if abs(m-p) not in (1,2) or t-z>170 or t-x>620:continue
                seq=prev[r][-4:]+[part[0]]
                if len(seq)<3:continue
                for item in motifs([seq],seq[0][1],u,kb.sec(u-seq[0][1])):
                    if item['end']!=t:continue
                    item['rank']=r
                    self.store.append(dict(**item,slot=i,local=s.local,**{'pass':s.cycle},joined=True))
        for m in motifs(raw,a,b,secs):
            self.store.append(dict(**m,slot=i,local=s.local,**{'pass':s.cycle}))

    def arrange(self,i,events,quiet,mode):
        """Joint decision for a figure and the spacing of its other fingers."""
        e=self.env;kb=self.kb;s=e.sl[i];v=e.path[i]
        t,end=self.a,self.b;secs=kb.sec(end-t);rng=self.rng
        if not e.guarded or i+1>=len(e.sl) or i in self.omit:return events
        w=e.path[i+1];after=e.sl[i+1]
        if getattr(s,'hemi',0) or getattr(s,'to_end',False) or getattr(s,'arrival','')=='phrygian':return events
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
        if not held:return events
        nxt={after.b}
        if after.event in e.extra:nxt.add(after.b+12)
        low=s.b+12*(s.event in e.extra)
        prior=self.source;oldsteps=prior['steps'] if prior else ()
        recent=bool(prior and prior['slot']==i-1)
        info=self.log[-1]
        # Retain motion into a new edge even when the new chord is plain.
        # Choose the support's arrival and release before scheduling the turn.
        def stretch(r,a,b):
            m=v[r]
            if m in active:
                n=active[m];n.update(u=b,off=kb.abs(b))
            else:
                j=starts[m];events[j]=(a,b,*events[j][2:])
            held[m]=(a,b)
        if self.coupled and self.last and not quiet:
            for r,m in enumerate(v):
                if m in fixed or m not in held or m in nxt:continue
                a,b=held[m]
                earlier=self.log[-2]['voices'][r]
                if not earlier:continue
                x,_,prev_end=earlier[-1]
                if a-t>kb.ticks(.165):continue
                if 1<=abs(m-x)<=2 and kb.sec(t-prev_end)<.20:
                    if len(earlier)>1 or recent:
                        stretch(r,min(a,t+kb.ticks(.014 if len(earlier)>1 else .035)),b)
                if self.pred and r==1 and w[r]==m and m not in e.enter[i+1]:
                    if rng.random()<self.pred['hold']:stretch(r,held[m][0],end)
        if quiet or secs<.35:return events
        # Avoid entering another finger's run. Check against all planned
        # pitches, even those currently on release, and against the next bass.
        pool=[]
        templates=options(oldsteps)
        on_top=any(q[2]>=v[-1] for q in right if q[2] not in v)
        sounded={x[2] for x in right}|set(active)|set(v)
        banned=cadence9.excluded(s)
        for r,m in enumerate(v):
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
            for f in templates:
                steps=tuple(f['steps']);n=len(steps)
                if (n-1)*.084+.065>span:continue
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
                if len(set(ps))==2 and n>5:continue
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
                pool.append((r,f,ps,bind,x,z))
        if not pool:return events
        mass=np.array([q[-1] for q in pool])
        mass-=math.log(np.exp(mass).sum())
        # One 'leave it alone' decision competes against the entire family.
        # Its probability does not depend on how many legal spellings survive.
        z=-.63+.60*min(1.,secs-1)+.36*(mode=='ornament')-.42*on_top-.33*(mode=='divide')
        z+=.33*recent-.45*(hasattr(s,'approach'))-.48*e.organ
        z+=.24*math.sin(math.pi*(s.cycle+.5)/e.cycles)-.58*(e.cycles>3 and s.cycle==0)
        z-=.61*max(0,len({x['slot'] for x in self.store if x['slot']>=i-3 and not x.get('joined')})-1)
        if self.pred:z+=.30*math.log(.72+7*self.pred['again'])
        if self.mode=='local':z+=.12
        # Keep eligibility and ornament frequency outside the learned softmax.
        # A fixed independent draw controls silence versus speaking.
        if self.select.random()>1./(1.+math.exp(-z)):return events
        X=np.array([q[-2] for q in pool])
        base=mass
        logits=base+X@self.delta
        # Index the noise by voice and empirical contour, not by its rank
        # in a context-dependent list. Paired interventions share draws.
        index=shape_index()
        noise=self.select.gumbel(size=(3,len(index)))
        idx=int(np.argmax(logits+np.array([noise[r,index[tuple(f['steps'])]] for r,f,*_ in pool])))
        if self.trace is not None:
            prob=np.exp(logits-logits.max());prob/=prob.sum()
            ref=np.exp(base-base.max());ref/=ref.sum()
            self.trace.append((X,idx,prob,ref))
        r,f,ps,bind,x,_=pool[idx]
        m=v[r];a,b=held[m];n=len(ps);rank='TAS'[r]
        # Work in real time for the action. Retain learned internal asymmetry
        # and carry some of a source's articulation into an answer.
        from figura10 import timings
        rng=np.random.default_rng([self.seed,i,212])
        variants=timings(tuple(f['steps']))
        take=variants[int(rng.choice(len(variants),p=[x['probability'] for x in variants]))]
        gap=np.diff(take['on'])*take['seconds']
        info['donor']=take['source']
        gap=np.clip(gap,.086,.208)
        if prior and (x[3] or x[9] or x[14] or tuple(f['steps'][:3])==oldsteps[:3]):
            old=np.clip(np.array(prior['gaps']),.087,.222)
            gap=.48*gap+.52*np.resize(old,len(gap))
        gap=np.clip(gap*rng.uniform(.93,1.05),.088,.219)
        for k,q in enumerate(ps[1:-1],1):
            if q%12 not in s.pcs:gap[k]=min(.166,gap[k])
        available=kb.sec(end-a)
        final_pad=.0 if bind else .163 if m in nxt or m in e.enter[i+1] else .088
        if available-final_pad<.083*(n-1):return events
        if sum(gap)>available-final_pad:
            stretchable=gap-.083
            gap=.083+stretchable*(available-final_pad-.083*len(gap))/max(1.e-6,sum(stretchable))
        span=kb.ticks(sum(gap))
        if bind:
            start=end-span
        else:
            room=end-a-span-kb.ticks(final_pad)
            # Let some voices set out together and others answer a moving
            # finger after its strong attack. Ties are never struck again.
            phase=rng.choice([.0,.23,.57,.90],p=[.39,.18,.19,.24])
            if prior and tuple(f['steps'][:3])==oldsteps[:3]:phase=.0 if recent else .08
            if on_top and r<2 and len(right)>=2:
                burst=[q for q in right if q[2]>=v[-1]-1]
                if len(burst)>1:phase=.79 if burst[1][0]<t+(end-t)*.52 else .03
            start=a+round(max(0,room)*phase)
        attacks=[a]+[start+kb.ticks(q) for q in np.cumsum(gap)]
        if bind:attacks[-1]=end
        if min(np.diff(attacks))<kb.ticks(.080):return events
        if m in e.leave[i] and (bind or ps[-1]!=m):return events
        if m in fixed and kb.sec(attacks[1]-a)<.105:return events
        # Coupled entries hold a countervoice clear of the moving finger.
        # Never extend into a prescribed reattack or edit an earlier tick.
        partners=[]
        for j,p in enumerate(v):
            if r==j or p not in held or p in fixed or p in nxt or p in e.enter[i+1]:continue
            y,z=held[p]
            if y-t<kb.ticks(.155) and y>t:
                y=min(y,t+kb.ticks(.024 if j>r else .032))
            if z<end:
                z=max(z,min(end,attacks[-1]+kb.ticks(.09)))
                if p in w and (j>r or prior and prior['rank']==j):z=end
            stretch(j,y,z);partners.append(p)
        rel=kb.ticks(rng.uniform(.008,.024))
        stretch(r,a,attacks[1]-rel)
        for j in range(1,n-int(bind)):
            p=ps[j];on=attacks[j]
            if j<n-1:u=attacks[j+1]-kb.ticks(rng.uniform(.007,.024))
            elif p in e.leave[i] or (p in w and p not in nxt and p not in e.enter[i+1]):u=end
            elif p in nxt or p in e.enter[i+1]:u=end-kb.ticks(.057)
            else:u=end-kb.ticks(rng.uniform(.009,.042))
            if p%12 not in s.pcs:u=min(u,on+kb.ticks(.167))
            events.append((on,u,p,'R','voice-'+rank,True))
        if bind:self.due=(r,ps[-1])
        kb.count['figures_'+rank]+=1
        info.update(action='bind' if bind else 'line',rank=r,steps=f['steps'],keys=ps,
                    onsets=attacks,relation=f['relation'],partners=partners,family=f['family'])
        return events

    def support(self,i,events,quiet):
        """Give a sustained key its own release relative to a moving top.
        Apply after all fingers are proposed but before any new strike.
        Keep already held keys, protected entries and directed motion intact.
        """
        e=self.env;kb=self.kb;s=e.sl[i];t,end=self.a,self.b
        if quiet or not self.articulate or i+1==len(e.sl) or not e.guarded:return events
        if hasattr(s,'approach') or getattr(s,'hemi',0) or e.carry[i]:return events
        v=e.path[i];seconds=kb.sec(end-t)
        if seconds<.43:return events
        keys=[(m,a,u) for a,u,m,h,*_ in events if h=='R']
        keys.extend((x['m'],x['a'],x['u']) for x in self.held if x['u']>t)
        lines=read(keys,v,t,end)
        if len(lines[2])<2:return events
        top=[x[0] for x in lines[2]]
        if len(set(top))<2:return events
        import support10
        prior=e.enter[i]|e.leave[i]|e.carry[i]
        for j,(a,u,m,h,kind,req) in enumerate(events):
            if h!='R' or m not in v[:2] or m in prior or m in e.enter[i+1]:continue
            if kind not in ('place','spread','division') or len(lines[v.index(m)])!=1:continue
            if a>t+kb.ticks(.12) or m>=min(top) or m in e.path[i+1] or u==end:continue
            if m in (e.sl[i+1].b,e.sl[i+1].b+12):continue
            # Keep the chosen instrument's overall articulation. The
            # conditional distribution revises the residual gate only.
            pitch=top if self.coupled and i not in self.plain_support else top[-1:]
            # Activity and path fits split on the held-out works. Keep
            # the endpoint model, then check the proposed melodic arrivals.
            prob=support10.predict(s.b,pitch,m,seconds,baseline=True)
            z=float(np.random.default_rng([self.seed,i,m,942]).random())
            release='short' if z<prob['short'] else 'held' if z<1-prob['tie'] else 'tie'
            target=float(support10.load()[1][support10.CLASSES.index(release)])
            target=.72*target+.28*prob['gate']
            old=(u-t)/(end-t)
            lo=.88 if e.organ else .66 if req else .48
            frac=min(.988,max(lo,.27*old+.73*target))
            off=min(end-kb.ticks(.013),max(a+kb.ticks(.15),t+round((end-t)*frac)))
            proposed=off
            if len(pitch)>1:
                # Keep the support through the return of the moving voice.
                # A new chord supersedes this obligation at its own onset.
                for l,(q,x,y) in enumerate(lines[2][:-1]):
                    if q%12 in s.pcs:continue
                    d=next((z for p,z,_ in lines[2][l+1:] if p%12 in s.pcs),None)
                    if d is not None and x-kb.ticks(.060)<=off<=d+kb.ticks(.042):
                        off=min(end-kb.ticks(.014),d+kb.ticks(.065))
            if not a<off<end:continue
            events[j]=(a,off,m,h,kind,req)
            self.log[-1].setdefault('supports',[]).append(
                dict(key=m,planned_line=pitch,probabilities=prob,before=u,proposed=proposed,after=off,gesture=release))
        return events
