"""Let a potential line participate in the first motion decision.
Check the actual polyphonic keybed before returning it as feedback."""
import numpy as np,substitution15
from bisect import bisect_left
from functools import lru_cache
from pathlib import Path
import json
import voice14,voice13,inflect13,group15,fingers15
from keybed import MS
from meter12 import soft

AXES=['invite','landing','respond','quiet','extend','cross','top','long','tired','cadence']
@lru_cache(None)
def weights():
    data=json.load(open('models/policy15.json'))
    assert data['axes']==AXES
    return np.asarray(data['weights'])
class Blocked(Exception):
    def __init__(self,i,detail):
        self.i=i;self.detail=detail;super().__init__(i,detail)
def parts(ns):
    return [(n['a'],n['u'],n['m'],2 if n['hand']=='R' else 0 if n['bass'] else 1) for n in ns]
def conduct(run,args,kw):
    opts=dict(kw.get('rh_options') or {});deny=set();early=set()
    replay=opts.pop('replay',None);problems=[];order={};closing=set()
    saved={k:len(v)for k,v in opts.items()if k.startswith('trace')and isinstance(v,list)}
    for attempt in range(28):
        for k,n in saved.items():del opts[k][n:]
        config=dict(kw,rh_options=dict(opts,deny15=deny,early15=early,order15=order,closing15=closing))
        result=run(*args,**config);kb=result[0];p=kb.right
        notes=parts(kb.notes)
        check=substitution15.solve(notes,p.tempo15,960)
        if check['passed']:
            if replay is not None:
                result=run(*args,**dict(config,rh_options=dict(config['rh_options'],replay=replay)))
                assert parts(kb.notes)==parts(result[0].notes)
            result[0].witness=dict(assignments=check['assignments'],retries=problems)
            return result
        bounds=p.bounds15
        # Request a batch of independent edits. Their feasibility can
        # change when a different lift changes what the next figure hears.
        failed=check
        while not failed['passed']:
            f=failed['failures'][0];tick=f['tick']
            i=bisect_left(bounds,tick+1)
            problems.append([i,f])
            window=[z for z in notes if z[0]<=tick and z[1]>=tick-3900]
            edits=p.releases(window)
            changed=False
            if edits:
                for x,y,m,h,u in edits:
                    j=bisect_left(bounds,y)
                    if u<order.get((j,x,m),y):
                        order[j,x,m]=u;changed=True
            if not changed:
                for j in (i-1,i,i-2,i-3):
                    if j>=0 and j not in early:
                        early.add(j);changed=True;break
                    if j>=0 and j not in deny:
                        deny.add(j);changed=True;break
            if not changed and tick==check['failures'][0]['tick']:
                if i not in closing and i>0 and getattr(p.env.sl[i-1],'approach',None) and tick==bounds[i-1]:
                    closing.add(i)
                    for j in ((i-3,i-2,i-1,i) if i==len(bounds)-1 else (i-1,i)):
                        deny.discard(j);early.discard(j)
                    break
                raise Blocked(i,f)
            failed=substitution15.solve([z for z in notes if z[0]>=bounds[i]],p.tempo15,960)
    raise ValueError('Cannot find a fingering',problems[-1])
class Player(voice14.Player):
    def __init__(self,*args,w15=None,trace15=None,draw15=None,deny15=(),early15=(),order15=None,
                 balance15=True,compete15=True,grouping15=True,early_gate_slots=(),closing15=(),**kw):
        super().__init__(*args,**kw)
        self.order15=order15 or {};self.deny15=set(deny15);self.early15=set(early15);self.tempo15=[]
        self.balance15=balance15;self.with_lines=compete15;self.grouping15=grouping15
        self.early_gate_slots=set(early_gate_slots);self.closing15=closing15
        self.omit=set(self.omit)|self.deny15
        self.bounds15=[round(960*(s.t+s.d))for s in self.env.sl]
        self.w15=weights() if w15 is None else np.asarray(w15)
        self.trace15=trace15;self.draw15=self.seed if draw15 is None else draw15
    def start(self,i):
        self.compete15=self.with_lines and i not in self.early_gate_slots
        super().start(i)
        if self.a==self.kb.start:self.tempo15.append((self.a,int(self.kb.mpb)))
        if i in self.deny15:self.log[-1]['simplified']=True
    def prepare(self,i,protect):
        super().prepare(i,protect)
        e=self.env
        if getattr(self,'reading21',False):return
        if i+1 not in self.closing15 or self.log[-1].get('prior'):return
        s,t=e.sl[i:i+2]
        if getattr(t,'open_fifth',False):return
        # The original octave can make two outward steps impossible.
        # Keep the leading note and all required prepared resolutions.
        # Search pairs in the existing harmonic transition graph.
        import cadence9
        V,E,_=e.graph;kb=self.kb
        options=[]
        for j,u in enumerate(V[i]):
            left=E[i-1][V[i-1].index(e.path[i-1]),j] if i else 1.
            if left<=0:continue
            for k,v in enumerate(V[i+1]):
                mass=left*E[i][j,k]
                if i+2<len(e.sl):mass*=E[i+1][k,V[i+2].index(e.path[i+2])]
                if mass<=0 or (u,v)==tuple(e.path[i:i+2]):continue
                roles=cadence9.motions(s,t,u,v)
                if not any(r[0]=='cantizans' for r in roles):continue
                new=e.path[:i]+[u,v]+e.path[i+2:]
                enter,leave,carry,cp=protect(e.sl,new)
                if cp['unprepared']or cp['parallels']or any(y[-1] is None for y in cp['required_motion']):continue
                if any(e.leave[r]!=leave[r] for r in range(i)):continue
                if any(not kb.down(m,self.a) for m in carry[i]):continue
                if any(kb.down(m,self.a) for m in enter[i]):continue
                fixed=[(0,800,m,2)for m in leave[i]]+[(800,1600,m,2)for m in enter[i+1]]
                if not fingers15.solve(fixed,[(0,960000)],960)['passed']:continue
                options.append((len(roles),mass,u,v,enter,leave,carry))
        if options:
            _,_,u,v,enter,leave,carry=max(options,key=lambda x:x[:2])
            self.log[-1]['regrip15']=[e.path[i:i+2],(u,v)]
            e.path[i:i+2]=[u,v]
            for j in range(i,min(i+3,len(e.sl))):
                e.enter[j]=enter[j];e.leave[j]=leave[j];e.carry[j]=carry[j]
    def sample_body(self,school,n,up,rng):
        if not self.balance15:return voice14.beats14.sample(school,n,up,rng)
        import beats15
        return beats15.sample(school,n,up,rng)
    def strand13(self,s,t,on,gate,keys,tied):
        on,gate=super().strand13(s,t,on,gate,keys,tied)
        if self.grouping15:return group15.embedded(self,s,t,list(on),list(gate),keys,tied)
        return on,gate
    def arrange(self,i,events,quiet,mode):
        self.events15=events
        if i in self.omit:return events
        return super().arrange(i,events,quiet,mode)
    def offer(self,score,x):
        X=np.asarray(x,dtype=float);z=np.asarray(score)+X@self.w15
        return z,X
    def decide14(self,i,head,base,features):
        if head!=1 or not self.compete15:return super().decide14(i,head,base,features)
        # Ask the same written-division generator that will furnish the
        # line. Do not make a completely different draw merely because
        # this forecheck ran. Never count unavailable ornaments as options.
        scale=landing=False
        for c in self.candidate_set(i,self.events15):
            if inflect13.run(tuple(c['source']['steps']))>=4:
                scale=True
                if c['bind']:landing=True;break
        row=self.log[-1];row['offered15']=[scale,landing]
        t=self.env.sl[i]
        ctx=[scale,landing,bool(self.last13 and scale),self.active13>=5,0,0,0,0,0,0]
        z=list(base);X=[ctx,[0]*10]
        if len(z)>2:X.append([0]*10)
        z[1]-=.52+1.28*scale+.45*landing
        if len(z)>2:z[2]-=.37*scale+.31*landing
        if self.env.cycles==1 and not scale:z[1]+=.49
        adapted,x=self.offer(z,X)
        k,prob=super().decide14(i,head,adapted,features)
        if self.trace15 is not None:self.trace15.append((x,k,np.asarray(prob)))
        return k,prob
    def bias13(self,i,base,cands):
        z=super().bias13(i,base,cands)
        if self.compete15 and i not in self.block_scale:
            runs=[c for c in cands if inflect13.run(tuple(c['source']['steps']))>=4]
            if runs:z[1]+=.40+.16*any(c['bind'] for c in runs)
        return z
    def mass13(self,i,masses,cands):
        z=super().mass13(i,masses,cands)
        if not self.compete15:return z
        x=[]
        for j,c in enumerate(cands):
            n=inflect13.run(tuple(c['source']['steps']));active=n>=4
            if active:z[j]+=.69+.26*c['bind']+.36*(n>4)
            x.append([0]*4+[active,active and c['bind'],active and c['rank']==2,n>=5,active and self.active13>=5,active and hasattr(self.env.sl[i],'approach')])
        v,self.x15=self.offer(z,x)
        return v
    def choose12(self,i,j,base,X):
        k=super().choose12(i,j,base,X)
        if self.compete15 and j==1 and self.trace15 is not None:
            p=soft(np.asarray(base)+np.asarray(X)@self.w12+np.asarray(self.X13[11])@self.theta13)
            self.trace15.append((self.x15,k,p))
        return k
    def project(self,i,events,quiet,mode):
        out=super().project(i,events,quiet,mode)
        if i+1 in self.closing15 and i+2==len(self.env.sl) and getattr(self.env.sl[-1],'open_fifth',False):
            # Leave the bass hand its travel time into the octave.
            out=[(x,min(u,self.b-self.kb.ticks(.092)),m,h,k,v) if k=='bass' and
                 self.b-x>self.kb.ticks(.24) and self.env.sl[i].event!=self.env.sl[i+1].event
                 else (x,u,m,h,k,v) for x,u,m,h,k,v in out]
        if self.grouping15:
            out=group15.regroup(self,i,out)
            if out is None:raise Blocked(i,dict(reason='meter'))
        if self.delay15 and i in self.omit:
            fixed=self.env.leave[i]|self.env.enter[i]|self.env.carry[i]
            out=[(max(x,self.a+self.kb.ticks(.105)),u,m,h,k,v)
                 if h=='R' and m not in fixed and u-self.a>self.kb.ticks(.17) else (x,u,m,h,k,v)
                 for x,u,m,h,k,v in out]
        return out
    def segment(self,i,project,donor,mode,seed,rare,line,probe):
        kb=self.kb
        before=[(n,n.copy())for n in self.held]
        current=kb.keys.copy();counts=kb.count.copy()
        groups=kb.groups[-2:];groups=[(t,v.copy())for t,v in groups];size=len(kb.groups)-len(groups)
        info=self.log[-1].copy();reject=[]
        for trial in range(3):
            reduce=i in self.deny15 or trial>0
            if trial:
                for n,state in before:n.update(state)
                del kb.notes[self.initial:];kb.keys=current.copy();kb.count=counts.copy()
                kb.groups[size:]=[(t,v.copy())for t,v in groups]
                self.log[-1]=dict(info,simplified=True,withdrawals15=reject)
                self.pending=None;self.due=None;self.omit.add(i)
            self.delay15=trial==2 or i in self.early15
            try:
                project(self.env,i,kb,donor,'hold' if reduce else mode,
                        np.random.default_rng(seed),rare and not reduce,[] if reduce else line,probe)
                self.finger(i)
                if getattr(self.env.sl[i],'sixth19',None):
                    import sixth19
                    heard=sixth19.overlap(self,i)
                    if heard<.20 and not reduce:
                        raise Blocked(i,dict(reason='third_and_sixth',fraction=heard))
                    self.log[-1]['sixth19']=dict(joint=heard,degree=(1,3,6)[sixth19.doubled(self.env.sl[i].b,self.env.path[i])])
                break
            except Blocked as err:
                reject.append(err.detail)
                if trial==2:
                    self.assist(i)
                    break
        if getattr(self,'reading21',False):self.check_landings(i)
        super().hear(i)
    def assist(self,i):
        # A cadential octave may lock the thumb AND the fifth finger.
        # At the final double bar the bass hand can take its own octave.
        # Encode the actual hand before feedback, even on the last chord.
        if i not in self.closing15 or i!=len(self.env.sl)-1 or not i:return
        s=self.env.sl[i];m=s.b+12
        prev=self.log[-2]
        if (m not in self.env.enter[i] or self.env.path[i][0]!=m or
                prev['action']=='bind' and prev['keys'][-1]==m):return
        kb=self.kb;key=kb.keys.get(m)
        if not key or key['hand']!='R' or key['a']!=self.a:return
        if not any(n['bass'] and n['m']==s.b and n['a']==self.a for n in kb.notes[self.initial:]):return
        key['hand']='L'
        if not substitution15.solve(parts(kb.notes),self.tempo15,960)['passed']:
            key['hand']='R';return
        key['kind']='cadential_octave'
        self.log[-1]['left_octave15']=m
        kb.count['left_octave15']+=1
    def releases(self,ns):
        protected=set();minimum={};bounds=self.bounds15
        for x,y,m,h in ns:
            if h!=2:continue
            j=bisect_left(bounds,y)
            a=bounds[j-1] if j else 0
            r=self.log[j];key=x,m,h
            if (y==bounds[j] and m in self.env.leave[j]|self.env.carry[j] or
                    r['action']=='bind' and m==r['keys'][-2] and bounds[j]-y<=55 or
                    r.get('handoff',{}).get('release')==y):protected.add(key)
            minimum[key]=max(a+self.kb.ticks(.045),a+round((bounds[j]-a)*(.21 if m%12 in self.env.sl[j].must else .06)))
        return fingers15.releases(ns,self.tempo15,960,protected=protected,minimum=minimum)
    def finger(self,i):
        kb=self.kb;row=self.log[-1];a=self.a;b=self.b;e=self.env;s=e.sl[i]
        held=self.held
        endfixed=e.leave[i]|e.carry[i]
        # All preceding events have already been heard. Only a release in
        # this figure can move. Retain ties and closing steps at the cut.
        window=[n for n in kb.notes if n['off']>=kb.abs(a)-380*MS]
        if i in self.early15:
            for n in window:
                if n['hand']=='R' and n['m'] not in endfixed and n['u']>b-kb.ticks(.146) and n['a']<b-kb.ticks(.19) and row['action']!='bind':
                    n.update(u=b-kb.ticks(.146),off=kb.abs(b-kb.ticks(.146)))
        for n in window:
            if n['hand']!='R' or n['u']<=a:continue
            u=self.order15.get((i,n['a'],n['m']))
            if (u and max(a,n['a'])+kb.ticks(.038)<=u<n['u'] and
                not (n['u']==b and n['m'] in endfixed) and
                not (row['action']=='bind' and n['m']==row['keys'][-2] and b-n['u']<=55)):
                row.setdefault('earlier15',[]).append([n['m'],n['a'],n['u'],u])
                n.update(u=u,off=kb.abs(u))
        ns=parts(window)
        reason=substitution15.solve(ns,self.tempo15,960)
        if reason['passed']:return
        if reason['failures'][0]['tick']<a:return
        protect=set()
        endpitch=row['keys'][-2] if row['action']=='bind' else None
        for x,y,m,h in ns:
            if h==2 and (y<=a or (m in endfixed and y>=b) or (m==endpitch and b-y<=55) or
                        ('handoff'in row and y==row['handoff']['release'])):protect.add((x,m,h))
        # A single occurrence of a required interval should retain
        # substantial duration. Sustains may be shortened after the cut.
        floor={(x,m,h):max(x,a)+round((b-a)*.21) for x,y,m,h in ns if h==2 and y>a and m%12 in s.must
               and sum(q%12==m%12 and l==2 and r>a for z,r,q,l in ns)==1}
        repairs=fingers15.releases(ns,self.tempo15,960,protected=protect,cut=a+kb.ticks(.053),minimum=floor)
        if repairs is None:
            if self.releases(ns):return
            raise Blocked(i,reason['failures'][0])
        changes=[]
        for x,y,m,h,u in repairs:
            n=next(n for n in window if n['a']==x and n['m']==m)
            assert u>a and u<y and h==2
            n.update(u=u,off=kb.abs(u))
            changes.append([m,x,y,u])
        row['lifts15']=changes
        kb.count['finger_lifts']+=len(changes)
