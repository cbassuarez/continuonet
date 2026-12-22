"""An optional opening and a later decision at the end of a fixed prefix.
Historical settings identify the named figure in this layer only. They
are not automatic genre or date classifiers."""
import json,math
from functools import lru_cache
from statistics import median
from pathlib import Path
import numpy as np
import poly10,voice13,route14,beats14,feather13,cadence9
from keybed import MS
from meter12 import soft
from voice13 import trim

AXES=('decorate clear past active cadence multi inner sameplace lean short '
      'finish repeat echo through target opposite room close back turnreturn rest '
      'carry return_late crowd').split()
def X(**vals):return [float(vals.get(k,0)) for k in AXES]
@lru_cache(None)
def learned():
    w=json.load(open('models/policy14.json'));assert w['axes']==AXES
    return np.array(w['weights'])
def gesture(school):
    return school in ('diruta','couperin','santamaria','continuo')
class Player(voice13.Player):
    def __init__(self,*args,school='continuo',choice14=None,w14=None,trace14=None,
        overrides=(),without_exit=False,without_time=False,without_prior=False,**kw):
        super().__init__(*args,**kw)
        if not gesture(school):raise ValueError('Unknown ornament practice')
        self.school=school
        self.weights14=learned() if w14 is None else np.asarray(w14)
        self.random14=self.seed if choice14 is None else choice14
        self.trace_ids={};self.trace14=trace14;self.forced=dict(overrides)
        self.without_exit=without_exit;self.without_time=without_time;self.without_prior=without_prior
        self.prev14=None;self.ops={};self.latest=None
    def decide14(self,i,head,base,features):
        a=np.asarray(base);x=np.asarray(features)
        logits=a+x@self.weights14
        prob=soft(logits);rng=np.random.default_rng([self.random14,i,14000+head])
        k=int(np.argmax(logits+rng.gumbel(size=len(base))))
        if self.trace14 is not None and len(base)>1:
            if head==3:self.trace_ids[i]=len(self.trace14)
            self.trace14.append((x,k,prob,soft(a)))
        return k,prob.round(5).tolist()
    def hear(self,i):
        super().hear(i)
        s=self.env.sl[i];row=self.log[-1];kb=self.kb
        if self.b==kb.stop:
            d=kb.sec(kb.stop-kb.start)
            self.prev14=any(n['hand']=='R' and n['m']>=48 and kb.sec(n['u']-n['a'])>=.03 and
                    max(.16,.25*d)<kb.sec(n['a']-kb.start)<d-min(.08,.12*d) for n in kb.notes[kb.first:])
        # Recover the actual outcome by key and tick from the keyboard. A
        # cadence or collision may have withdrawn the proposal.
        if 'fork' in row:
            actual={(n['m'],n['a'])for n in kb.notes[self.initial:] if n['hand']=='R'}
            assert all((m,t) in actual for m,t in zip(row['keys'],row['onsets']) if t<self.b)
            u=row['fork'];rank=row['rank'];v=row['keys'];k=u['prefix']
            kind='space' if len(v)==k else 'back' if v[-1]==v[k-1] else 'through'
            assert kind==u['chosen']
            item=(i,kind,rank,tuple(v[:k]),s.cycle)
            self.ops.setdefault(s.local,[]).append(item);self.latest=item
    def hold_bass_run(self,i):
        if self.school!='diruta':return False
        sl=self.env.score;k=self.env.sl[i].event
        for j in range(max(k-3,0),min(k+1,len(sl)-3)):
            v=sl[j:j+4]
            if all(x['d']<=.5 and y['b']-x['b'] in (1,2) for x,y in zip(v,v[1:])):
                return True
        return False
    def shape14(self,steps,gaps,rng,**args):
        earlier=feather13.shape(steps,gaps,rng,**args)
        if self.without_time or self.school in ('diruta','santamaria'):return earlier
        n=2
        while n<len(steps) and steps[n]==steps[n-2]:n+=1
        if n<4 or abs(steps[1]-steps[0])!=1:return earlier
        shape,rate,src=getattr(self,"sample_body",beats14.sample)(self.school,n-1,steps[1]>steps[0],rng)
        old=np.array(earlier['gaps']);core=old[:n-1]
        new=.78*shape+.22*core/core.mean()
        core[:]=new*core.mean()
        return dict(earlier,gaps=old.tolist(),body_source=src,body_count=n,first=float(old[0]),last=float(old[-1]))
    def support(self,i,events,quiet):
        if 'fork' in self.log[-1] or self.log[-1].get('entry14') in ('plain','tirata'):return events
        return super().support(i,events,quiet)
    def arrange(self,i,events,quiet,mode):
        e=self.env;s=e.sl[i];kb=self.kb;row=self.log[-1]
        if self.hold_bass_run(i):
            row['entry14']='tirata'
            return events
        if (not e.guarded or quiet or i+1==len(e.sl) or i in self.omit or
            kb.sec(self.b-self.a)<.38 or getattr(s,'hemi',0)):
            return super().arrange(i,events,quiet,mode)
        cfg=self.forced.get(i)
        busy=any(k in ('strand','head','ornament','tremolo') and h=='R' for a,u,m,h,k,_ in events)
        if busy:return super().arrange(i,events,quiet,mode)
        if cfg=='plain':
            row['entry14']='plain';return events
        p=route14.start(e.x[s.event],kb.sec(kb.stop-kb.start),self.prev14)
        d=kb.sec(self.b-self.a);many=e.cycles>1;cad=hasattr(s,'approach')
        recent=self.latest and i-self.latest[0]<=2
        past=self.ops.get(s.local,[])
        fatigue=sum(len(line)>=3 for u in self.log[-3:-1] for line in u.get('strikes',()))
        candidates=list(self.proposals(i,events))
        # Absence of an extra attack also has its own supervised model.
        # A dance ground can be busier than an ensemble realization.
        prob=.28 if self.without_prior else p
        gate=[0.,-1.23+1.93*(.35-prob)+.47*fatigue-.44*many-.35*cad]
        vec=[X(),X(clear=1,active=fatigue>0,multi=many)]
        if candidates:
            gate.append(-1.62+.55*many+1.68*(prob-.26)+.59*cad+.24*bool(past)-.46*bool(recent)-.28*fatigue)
            vec.append(X(decorate=1,past=bool(past),cadence=cad,short=d<.72,lean=d>1.5,sameplace=bool(past and s.cycle-past[-1][4]==1)))
        g,pr=self.decide14(i,1,gate,vec)
        if cfg is not None and candidates:g=2
        row.update(entry14=['free','plain','ornament'][g],late14=round(p,5),entry_probs=pr)
        if g==1:return events
        if g==0:return super().arrange(i,events,quiet,mode)
        cand=[q for q in candidates if len(q['routes'])==3] if cfg=='all' else candidates
        if not cand:cand=candidates
        idx,_=self.decide14(i,2,[.43*(q['rank']==2)+.22*(q['rank']==1)+.30*(len(q['routes'])-1)
                +.54*(q['direction']==q['toward']) for q in cand],
              [X(inner=q['rank']<2,carry=q['toward']==q['direction'])for q in cand])
        q=cand[idx]
        if 'example17' in q:return self.play17(q,events)
        r=q['rank'];names=list(q['routes'])
        keys=q['keys'];on=q['on'];gaps=[(v-u)/960 for u,v in zip(on,on[1:])]
        y=route14.predict(keys,gaps,s.beat+(on[-1]-self.a)/960)
        if hasattr(self,'exit18'):y=self.exit18(y,keys,gaps,s.beat+(on[-1]-self.a)/960)
        z=[];vec=[];target=e.path[i+1][r];bass=e.sl[i+1].b-s.b
        for name in names:
            branch=q['routes'][name]
            tail=branch['keys'][-1]
            closed=name=='space';through=name=='through';back=name=='back'
            match=bool(past and past[-1][1]==name)
            echo=bool(recent and self.latest[1]==name and self.latest[2]!=r)
            later=any(f==name and s.cycle-cycle>=3 for _,f,_,_,cycle in past[-8:])
            empty=kb.sec(self.b-on[-1])
            response=float(y[route14.NAMES.index(name)]) if not self.without_exit else 1/3
            # For non-French readings rely less on the Couperin contour fit.
            strength=.88 if self.school=='couperin' else .38
            val=strength*math.log(response+.035)+.27*echo+.28*later-.52*match
            val+=closed*(.24+.56*cad+.51*fatigue+.41*(empty<.36)+.43*(not many))
            val+=through*(.83*(tail==target)+.32*(bass*q['direction']<0)-.54*cad-.63*fatigue)
            val+=back*(.5*(target==keys[-1])+.25*(self.school=='couperin'))
            # A caller supplying hand-written figures may leave a
            # decision open even after a substantial shake. Avoid
            # punishing all three notes of one previous line separately.
            if through and empty>.31 and not cad:
                val+=.38+.29*(branch['handoff'] is not None)+.38*(abs(tail-target)<=2)
            if through and not cad and fatigue:val+=.21*fatigue
            if self.school=='diruta' and q['kind']=='tremolo':val+=1.7*closed
            z.append(val)
            vec.append(X(finish=closed,repeat=match,echo=echo,through=through,target=through and tail==target,
                opposite=through and bass*q['direction']<0,room=through and empty>.43,close=closed and cad,
                back=back,turnreturn=back and target==keys[-1],rest=closed and not many,return_late=later,crowd=closed and fatigue>0))
        idx,probs=self.decide14(i,3,z,vec)
        selected=cfg if cfg in names else names[idx];branch=q['routes'][selected]
        result=list(events)
        if branch['handoff']:
            slot,lift=branch['handoff']
            x,b,m,h,k,required=result[slot]
            result[slot]=(x,lift,m,h,k,required)
            row['handoff']=dict(key=m,release=lift,previous_release=b,landing=branch['on'][-1])
        del result[q['j']]
        result+=branch['events']
        if branch['bound']:self.due=(r,branch['keys'][-1])
        row.update(action='bind' if branch['bound'] else 'line',rank=r,type='practice',steps=branch['steps'],
             keys=branch['keys'],onsets=branch['on'],family=q['kind'],relation='practice',
             timing=dict(source=q['source'],prefix_gaps=[kb.sec(v-u)for u,v in zip(on,on[1:])]),
             fork=dict(school=self.school,prefix=len(keys),names=names,chosen=selected,probabilities=probs,
                principal=q['home'],prediction=y.round(5).tolist(),span=q['d'],ending_seconds=kb.sec(self.b-branch['on'][-1])))
        return result
    def prefix(self,i,r,d,valid,dest):
        # A principal attack in one vocabulary can be a resolution in
        # another. The historical term is local to this generated figure.
        school=self.school;kb=self.kb;s=self.env.sl[i]
        rng=np.random.default_rng([self.seed,i,14052,r])
        u=1 if 1 in valid else -1
        prev=self.last13['speed'] if self.last13 and i not in self.forget_speed else .122
        flat=self.without_time or i in self.level
        def bite(dt):
            # Directional agogic and speed carry are editorial hypotheses.
            v=trim(.78*dt+.22*prev,.096,min(.153,(d-.128)/2))
            diff=0 if flat else rng.uniform(-.03,.12)
            return [v*(1+diff),v*(1-diff)]
        if school=='santamaria':
            u=-1 if dest>valid[0] else 1
            if u not in valid:return
            dt=trim(.17*d,.091,.16)
            return 'quiebro',[0,u,0],bite(dt),None
        if school=='diruta':
            if s.d<=.25 or 1 not in valid:return
            if 1.456<=d<=2.72 and s.d>=1.:
                # A minim divided into eight biscrome and a remaining
                # half value. Timing deviations within the half are our own.
                gap=d/16
                # A whole half-value, with the two touches of a pair
                # unequal. Do not borrow a French acceleration curve.
                drift=trim((prev-gap)*.42,-.014,.014)
                lean=rng.uniform(-.008,.008)
                rhythm=[gap+drift*(1-2*h/7)+(-1)**h*lean for h in range(8)]
                gaps=voice13.fit_gaps(rhythm,d/2,[.084]*8,[.177]*8)
                return 'tremolo',[0,1]*4+[0],[gap]*8 if flat else gaps,None
            if d>=.53:
                v=trim(.18*d,.092,.158)
                return 'tremoletto',[0,1,0],bite(v),None
            return
        if school=='couperin':
            if u<0 or (-1 in valid and rng.random()<.20):
                if -1 not in valid:return
                return 'pince',[0,-1,0],bite(trim(.119*d,.092,.114)),None
            steps=[1,0];kind='tremblement'
        else:
            if -1 in valid and rng.random()<.35:u=-1
            steps=[0,u,0];kind='shake'
        length=d*(.50 if d>=1.35 else .62)
        n=min(11,int(length/.105+rng.uniform(-1.,1.)))
        if school=='couperin':n=max(3,n if n%2 else n-1)
        else:n=max(2,n if not n%2 else n-1)
        if n==2:return 'neighbor',steps,[.11,.10],None
        steps=([1,0]*((n+1)//2) if school=='couperin' else [0,u]*(n//2)+[0])
        duration=trim(length,.09*n,.148*n)
        curve,mid,src=getattr(self,"sample_body",beats14.sample)(school,n,steps[1]>steps[0],rng)
        prev=self.last13['speed'] if self.last13 and i not in self.forget_speed else .122
        duration=trim(.72*duration+.18*mid*n+.10*prev*n,.089*n,min(.156*n,d-.121))
        if flat:
            curve=np.ones(n);src=None
        elif school=='couperin':
            # A short upper attack can lead straight into the beats.
            # For a longer appui, separate it from the progressively
            # quicker returns. Preserve variation within each two-key cycle.
            if n>=5:
                lead=trim(float(curve[0])*1.19,1.34,1.90)
                weights=[lead];N=(n-1)//2
                pairs=curve[1:].reshape(-1,2).mean(axis=1)
                # Donor asymmetry remains within the pairs. Their speed
                # envelope keeps an appui and gathers toward the stop.
                depth=trim(.24+.28*float(pairs[0]-pairs[-1])+.6*(.12-prev),.105,.36)
                exponent=trim(float(pairs[N//2])/float(pairs.mean()),.65,1.44)
                for j in range(N):
                    a=1+2*j;frac=trim(float(curve[a]/sum(curve[a:a+2])),.44,.56)
                    period=2*(1+depth*(.5-(j/max(1,N-1))**exponent))
                    weights.extend([period*frac,period*(1-frac)])
                curve=np.array(weights)
            else:curve=.60*curve+.40*np.array([1.27,.99,.74])
        limits=[.194 if k==0 and n>=5 else .174 for k in range(n)]
        gaps=voice13.fit_gaps(list(map(float,curve)),duration,[.084]*n,limits)
        if not gaps:return
        return kind,steps,gaps,src
    def proposals(self,i,events):
        kb=self.kb;e=self.env;s=e.sl[i];v=e.path[i];after=e.sl[i+1]
        mset=set(v)|{m for a,u,m,h,k,f in events}|{x['m']for x in self.held}
        res=set(e.enter[i+1])|{after.b}
        if after.event in e.extra:res.add(after.b+12)
        fixed=e.enter[i]|e.carry[i]|e.leave[i];banned=cadence9.excluded(s)
        for j,(a,u,m,h,k,_) in enumerate(events):
            if getattr(self,'support21',None) and m not in self.support21:continue
            if h!='R' or k not in ('place','spread','division') or m not in v or m in fixed:continue
            if self.log[-1]['prior'] and m==self.log[-1]['prior'][1]:continue
            if a-self.a>kb.ticks(.125) or m in res:continue
            r=v.index(m);dest=e.path[i+1][r];other=mset-{m}
            top=max(other|{m});floor=min(set(v)-{m})
            pitches=poly10.scale(s,m,4)
            valid={q:p for q,p in pitches.items()if p not in other and p not in res and p%12 not in banned
                and p>s.b+12*int(s.event in e.extra) and p<=84 and top-p<=12 and p-floor<=12
                and not any(min(m,p)<x<max(m,p) for x in other)
                and (p not in kb.keys or kb.abs(a)>=max(kb.keys[p]['onset']+148*MS,kb.keys[p]['off']+51*MS))}
            if 0 not in valid or (1 not in valid and -1 not in valid):continue
            d=kb.sec(self.b-a)
            if d<.47:continue
            if hasattr(self,'offer17') and self.prints and i not in self.forced:
                printed=self.offer17(i,r,j,d,a,valid,dest)
                if printed:
                    yield printed
                    continue
            pre=self.prefix(i,r,d,valid,dest)
            if not pre:continue
            kind,steps,gaps,src=pre
            keys=[valid[o]for o in steps];on=[a]
            for pos in range(1,len(gaps)+1):on.append(a+kb.ticks(sum(gaps[:pos])))
            if self.b-on[-1]<kb.ticks(.115):continue
            sign=-steps[-2];routes={}
            # A neighboring finger may yield its key, but only after the
            # fork, on an untied attack, and only as the final landing.
            # No continuation may pass through another occupied voice.
            partners={p:h for h,(x,y,p,H,K,_) in enumerate(events)
                if H=='R' and K in ('place','spread','division') and p!=m and p in v and
                p not in res|fixed and p%12 not in banned and p%12 in s.pcs and
                x<=on[0]+kb.ticks(.105) and y>on[-1]+kb.ticks(.06)
                and not any(min(p,m)<z<max(p,m) for z in other)}
            def branch(name,tail,bind=False,partner=None):
                path=steps+tail;ps=[valid[x]for x in path]
                ticks=list(on)
                avail=kb.sec(self.b-on[-1])
                if tail:
                    dt=trim(median(gaps[-2:])*1.22,.092,.158)
                    if bind:
                        dt=avail/len(tail)
                        if not .09<=dt<=.178:return
                    elif avail<len(tail)*dt+.135:
                        dt=(avail-.135)/len(tail)
                        if dt<.088:return
                    for _ in tail:ticks.append(ticks[-1]+kb.ticks(dt))
                    if bind:ticks[-1]=self.b
                seq=[];ready={}
                for l,(p,t) in enumerate(zip(ps,ticks)):
                    if t<ready.get(p,-1):return
                    if t==self.b:break
                    if l+1<len(ps):
                        stop=ticks[l+1]-kb.ticks(.012 if e.organ else .017)
                        if p%12 not in s.pcs:stop=min(stop,t+kb.ticks(.177))
                    else:stop=self.b if p in e.path[i+1] else self.b-kb.ticks(.025)
                    if bind and l==len(ps)-2:stop=max(stop,self.b-min(50,kb.ticks(.023)))
                    if stop-t<kb.ticks(.038):return
                    ready[p]=max(stop+kb.ticks(.051),t+kb.ticks(.148))
                    seq.append((t,stop,p,'R','practice',True))
                if m%12 in s.must and sum(b-a for a,b,p,*_ in seq if p==m)<.205*(self.b-self.a):return
                give=None
                if partner is not None:
                    x,y,*_=events[partner]
                    lift=ticks[-1]-kb.ticks(.093)
                    if not on[-1]<lift<y or lift-x<max(.28*(self.b-self.a),kb.ticks(.135)):return
                    give=(partner,lift)
                routes[name]=dict(events=seq,keys=ps,steps=path,on=ticks,bound=bind,handoff=give)
            branch('space',[])
            if 'space' not in routes:continue
            if sign in valid and kind!='tremolo':
                branch('back',[sign,0])
                for count in (2,3,4):
                    tail=[k*sign for k in range(1,count+1)]
                    if tail[-1] not in valid:
                        landing=pitches.get(tail[-1])
                        if landing in partners and abs(landing-dest)<=5 and i not in kb.cad.starts and i not in kb.cad.land:
                            valid[tail[-1]]=landing
                            branch('through',tail,False,partners[landing])
                            del valid[tail[-1]]
                        break
                    end=valid[tail[-1]]
                    if end==dest and valid[tail[-2]] not in e.path[i+1] and end not in e.carry[i+1] and not getattr(after,'hemi',0) and not getattr(after,'terminal',False):
                        branch('through',tail,True)
                    if 'through' not in routes and end%12 in s.pcs and abs(end-dest)<=4:
                        branch('through',tail)
                    if 'through' in routes:break
            yield dict(j=j,home=m,keys=keys,on=on,routes=routes,source=src,kind=kind,rank=r,d=d,direction=sign,
                toward=int(dest>m)-int(dest<m))
