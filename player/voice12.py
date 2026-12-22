"""Choose whether, where and how to divide a held interval.
All rhythm history goes through the committed keyboard. A projected outcome
can be evaluated before committing it, but is never stored as performance.
"""
from functools import lru_cache
from pathlib import Path
from copy import copy
import math,json
import numpy as np
import voice11,poly10,division12,meter12,gait12,cadence9
from keybed import tick,MS

AXES=('divide room after_motion after_quiet after_bar opening last_cycle slope '
      'accent approach arrived inner_reply already_busy recovery near_end '
      'retreat busy_retreat plain_retreat end_retreat '
      'follow step land direction inner lead held first_echo rhythmic_echo '
      'old_echo transform speedup relax shifted placement shape_fit length '
      'contain simultaneous answer contrast metrical source gap_echo gap_transfer gap_return').split()
def features(**kwargs):
    return [float(kwargs.get(k,0)) for k in AXES]
@lru_cache(None)
def policy():
    p=json.loads(Path('models/policy12.json').read_text())
    assert p['axes']==AXES
    return np.asarray(p['weights'])

@lru_cache(32768)
def patterns(bass,b,beat,d,sig,pcs,must,degrees,m,dest,valid,tempo,bind,return_home,reserve,following):
    # Index by harmonic spelling, metrical phase and approximate speed.
    # No tendency or history in this cache. Retime against the real period.
    from figures import Slot
    s=Slot(b,bass,0.,d,0,0,'_','_',pcs,must,dict(degrees),sig,beat)
    return division12.options(s,m,dest,dict(valid),d*tempo,can_bind=bind,
              must_return=return_home,reserved=reserve,following=following,limit=11)

def contour(seq):
    return tuple((b>a)-(b<a) for a,b in zip(seq,seq[1:]))
def metric(seq,t,end):
    return tuple(round(12*(x-t)/(end-t)) for x in seq if x<end)
def heard_cells(row,t,end):
    # Keep the sounding voice in the original trace. Rhythmic cells
    # begin with the first fresh attack, even after a tie.
    result=[]
    for r,line in enumerate(row['strikes']):
        if len(line)<2:continue
        pitches=tuple(m for m,a,b in line)
        if len(set(pitches))<2:continue
        times=tuple(a for m,a,b in line)
        gaps=[b-a for a,b in zip(times,times[1:])]
        if min(gaps)<45:continue
        result.append(dict(rank=r,pattern=metric(times,t,end),keys=pitches,
                      direction=contour(pitches),rate=round(960*(len(times)-1)/sum(gaps),3),
                      ticks=times,stop=line[-1][-1],slot=row['slot']))
    return result

class Player(voice11.Player):
    def __init__(self,env,kb,seed,mode,*,params=None,decisions=None,draw12=None,depth=2,
                 hide_rhythm=(),meter_mask=(),source_mask=(),breath=True,spacing=True,**kwargs):
        super().__init__(env,kb,seed,mode,**kwargs)
        self.w12=policy() if params is None else params
        self.decisions=decisions;self.depth=depth;self.breath=breath
        self.draw12=self.seed if draw12 is None else draw12
        self.hide_rhythm=set(hide_rhythm);self.meter_mask=set(meter_mask)
        self.source_mask={tuple(a) for a in source_mask}
        self.spacing=bool(spacing and env.cycles==1)
        self.prev_late=None
        self.listener=meter12.Listener(env)
        self.touch=None;self.rhythms={};self.cells=[]
        self.pending=None
    def choose12(self,i,j,base,X):
        x=np.array(X,float);base=np.array(base,float)
        z=base+x@self.w12
        rng=np.random.default_rng([self.draw12,12,i,j,555])
        idx=int(np.argmax(z+rng.gumbel(size=len(z))))
        if self.decisions is not None:self.decisions.append((x,idx,meter12.soft(z),meter12.soft(base)))
        return idx
    def start(self,i):
        super().start(i)
        self.listener.begin(self.env.sl[i])
        self.pending=None
    def hear(self,i):
        super().hear(i)
        row=self.log[-1];s=self.env.sl[i];t=self.a;end=self.b
        notes=[n for n in self.kb.notes[self.initial:] if n['hand']=='R']
        # Use key-downs only, irrespective of which proposal generated them.
        attacks=[n['a'] for n in notes]
        row['heard_beats']=self.listener.add(attacks,t,end)
        fresh={(n['m'],n['a']) for n in notes}
        row['strikes']=[[x for x in part if tuple(x[:2]) in fresh] for part in row['voices']]
        if self.spacing and end==self.kb.stop:
            kb=self.kb;span=kb.sec(kb.stop-kb.start)
            self.prev_late=any(n['hand']=='R' and n['m']>=48 and kb.sec(n['u']-n['a'])>=.03
                    and max(.16,span*.25)<kb.sec(n['a']-kb.start)<span-min(.08,.12*span)
                    for n in kb.notes[kb.first:])
            row['late_attack']=self.prev_late
        cells=heard_cells(row,t,end)
        # A two-note pickup becomes a three-note source only after
        # the next figure actually supplies the third note.
        if self.cells:
            for cell in self.cells[-1]:
                part=row['strikes'][cell['rank']]
                if not part or len(cell['ticks'])!=2 or part[0][1]-cell['stop']>165:continue
                q,y,_=part[0]
                if abs(q-cell['keys'][-1]) not in (1,2) or y-t>95:continue
                cell['keys']+=(q,);cell['ticks']+=(y,)
                cell['direction']=contour(cell['keys'])
        self.rhythms.setdefault(s.local,[]).append(cells)
        self.cells.append(cells)
        if self.pending is not None:
            # Commit the execution state only if the intended keys really
            # arrived, and reconstruct the new residual from the played time.
            timing=self.pending
            match=[]
            for index,(m,x) in enumerate(zip(row['keys'],row['onsets'])):
                if x==end:continue
                physical=next((q for q in notes if m==q['m'] and q['a']==x),None)
                if physical is None and index==0:
                    physical=next((q for q in self.held if q['m']==m and q['u']>t),None)
                if physical is None:break
                match.append(physical)
            n=len(row['keys'])-int(row['action']=='bind')
            row['division_verified']=len(match)==n
            if len(match)==n:
                self.touch=dict(timing['state'])
                if timing['pairs']:
                    pair=timing['pairs'][-1];j=pair['i']+1
                    actual=self.kb.sec(match[j]['a']-t)
                    self.touch['residual']+=(actual-timing['on'][j])/(pair['end']-pair['start'])
                row['actual_ticks']=[g['a'] for g in match]
    def project(self,i,events,quiet,mode):
        # A repeated grip can force simultaneous keys apart even when each
        # individual key has recovered. Trial the exact ordered action
        # before a delayed first tap can occupy its own later return.
        kb=self.kb
        active=[(n,n['u'],n['off']) for n in self.held]
        stats=kb.count.copy();previous=self.log[-1].copy()
        proposal=self.arrange(i,events.copy(),quiet,mode)
        proposal=self.support(i,proposal,quiet)
        proposal=kb.cad.arrange(i,proposal,kb)
        row=self.log[-1]
        if row['action']=='base':return proposal
        bed=copy(kb);bed.keys=kb.keys.copy();bed.notes=[]
        bed.groups=[(t,v.copy()) for t,v in kb.groups[-2:]]
        bed.count=kb.count.copy()
        try:
            bed.commit(proposal,i,self.b)
            played={(n['m'],n['a']) for n in bed.notes}
            accepted=all((m,x) in played or x==self.b or
                   (x==self.a and any(n['m']==m and n['u']>x for n in self.held))
                   for m,x in zip(row['keys'],row['onsets']))
        except ValueError:accepted=False
        if accepted:return proposal
        for n,u,off in active:n.update(u=u,off=off)
        self.log[-1]=dict(previous,withdrawn=row['type'])
        self.due=None;self.pending=None
        kb.count=stats;kb.count['gesture_withdrawn']+=1
        return kb.cad.arrange(i,events,kb)
    def candidate_set(self,i,actions):
        e=self.env;s=e.sl[i];kb=self.kb;v=e.path[i];w=e.path[i+1];after=e.sl[i+1]
        t,end=self.a,self.b;span=kb.sec(end-t)
        base={m:j for j,(a,b,m,h,k,_) in enumerate(actions)
              if h=='R' and m in v and k in ('place','spread','resolution','division')}
        held={n['m']:n for n in self.held if n['u']>t}
        active=set(held)|set(base)
        right=[(a,b,m) for a,b,m,h,k,_ in actions if h=='R']
        strand=any(h=='R' and k=='strand' for _,_,_,h,k,_ in actions)
        if strand:active.discard(v[-1])
        banned=cadence9.excluded(s)
        occupied={m for a,b,m in right}|set(v)|set(held)
        reserved={after.b}
        if after.event in e.extra:reserved.add(after.b+12)
        low=s.b+12*int(s.event in e.extra)
        tempo=round((kb.mpb/1e6)*12)/12
        for r,m in enumerate(v):
            if getattr(self,'support21',None) and m not in self.support21:continue
            if m not in active or m in e.carry[i] or m in e.enter[i]&e.leave[i]:continue
            if sum(n==m for a,b,n in right)>1:continue
            a=t if m in held else actions[base[m]][0]
            if a-t>kb.ticks(min(.15,.24*span)):continue
            others=occupied-{m}
            lo=max(low,max(others)-13,max([q for q in others if q<m],default=low))
            hi=min(85,min(others)+13,min([q for q in others if q>m],default=85))
            valid={k:q for k,q in poly10.scale(s,m,getattr(self,'reach',4)).items() if lo<q<hi and q%12 not in banned and
                   (q==m or q not in others and q not in reserved and
                    (q not in kb.keys or kb.keys[q]['off']<=kb.abs(t)+20*MS))}
            if len(valid)<2 or 0 not in valid:continue
            dest=w[r]
            bind=(dest not in others|reserved|e.carry[i+1] and dest not in (s.b,low)
                  and m not in e.leave[i] and not getattr(after,'hemi',0) and not getattr(after,'terminal',False))
            reserve=reserved|e.enter[i+1]
            # A promised destination can coincide with a prescribed entry.
            # Reserve it for the boundary and reject any earlier conflict.
            block=reserve-{dest} if bind else reserve
            widths=[s.d]
            if s.d>=1.96:widths.append(1.)
            if s.d>=2.96:widths.append(2.)
            seen=set()
            for width in widths:
                skip=s.d-width
                source=getattr(self,'patterns',patterns)(s.bass,s.b,(s.beat+skip)%e.meter,width,s.sig,tuple(s.pcs),tuple(s.must),
                        tuple(sorted(s.degrees.items())),m,dest,tuple(valid.items()),tempo,bind,
                        m in e.leave[i],frozenset(block),frozenset(w))
                for f in source:
                    ps=f['keys'];bound=f['bind']
                    if len(ps)<(3 if bound else 2) or ps[0]!=m:continue
                    if bound and (ps[-1]!=dest or ps[-2] in w or abs(ps[-2]-dest)>2):continue
                    if not bound and (ps[-1]%12 not in s.pcs or (m in e.leave[i] and ps[-1]!=m)):continue
                    if any(k in reserve for k in (ps[1:-1] if bound else ps[1:])):continue
                    if any(q==p for q,p in zip(ps,ps[1:])):continue
                    if any(p%12 in banned for p in (ps[:-1] if bound else ps)):continue
                    if len(ps)>=5 and len(set(ps))==2:continue
                    # On long notes the same motion can occupy only the
                    # last pulse. The held first pitch is never rearticulated.
                    dur=width/s.d*span
                    on=[0.]+[span-dur+u*dur/(tempo*width) for u in f['on'][1:]]
                    # Keep the notated subdivision whenever the actual
                    # passing notes can be released and connected in time.
                    written=f['source']['written_ticks']
                    total=sum(written)
                    if total and len(written)==len(on)-int(bound):
                        gaps=[dur*x/total for x in written]
                        if min(gaps)>.090 and all(q%12 in s.pcs or z<(.198 if bound and j==len(gaps)-1 else .258)
                            for j,(q,z) in enumerate(zip(ps,gaps))):
                            on=[0.]+[span-dur+sum(gaps[:j]) for j in range(1,len(on))]
                    if bound:on[-1]=span
                    if on[1]-kb.sec(a-t)<.085:continue
                    attack=tuple(t+kb.ticks(x) for x in on)
                    if (attack,ps) in seen:continue
                    seen.add((attack,ps))
                    if m%12 in s.must:
                        coverage=sum(u-x for p,x,u in zip(ps,on,on[1:]+[span]) if p==m)-kb.sec(a-t)
                        if coverage<.235*span:continue
                    if not bound and ps[-1] in reserve and span-on[-1]<.171:continue
                    # Reject a new unprepared chromatic collision with the
                    # existing strand. Preserve a real step for outside notes.
                    conflict=False
                    for l,(p,x,u) in enumerate(zip(ps,on,on[1:]+[span])):
                        if x>=span or p%12 in s.pcs:continue
                        if l==0 or l+1==len(ps) or max(abs(p-ps[l-1]),abs(p-ps[l+1]))>2:conflict=True;break
                        if any(q%12 not in s.pcs and y<t+kb.ticks(u) and z>t+kb.ticks(x)
                               for y,z,q in right):conflict=True;break
                    if conflict:continue
                    yield dict(m=m,rank=r,keys=ps,on=on,attack=attack,a=a,index=base.get(m),
                         held=held.get(m),source=f,bind=bound,skip=skip,other=strand,
                         reserve=reserve,span=span,weight=f['weight'],previously=m in held)
    def transformed(self,c,i):
        """Re-use two *heard* intervals of a prior line at half length.
        The old rhythm can pass to another part. A new terminal chord
        member sustains the freed time. Do not halve a two-note trill.
        """
        if c['previously'] or i in self.hide_rhythm or self.depth<2 or len(c['keys'])<3+int(c['bind']):return
        s=self.env.sl[i];ps=c['keys'];d=contour(ps[:3])
        if len(set(ps[:3]))<3:return
        previous=self.rhythms.get(s.local,[])
        for lag,older in enumerate(previous[::-1][:8],1):
            for src in older:
                x=src['ticks']
                if len(x)<3 or src['direction'][:2]!=d or len(set(src['keys'][:3]))<3:continue
                prior_start=tick(self.env.sl[src['slot']].t)
                if x[0]-prior_start>105:continue
                g=[round((b-a)/40)*20 for a,b in zip(x[:2],x[1:3])]
                if sum(g)>min((self.b-self.a)*.7,850) or min(g)<self.kb.ticks(.092):continue
                if ps[1]%12 not in s.pcs and g[1]>self.kb.ticks(.246):continue
                offset=c['a']-self.a
                end=offset+g[0]+g[1]
                if end>=(self.b-self.a)*.82:continue
                times=[0.,self.kb.sec(offset+g[0]),self.kb.sec(end)]
                if len(ps)>3:
                    rate=(c['span']-times[2])/(c['span']-c['on'][2])
                    times.extend(times[2]+(v-c['on'][2])*rate for v in c['on'][3:])
                if any(q%12 not in s.pcs and b-a>.19 for a,b,q in zip(times,times[1:],ps)):continue
                yield dict(c,on=times,attack=tuple(self.a+self.kb.ticks(x) for x in times),
                      twice=[src['slot'],src['rank'],lag],skip=0.,weight=c['weight']*.83)
                return
    def perform_choice(self,i,c,events):
        s=self.env.sl[i];kb=self.kb;e=self.env;v=e.path[i];w=e.path[i+1]
        t,end=self.a,self.b
        m=c['m'];r=c['rank'];ps=c['keys'];bound=c['bind'];a=c['a']
        note=c['held'];reserve=c['reserve'];span=c['span']
        rng=np.random.default_rng([self.seed,i,7821])
        diag=kb.memory.previous or {}
        state=None if i in self.hide_rhythm or not self.depth else self.touch
        def fail(why):
            self.log[-1]['rejection']=why
            return False
        timing=gait12.phrase(c['on'],ps,span,rng,bind=bound,timing=kb.memory.feel,
               feel=diag.get('feel',False),last=state,bpm=60*s.d/span,
               meter=e.meter,beat=s.beat,accent=s.beat==0)
        if not timing:return fail('timing')
        if hasattr(self,'inflect') and not c.get('twice'):
            timing=self.inflect(i,ps,c['source']['steps'],span,bound,timing,start=kb.sec(a-t),written=True)
        if c.get('revive'):
            timing=self.restore13(c,timing)
        on=[t+kb.ticks(x) for x in timing['on']];on[0]=a
        if bound:on[-1]=end
        if on[1]-a<kb.ticks(.072):return fail('initial_grace')
        if m in e.enter[i] and (a!=t or on[1]-a<kb.ticks(.086)):return fail('entry')
        if m in e.leave[i] and (ps[-1]!=m or bound or end-on[-1]<kb.ticks(.116)):return fail('approach')
        seq=[];ready={}
        for j,(q,x) in enumerate(zip(ps,on)):
            if j+1<len(ps):
                u=min(on[j+1]-1,t+kb.ticks(timing['off'][j]))
                if q%12 not in s.pcs:
                    if on[j+1]-x>kb.ticks(.27):return fail('dissonance')
                    u=min(u,x+kb.ticks(.169))
                if bound and j==len(ps)-2:
                    u=max(u,end-min(52,kb.ticks(.024)))
                    if q%12 not in s.pcs and u-x>kb.ticks(.186):return fail('suspension')
            elif bound:
                if kb.abs(end)<ready.get(q,-1):return fail('unavailable')
                if q in kb.keys and q!=m:
                    old=kb.keys[q]
                    if kb.abs(end)<max(old['off']+50*MS,old['onset']+147*MS):return fail('bound_reset')
                break
            elif q in e.leave[i] or (q in w and q not in reserve):u=end
            elif q in reserve:u=end-kb.ticks(.057)
            else:u=end-kb.ticks(.014 if e.organ else .033)
            if u-x<kb.ticks(.031):return fail('short')
            if j or note is None:
                if q in kb.keys and (q!=m or note is None):
                    old=kb.keys[q]
                    if kb.abs(x)<max(old['off']+50*MS,old['onset']+147*MS):return fail('reset')
                if kb.abs(x)<ready.get(q,-1):return fail('repeated')
            ready[q]=max(kb.abs(x)+147*MS,kb.abs(u)+50*MS)
            if q in reserve and ready[q]>kb.abs(end):return fail('reserved')
            seq.append((x,u,q,'R','diminution-'+'TAS'[r],True))
        # Require the occupied time, not just one token attack.
        if m%12 in s.must and sum(u-x for x,u,p,*_ in seq if p==m)<(end-t)*.205:return fail('coverage')
        if note is not None:note.update(u=seq[0][1],off=kb.abs(seq[0][1]))
        else:events[c['index']]=seq[0]
        events.extend(seq[1:])
        if 'retrieved' in timing:self.log[-1]['retrieved']=timing['retrieved']
        if bound:self.due=(r,ps[-1])
        f=c['source']
        self.pending=timing
        self.log[-1].update(action='bind' if bound else 'line',type='diminution',family=f['family'],
           keys=ps,rank=r,onsets=on,steps=f['steps'],timing=timing,relation=f['relation'],
           score=f['source'],nominal=c['attack'],pickup=c['skip'],twice=c.get('twice'),
           model_beat=c['beat'],answer_to=c['echo'],likelihood=round(c['score'],5))
        kb.count['divided']+=1
        return True
    def arrange(self,i,events,quiet,mode):
        e=self.env;kb=self.kb;s=e.sl[i]
        if (not e.guarded or quiet or i+1==len(e.sl) or getattr(s,'hemi',0) or i in self.omit
            or kb.sec(self.b-self.a)<.29):
            return super().arrange(i,events,quiet,mode)
        proposed=events.copy()
        self.entry(i,proposed)
        # An ordinary six-figure reading has no variation arc to fill.
        # Leave the fingers free for a written resolution or an existing
        # moving line, and admit optional motion at the performed rate.
        if self.spacing and not e.score[s.event]['multi'] and not hasattr(s,'approach'):
            import space12
            prob=space12.estimate(e.x[s.event],kb.sec(self.b-self.a),self.prev_late)
            self.log[-1]['late_probability']=round(prob,6)
            probability=(.065+1.03*prob if hasattr(self,'restore13') else .14+1.20*prob)
            if np.random.default_rng([self.seed,883,i]).random()>min(1.,probability):
                self.log[-1]['subdivision']='space'
                return proposed
        cands=list(self.candidate_set(i,proposed))
        if not cands:return super().arrange(i,events,quiet,mode)
        old=set()
        for c in cands[:]:
            for u in self.transformed(c,i):
                k=(u['keys'],u['attack'])
                if k not in old:cands.append(u);old.add(k)
        depth=self.depth if i not in self.hide_rhythm else 0
        L=self.listener;h=L.history
        mode_depth=0 if i in self.meter_mask else depth
        def forecast(history):
            a=len(history)
            z=meter12.predict(a,L.size,L.cycle,L.total,history,L.bank,L.period,mode_depth)
            if mode_depth==2:
                # Partial pooling. A different variation can have a new pace.
                z=.40*z+.60*meter12.predict(a,L.size,L.cycle,L.total,history,L.bank,L.period,1)
            return meter12.soft(z)
        probs=forecast(h);beat=L.start+len(h)*L.unit
        activity=float(probs[3:].sum())
        latest=self.cells[-1] if self.cells and depth else []
        past=self.rhythms.get(s.local,[]) if depth==2 else []
        prev=latest[0] if latest else None
        busy=sum(len(a) for a in self.cells[-2:]) if depth else 0
        # Actual intervals in quarter-note ticks, independent of figure length.
        # Prefer a rhythm continued on different pitches, with room for
        # expressive displacement of the midpoint.
        def triples(ts,ps):
            for j in range(len(ts)-2):
                a,b,d=ts[j:j+3]
                if not 190<=d-a<=1220 or len(set(ps[j:j+3]))<3:continue
                if abs(ps[j]-ps[j+1])>4 or abs(ps[j+1]-ps[j+2])>2:continue
                yield a,b-a,d-b,ps[j:j+3]
        recent=[(cell['rank'],*trip) for li in self.cells[-3:] for cell in li
                for trip in triples(cell['ticks'],cell['keys']) if trip[0]>=self.a-2900] if depth else []
        backrefs=[trip for li in past[-6:] for cell in li for trip in triples(cell['ticks'],cell['keys'])]
        strand=any(c['other'] for c in cands)
        cad=hasattr(s,'approach');land=hasattr(s,'arrival')
        first=e.cycles>2 and s.cycle==0;last=e.cycles>2 and s.cycle==e.cycles-1
        # Density carries over from a real beat. Leave space after an
        # ornamental flurry and avoid fresh running lines at a cadence.
        room=max(-.65,min(1.,math.log2(s.d)))
        crowd=max(0.,busy-1)
        arc=math.sin(math.pi*(s.cycle+.5)/e.cycles) if e.cycles>1 else .5
        space=float(kb.sec(self.b-self.a)>.7)
        z=-.46+.64*room+.43*arc+.26*bool(prev)-.66*first-.18*last-.79*strand
        z+=1.65*(activity-.5)-.51*cad-.53*land-.50*crowd-.18*e.organ
        base=[0.,z,-1.72+.71*(1.-activity)+.54*crowd+.52*land+.36*first]
        context=[features(),features(divide=1,room=room,after_motion=bool(prev),after_quiet=not prev,
                 after_bar=bool(past),opening=first,last_cycle=last,slope=arc,accent=s.beat==0,approach=cad,
                 arrived=land,inner_reply=any(v['rank']==2 for v in latest),already_busy=strand,
                 recovery=crowd,near_end=s.local==e.sl[-1].local),
                 features(retreat=1,busy_retreat=crowd,plain_retreat=1-activity,end_retreat=land)]
        if hasattr(self,'bias13'):base=self.bias13(i,base,cands)
        gate=self.choose12(i,0,base,context)
        info=self.log[-1]
        info.update(rhythm_forecast=probs.round(5).tolist(),variants=len(cands),subdivision=['free','divide','rest'][gate])
        if gate==0:return super().arrange(i,events,quiet,mode)
        if gate==2:return proposed
        # Candidate notes cross at most one bass boundary. Evaluate the
        # metrical evidence conditionally within the current span.
        masses=[];X=[];cache={};t=self.a;end=self.b
        for c in cands:
            r=c['rank'];ps=c['keys'];attack=c['attack'];f=c['source']
            notes=[x for x in attack if x<end]
            simultaneous=0
            other=[(a,u,m) for a,u,m,hand,k,_ in proposed if hand=='R' and m!=ps[0]]
            for x in notes[1:]:
                simultaneous+=any(abs(a-x)<kb.ticks(.046) for a,u,m in other)
            fresh=([c['a']] if not c['previously'] else [])+notes[1:]+[a for a,u,m in other]
            attack_times=sorted(L.attacks+fresh)
            nb=min(5,max(1,(end-beat)//L.unit))
            bins=tuple(meter12.classify(meter12.positions(attack_times,beat+j*L.unit,L.unit)) for j in range(nb))
            if bins not in cache:
                likelihood=0.
                for j,k in enumerate(bins):
                    y=probs if j==0 else forecast(h+list(bins[:j]))
                    likelihood+=math.log(.023+y[k])
                cache[bins]=likelihood/len(bins)
            score=cache[bins]
            dur=metric(attack,t,end);d=contour(ps);step=sum(abs(m-n)<=2 for m,n in zip(ps,ps[1:]))/(len(ps)-1)
            echo=alter=answer=ret=follow=0;ref=None
            for b in latest:
                same=bool(len(dur)>1 and len(dur)==len(b['pattern']) and max(abs(q-p) for q,p in zip(dur,b['pattern']))<=1)
                if same:
                    echo=1;ref=b['slot'],b['rank']
                    if ps!=b['keys']:alter=1
                    if r!=b['rank']:answer=1
                if r==b['rank'] and abs(ps[0]-b['keys'][-1])<=2 and t-b['stop']<=155:follow=1
            for k,older in enumerate(past[-7:][::-1]):
                if any(len(dur)>1 and dur==b['pattern'] and d[:2]==b['direction'][:2] for b in older):
                    ret=.45 if k==0 else 1.;break
            run=len(set(ps))>=3
            fast='twice' in c
            lead=bool(c['bind'])
            first_step=int(d[0])
            contrast=bool(prev and prev['direction'][-1]*first_step<0)
            length=(len(ps)-3)/4
            # Relative weights within a voice; avoid awarding the most
            # legal transpositions simply because it has more choices.
            u=.42*math.log(c['weight']+.00001)+.67*score+.46*step+.54*lead+.58*run
            u+=.36*follow+.56*echo+.33*answer+.34*ret+1.45*fast+.23*(r==1)
            u-=.69*simultaneous+.45*c['other']+.21*bool(c['skip'])+.32*max(0,length)
            if strand and run and r<2:u+=.35
            if len(set(ps))==2 and len(ps)>3:u-=.55
            if len(attack)>=3 and min(np.diff(attack))<kb.ticks(.096):u-=.30
            c.update(beat=[meter12.NAMES[j] for j in bins],score=score,echo=ref)
            exact=transfer=back=False
            skip=int(c['previously'])
            ts=(c['a'],*attack[1:])[skip:]
            for point,d1,d2,path in triples(ts,ps[skip:]):
                def close(h,k):
                    return abs(h-d1)<.20*d1 and abs(k-d2)<.20*d2 and abs(d1/(d1+d2)-h/(h+k))<.063
                for rank,a0,gap1,k,original in recent:
                    if point-a0>2900 or a0+gap1+k>point+32 or not close(gap1,k):continue
                    exact=True
                    if rank!=r and path!=original:transfer=True
                for a0,gap1,k,original in backrefs:
                    if abs((point-a0)%L.width-L.width/2)<L.width/2-125:continue
                    if close(gap1,k) and contour(path)==contour(original):
                        back=True;break
            u+=1.05*exact+.32*transfer+.52*back
            masses.append(u)
            X.append(features(gap_echo=exact,gap_transfer=transfer,gap_return=back,follow=follow,step=step,land=lead,direction=first_step,inner=r<2,lead=r==2,
                held=c['previously'],first_echo=echo and r==1,rhythmic_echo=echo,old_echo=ret,transform=alter,
                speedup=fast,relax=len(ps)<=3,shifted=bool(c['skip']),placement=(s.beat==0)*lead,
                shape_fit=score*.35,length=length,contain=run,simultaneous=simultaneous,answer=answer,
                contrast=contrast,metrical=bins[0] in (3,6,7,8),source=math.log(c['weight']+.00001)*.3))
        # Withhold one specific donor in the half-time transform alone.
        # Keep every other candidate and its random draw in the same slot.
        if self.source_mask:
            for j,c in enumerate(cands):
                if c.get('twice') and (i,*c['twice'][:2]) in self.source_mask:
                    masses[j]=-1.e6
        if hasattr(self,'mass13'):masses=self.mass13(i,masses,cands)
        idx=self.choose12(i,1,masses,X)
        if self.perform_choice(i,cands[idx],proposed):return proposed
        info['subdivision']='rejected'
        return super().arrange(i,events,quiet,mode)
