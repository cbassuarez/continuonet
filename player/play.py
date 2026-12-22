"""Sample a trained history policy and project measured keyboard gestures onto a new bass."""
from functools import lru_cache
from pathlib import Path
from collections import defaultdict
from dataclasses import asdict
import math,json
import numpy as np
import trajectories as tr,decisions as dc,voices
from figures import read
from figcheck import check

@lru_cache(None)
def bank():
    buckets=defaultdict(list)
    for row in json.loads(Path('models/touches.json').read_text()):
        assert row['ref'][0] in tr.TRAIN
        buckets[row['y']].append(row)
    return {k:(v,np.array([r['x'] for r in v]),np.array([r['dist'] for r in v])) for k,v in buckets.items()}

@lru_cache(32768)
def cdf_for(y,x):
    rows,X,dist=bank()[y]
    # Kernel conditional over records in this action class. The original
    # timbre, player ID and work ID are never selection features.
    score=np.abs(X-x)@np.array([1.35,.37,.36,.44,.18,1.9,.2,.3,.18,.42,.15,.42,.4,.23,.15,.36,.08,.23,.15,.36,.08])
    score=1.65*score+.41*dist
    return np.cumsum(np.exp(-score))

def example(y,x,u):
    rows=bank()[y][0];cdf=cdf_for(y,tuple(x))
    return rows[int(np.searchsorted(cdf,cdf[-1]*u))]

def project(fresh,grip,s):
    # Infer the stable ranks of the played example using sounding time.
    # A surplus short pitch can move off its nearest rank by a scale step.
    mass=defaultdict(float)
    for p,a,b in fresh:mass[p]+=max(0,min(b,1)-max(a,0))+.04
    base=sorted(sorted(mass,key=mass.get,reverse=True)[:3])
    if not base:return {}
    voice=dict(zip(base,grip if len(base)==3 else (grip[0],grip[-1]) if len(base)==2 else (grip[-1],)))
    for m in mass:
        if m in voice:continue
        nearest=min(base,key=lambda n:abs(n-m));n=voice[nearest];delta=m-nearest
        if abs(delta)<=2:
            keyset={(v+s.sig*7)%12 for v in (0,2,4,5,7,9,11)}|set(s.pcs)
            sign=1 if delta>0 else -1
            aux=next((n+sign*t for t in (1,2) if (n+sign*t)%12 in keyset),n)
            if s.b<aux<=84 and grip[-1]-12<=aux<=grip[0]+12 and aux not in grip:
                voice[m]=aux;continue
        voice[m]=n
    return voice

def protect(sl,path):
    enter=defaultdict(set);leave=defaultdict(set);carry=defaultdict(set)
    cp=voices.audit(sl,path)
    for a,b,x,y,j in cp['required_motion']:
        if j is None:continue
        m=path[a][j];dest=path[b][j]
        leave[a].add(m);enter[b].add(dest)
        if a and path[a-1][j]==m and sl[a-1].t+sl[a-1].d>=sl[a].t-1e-6:
            leave[a-1].add(m);carry[a].add(m)
    for i in range(1,len(sl)):
        if not hasattr(sl[i-1],'approach'):continue
        for role,j,m,dest in cadence9.motions(sl[i-1],sl[i],path[i-1],path[i]):
            if role=='tenorizans' and not sl[i-1].to_end and not getattr(sl[i-1],'voices10',False):continue
            leave[i-1].add(m);enter[i].add(dest)
    return enter,leave,carry,cp

import cadence9
import decoration9
import history as hist, touch, strands, melody, rhythm, variation, voicing8
from keybed import Bed,tick,P,MS

def rare_roll(s,v,t,end,kb,rng):
    # Two hands over a held bass. Pass through a neighbour, turn back and
    # collect. A free variant after Royer, Marche des Scythes p.22.
    b=s.b
    third=next(j for j in [3,4] if (b+j)%12 in s.pcs)
    unit=(end-t)/16
    idx=lambda j:t+round(unit*j)
    events=[]
    for j,m in enumerate([b+third,b+7,b+12],1):
        events.append((idx(j),idx(3.76),m,'L','collect',True))
    lead=b+12
    up=next(j for j in (2,1) if (lead+j-7*s.sig)%12 in (0,2,4,5,7,9,11))
    order=[b+7,lead,lead+up,lead+third,b+19,lead+third,lead,b+7,lead,lead+third,b+19]
    for j,m in enumerate(order,4):
        a=idx(j+rng.uniform(-.08,.08))
        b1=idx(j+rng.uniform(.78,.98)) if j<11 else idx(15.55)
        events.append((a,b1,m,'R','tremolo',True))
    return events

def project_slot(env,i,kb,donor,mode,rng,rare,line,probe=False):
    sl,path=env.sl,env.path
    s=sl[i];grip=path[i];k=s.event;e=env.score[k]
    t=tick(s.t);end=tick(s.t+s.d);d=end-t;duration=kb.sec(d)
    if duration<.080:raise ValueError('Figure segment below 80 ms')
    whole=e['d'];at=(s.t-e['on'])/whole;scale=s.d/whole
    final=i+1==len(sl)
    organ=env.organ
    after=sl[i+1] if not final else None
    following=set(path[i+1]) if after else set()
    enter,leave,carry=env.enter[i],env.leave[i],env.carry[i]
    fixed=enter|leave|carry
    safe=env.guarded
    hemi=getattr(s,'hemi',0)
    # A tied suspension, the actual close and the goal of a phrygian
    # cadence need an audible resolution. Interior arrivals may keep moving.
    quiet=safe and (final or bool(carry) or getattr(s,'arrival','')=='phrygian'
           or getattr(s,'to_end',False) and bool(enter|leave) or hemi>0)
    if hasattr(kb.right,'hold_bass_run') and kb.right.hold_bass_run(i):
        line=[];mode='hold'
    if quiet:line=[];mode='hold'
    elif safe and getattr(s,'approach',None) and mode=='divide' and duration<.75:mode='spread' 
    support=fixed|{next(m for m in grip if m%12==pc) for pc in s.must}
    if safe:
        support.update(m for m in grip if m%12 in {s.degrees[n] for n in (3,4,6,7,9) if n in s.degrees})
        if quiet or hasattr(s,'approach') or hasattr(s,'arrival'):support.update(grip)
    if final or i==0 or getattr(s,'sixth19',None):support.update(grip)
    next_bass=set()
    if k+1<len(env.score):
        nxt=env.score[k+1]['b'];next_bass.add(nxt)
        if k+1 in env.extra:next_bass.add(nxt+12)
    events=[]
    if not s.part:
        gate=donor['timing'][1]
        if safe and hemi>0:gate=(.90,.92,.98)[hemi-1]
        if organ:gate=max(.94,gate)
        if k+1==len(env.score):gate=.99
        for m,kind,g in [(s.b,'bass',gate)]+([(s.b+12,'octave',.94)] if k in env.extra else []):
            stop=t+round((kb.stop-t)*min(.993,g))
            if m in next_bass or m in following:stop=min(stop,kb.stop-kb.ticks(.056))
            if next_bass and min(abs(m-z)for z in next_bass)>12:
                # A jump beyond an octave needs travel before the new
                # bass attack. Never change its pitch or attack time.
                width=min(abs(m-z)for z in next_bass)
                gap=kb.ticks(.040+.009*(width-12))
                stop=min(stop,max(t+kb.ticks(.061),kb.stop-gap))
            events.append((t,stop,m,'L',kind,True))
    bottom=s.b+12*(k in env.extra)
    is_rare=(not quiet and not (safe and hasattr(s,"approach")) and not organ and duration>=1.62 and not s.part and not e['multi'] and not fixed
       and s.role in ('_','53') and s.b+19<=84 and k not in env.extra and
       (s.b+7)%12 in s.pcs and any((s.b+j)%12 in s.pcs for j in (3,4)) and
       k-kb.last_rare>=32 and not any(kb.down(m,t) for m in range(s.b+3,s.b+20))
       and not set(range(s.b+3,s.b+20))&next_bass)
    if is_rare and not (getattr(kb.right,'chain23',None) and kb.right.support21):
        kb.count['rare_candidates']+=1
        if rare or rng.random()<.0025:
            kb.last_rare=k;kb.count['rare_roll']+=1
            events+=rare_roll(s,grip,t,end,kb,rng)
            if (hasattr(kb.right,'v17') or getattr(kb.right,'guard18',False)) and k+1<len(env.score) and abs(env.score[k+1]['b']-s.b)>=9:
                # The left little finger can still be locked under the roll.
                events=[(x,min(y,kb.stop-kb.ticks(.122)),m,h,g,r) if g=='bass' else (x,y,m,h,g,r)
                        for x,y,m,h,g,r in events]
            kb.commit(events,i,end)
            return
    fresh=sorted([(m,max(0.,(a-at)/scale),(b-at)/scale) for m,a,b,h in donor['notes']
                  if not h and (not s.part or a>=at) and a<at+scale-1e-6],key=lambda n:n[1])
    mapping=project(fresh,grip,s)
    # Each pitch of an ordinary voicing is attacked at most once.
    donor_keys={}
    for m,a,b in fresh:
        if mapping[m] in grip:donor_keys.setdefault(mapping[m],(a,b))
    active={m for m in grip if kb.down(m,t)}
    desired=set(donor_keys)|support|active
    if not desired or mode in ('spread','divide'):desired.update(grip)
    if not support and len(desired)<2:desired.add(grip[-1]);desired.add(grip[0])
    if line:desired.add(grip[-1])
    if getattr(kb.right,'support21',None):
        # Select actual parts before attack scheduling and every finger check.
        # A fourth sounding support, if present, is voiced by the reader.
        desired=set(kb.right.support21)&set(grip)
        assert fixed<=desired
        support=desired.copy()
        active &= desired
        if kb.right.lead21 not in desired or kb.right.lead21 in carry:line=[]
    if hasattr(kb.right,'v17') and not quiet and kb.right.v17['sustain']>.28:
        if kb.solo is not None and abs(kb.solo-grip[-1])<=2:desired.add(grip[-1])
    free=sorted(desired-active-fixed)
    prior=env.path[i-1] if i else ()
    # No retroactive release. Continue common notes held to this boundary.
    starts={m:0 for m in fixed-active}
    stops={}
    for m in sorted(desired):
        on,off=donor_keys.get(m,(0.,rng.uniform(.65,.95)))
        gate=min(1.,max(.31,off))
        if mode=='hold':gate=max(.88,gate)
        if organ:gate=max(gate,.955)
        if safe and m in support:gate=max(gate,.80)
        if final:gate=.985
        if m in following and m not in env.enter[i+1] and (
                duration<.74 or grip==path[i+1] or prior==grip or organ or off>=1 or mode=='hold' or rng.random()<.43):
            gate=1.
        if m in leave:gate=1.
        if after and (m in env.enter[i+1] or (end==kb.stop and m in next_bass)):
            gate=min(gate,1.-.055/duration)
        stops[m]=min(d,round(d*gate))
    special=None;strand=[]
    if line and not final:
        rank=grip.index(kb.right.lead21) if getattr(kb.right,'lead21',None) in grip else -1
        future=path[i+1][rank] if after else grip[rank]
        reserved=(next_bass if end==kb.stop else set())|env.enter[i+1]
        proposal=melody.line_events(s,grip,kb,t,d,free,active,fixed,bottom,reserved,future,line,rng,enter,leave,carry)
        if proposal:
            special,extension,strand=proposal
            if special in free:free.remove(special)
            if extension is not None:kb.extend(special,t,extension)
            kb.count['moving_lines']+=1
    if not kb.cad and special is None and mode=='ornament' and free and duration>=.37 and not final:
        # Keep the other fingers down. Borrow motion from one connected
        # strand, including its attack asymmetry, preparation and releases.
        scale_pcs={(n+s.sig*7)%12 for n in [0,2,4,5,7,9,11]}|set(s.pcs)
        for m in sorted(free,key=lambda m:(m!=grip[-1],abs(m-grip[-1]))):
            others=desired-{m}
            allowed=[p for p in range(max(bottom+1,grip[-1]-12,m-5),min(85,grip[0]+13,m+6))
                if p%12 in scale_pcs and p not in others and p not in next_bass
                and not any(min(m,p)<q<max(m,p) for q in others)
                and (p==m or not kb.down(p,t))]
            goal=path[i+1][grip.index(m)] if after else None
            late=duration>.82 and rng.random()<.36
            a=round(d*rng.uniform(.28,.49)) if late else kb.ticks(rng.uniform(0,.048))
            z=min(d-kb.ticks(.058) if m in next_bass or (after and m in env.enter[i+1]) else d,
                  max(round(.89*d),stops[m]))
            if kb.sec(z-a)<.31:continue
            series=touch.ornament(m,allowed,kb.sec(z-a),rng,goal)
            if not series:continue
            if safe:
                if any(p%12 in cadence9.excluded(s) for p,_,_ in series):continue
                if series[-1][0]%12 not in s.pcs:continue
                if any(p%12 not in s.pcs and (u-x>.198 or j==len(series)-1 or
                       abs(series[j+1][0]-p)>2 or (j and abs(p-series[j-1][0])>2))
                       for j,(p,x,u) in enumerate(series)):continue
                if any((p-s.b)%12 in (3,4) and p%12 not in s.pcs and
                       (3 in s.degrees or 4 in s.degrees) for p,x,u in series):continue
            # A quick turn ending on a shared key can resolve right through
            # the bass change. Do not strike its landing again on the beat.
            if (m in following and m not in next_bass and m not in env.enter[i+1]
                    and kb.sec(d-a)-series[-1][1]<.50):
                series[-1]=(m,series[-1][1],kb.sec(d-a))
            if max(p for p,_,_ in series)-min(p for p,_,_ in series)>12:continue
            if any(p in kb.keys and kb.abs(t+a+kb.ticks(on))<max(kb.keys[p]['off']+51*MS,
                  kb.keys[p]['onset']+150*MS) for p,on,_ in series):continue
            if late and series[0][0]!=m:
                # A late turn may emerge from a previously sounding home key.
                strand.append((t,t+a-kb.ticks(.06),m,'R','head',False))
            strand.extend((t+a+kb.ticks(on),t+a+kb.ticks(off),p,'R','ornament',p==m)
                          for p,on,off in series)
            special=m;free.remove(m)
            kb.count['ornaments']+=1
            break
    events+=strand
    if getattr(env,'bar26',None) and mode=='divide' and kb.memory.spare(i):mode='spread'
    if special is None and mode=='divide' and len(free)>=2 and duration>=.48 and not final:
        # Break the chord over the beat. Inherit rank order and intervals
        # from the donor when its attacks really were separated in time.
        order=sorted(free,key=lambda m:donor_keys.get(m,(1.,))[0])
        offsets=[donor_keys.get(m,(.95,))[0] for m in order]
        if offsets[-1]-offsets[0]<.24 or len(set(offsets))<len(order):
            if rng.random()<.38:order.reverse()
            if len(order)==3 and rng.random()<.32:order[1:]=order[1:][::-1]
            dur=rng.uniform(.40,.74)
            offsets=[dur*j/(len(order)-1) for j in range(len(order))]
        for j,(m,a) in enumerate(zip(order,offsets)):
            starts[m]=min(round(.84*d),max(0,round(d*(a-offsets[0]))))
        source='division'
        kb.count['divisions']+=1
    else:
        lag=min(.2*duration,.074,max(0.,fresh[0][1]*duration) if fresh else .016)
        if safe and (quiet or enter):lag=min(lag,.012)
        if probe:lag=.16*duration
        if len(free)>1 and (mode=='spread' or probe or rng.random()<(.36 if organ else .72)):
            times=touch.roll(free,duration,rng)
            kb.count['finger_rolls']+=1
            source='spread'
        else:
            times=[(m,0.) for m in free]
            source='place'
            if len(free)>1:kb.count['blocks']+=1
        for m,on in times:
            if safe and m in support:on=min(on,.115,.22*duration)
            starts[m]=kb.ticks(lag+on)
    for m in sorted(desired):
        if m==special:continue
        a=starts.get(m,0)
        z=max(stops[m],a+min(round(.15*d),kb.ticks(.11)))
        z=min(z,d)
        if probe and m not in fixed:z=min(z,max(a+kb.ticks(.055),round(.52*d)))
        if m in active:
            kb.extend(m,t,t+z)
        else:
            events.append((t+a,t+z,m,'R','resolution' if m in fixed else source,m in support))
    if hasattr(kb.right,"project"):
        kb.commit(kb.right.project(i,events,quiet or probe,mode),i,end)
        return
    if kb.right:
        events=kb.right.arrange(i,events,quiet or probe,mode)
        events=kb.right.support(i,events,quiet or probe)
    if kb.cad:events=kb.cad.arrange(i,events,kb)
    kb.commit(events,i,end)

class Env:
    """The written bass and a draw from the learned structural grip posterior."""
    def __init__(self,text,bass=None,key='C',meter=3,bpm=78,passes=1,instrument='harpsichord',seed=19,
                 finish=None,octaves=(),seconds=None,title='Realization',closing='key',guarded=True,sixth_model=None,reading=False):
        if instrument not in ('organ','harpsichord') or bpm<=0 or meter<=0:raise ValueError('Check instrument, bpm, meter')
        if seconds:
            body=text.strip().removeprefix('|:').removesuffix(':|')
            tail=read(finish,key,meter)['length'] if finish else 0
            passes=max(1,round((seconds*bpm/60-tail)/read(body,key,meter,bass)['length']))
            text=body
        if not isinstance(passes,int) or passes<1:raise ValueError('Use positive passes')
        src,sl,score,markers,line=dc.written(text,key,meter,bass,passes,finish)
        self.n=len(src['events']);self.cycles=len(markers)
        self.extra={j*self.n+int(k) for j in range(self.cycles) for k in octaves}
        self.guarded=guarded
        self.cadences=cadence9.plan(sl,score,src,meter,closing) if guarded else {}
        self.regions19=dc.sixth19.mark(sl,sixth_model) if sixth_model and guarded else []
        self.graph=[];self.reading=reading
        if reading:
            import reader
            self.board=reader.Board(sl,src['tonic'],self.extra)
            self.path=[None]*len(sl)
            self.enter,self.leave,self.carry,self.cp=reader.empty()
        else:
            self.path=dc.grip_path(sl,src['tonic'],seed,self.extra,self.graph)
            self.enter,self.leave,self.carry,self.cp=protect(sl,self.path)
        self.initial=tuple(self.path)
        self.src,self.sl,self.score,self.markers,self.line=src,sl,score,markers,line
        self.organ=instrument=='organ';self.bpm=bpm;self.meter=meter;self.seed=seed
        self.x=np.asarray([tr.state(score,k) for k in range(len(score))],np.float32)
        self.parts=[[] for _ in score]
        for i,s in enumerate(sl):self.parts[s.event].append(i)
        self.qlen=src['length']
        self.tag=dict(input=src['text'],expanded=line,sig=src['sig'],key=key,meter=meter,bpm=bpm,title=title,
                      bass_inferred=src['inferred'],instrument=instrument,seed=seed)

@lru_cache(None)
def profiles():return dict(np.load('models/profiles.npz',allow_pickle=False))
@lru_cache(None)
def selected():return dict(np.load('models/reinforced.npz',allow_pickle=False))

# Heads choose a phrase profile, a performance window and a way to articulate
# that window. All three see executed feedback and share the terminal return.
def blank():return dict(strand=np.zeros((4,23)),phrase=np.zeros((7,23)),gesture=np.zeros((24,33)),touch=np.zeros((4,33)))

def choose(base,ctx,noise,head,params,trace):
    logits=base+params[head]@ctx
    ix=int((logits+noise).argmax())
    if trace is not None:trace[head].append((base,ctx,ix))
    return ix,logits

def run(*args,**kw):
    if kw.get('right')=='phrase':
        import voice18
        return voice18.conduct(_run,args,kw)
    if kw.get('right')=='graces':
        import voice17
        return voice17.conduct(_run,args,kw)
    if kw.get('right')=='clausula':
        import voice16
        return voice16.conduct(_run,args,kw)
    if kw.get('right')=='hands':
        import voice15
        return voice15.conduct(_run,args,kw)
    return _run(*args,**kw)

def _run(env,seed,params,trace=None,probe=-1,forced_rare=-1,history='played',detail=False, memory='tuned', timing='auto', adjustment=None, memory_trace=None, edit=None, choice_seed=None, right="v9", rh_options=None):
    env.path=list(env.initial)
    for s in env.sl:s.voices10=(right!="v9")
    if getattr(env,'reading',False):
        import reader
        env.enter,env.leave,env.carry,env.cp=reader.empty()
    else:env.enter,env.leave,env.carry,env.cp=protect(env.sl,env.path)
    rng=np.random.default_rng(seed)
    N=len(env.score)
    # Separate streams per bass event. A change in execution cannot displace
    # a later random draw. Matched counterfactuals share all exogenous noise.
    noise=rng.gumbel(size=(N,35))
    uniforms=rng.random(N)
    execution=rng.integers(2**32,size=N)
    book=profiles()
    state=hist.start()
    kb=Bed();kb.last_rare=-100;kb.solo=None
    kb.right=None;kb.cad=None
    pulse=None
    if right in ('inflected','practice','hands','clausula','graces','phrase'):
        import cadence11,voice13,breath13
        kb.cad=cadence11.Player(env,seed)
        if right=='practice':import voice14
        cls=voice14.Player if right=='practice' else voice13.Player
        if right in ('clausula','graces'):
            import voice16
            cls=voice16.Player
            if right=='graces':
                import voice17
                cls=voice17.Player
            kb.cad=voice16.Cadence(env,seed)
        if right=='phrase':
            import voice18
            cls=voice18.Player
        if right=='hands':
            import voice15
            cls=voice15.Player
            if getattr(env,'ornaments20',False):
                if env.reading:
                    import reader
                    cls=reader.Player
                else:
                    import voice20
                    cls=voice20.Player
        kb.right=cls(env,kb,seed,right,**(rh_options or {}))
        if kb.right.breath:pulse=voice18.Pulse(env) if right=='phrase' else voice16.Pulse(env) if right in ('clausula','graces') else breath13.Pulse(env)
    elif right=='division':
        import cadence11,voice12,tempo12
        kb.cad=cadence11.Player(env,seed)
        kb.right=voice12.Player(env,kb,seed,right,**(rh_options or {}))
        if kb.right.breath:pulse=tempo12.Pulse(env)
    elif right=='ensemble':
        import voice11,cadence11
        kb.cad=cadence11.Player(env,seed)
        kb.right=voice11.Player(env,kb,seed,right,**(rh_options or {}))
    elif right!='v9':
        from poly10 import Player
        kb.right=Player(env,kb,seed,right,**(rh_options or {}))
    import performer9
    controller=performer9.Player if memory in performer9.MODES else variation.Player
    if getattr(env,'bar26',None):
        import passage26
        controller=passage26.Player
    kb.memory=controller(env,seed if choice_seed is None else choice_seed,memory,timing,adjustment,memory_trace,edit)
    acts=[];measure=[];log=[];bankrows=[]
    previous=np.zeros(18);older=np.zeros(18);total=np.zeros(18)
    dev=0.;z0=0
    strand_noise=rng.gumbel(size=(env.cycles,4))
    strand_seeds=rng.integers(2**32,size=env.cycles)
    for k,(e,x) in enumerate(zip(env.score,env.x)):
        j,slot=divmod(k,env.n)
        if slot==0 and j and j<=env.cycles:
            kb.memory.remember(kb,j-1)
        if slot==0 and j<env.cycles:
            if j:
                older=previous
                previous=(np.mean(bankrows,axis=0)-book['mu'])/book['sd']
                previous=previous.clip(-3.,3.)
                total+=previous
                bankrows=[]
            if history=='reset':
                # Diagnostic. Wipe only learned history. Physical keys stay down.
                state=hist.start();previous=np.zeros(18);older=np.zeros(18);total=np.zeros(18)
            progress=j/max(1,env.cycles-1)
            sel=[0,1,4,6,8,10]
            f=np.concatenate(([1.,progress,4*progress*(1-progress),float(j==0),float(j==env.cycles-1),
                               x[0],x[4]],previous[sel],(previous-older)[sel[:4]],(total/max(j,1))[sel]))
            profile,phase_logits=choose(book['logmix'],f,noise[k,:7],'phrase',params,trace)
            z0=k
            density=book['center'][profile,0]
            base=np.array([1.15, .16, -.21+.4*density, -.76+.7*density])
            style,style_logits=choose(base,f,strand_noise[j],'strand',params,trace)
            strand=strands.line(style-1,env.qlen,np.random.default_rng(strand_seeds[j])) if style and not getattr(kb.memory,"period26",False) else []
            strand=kb.memory.compose(j,style,strand,strand_seeds[j])
            voicing8.refine(env,kb,j,strand,seed,protect)
            local=[(tick(a+j*env.qlen),tick(b+j*env.qlen),p) for a,b,p in strand]
        h=book['center'][profile]
        baseline,hidden=hist.predict(x,state)
        obs=state[0]
        ctx=np.concatenate(([1.,x[0],x[3],x[5],x[7],float(k==z0),float((k+1)%env.n==0),
                           k/max(1,N-1)],obs[:14],previous[[0,1,4,6,8]],h[[0,1,4,6,8,13]]))
        y,logits=choose(baseline+.84*book['bias'][profile],ctx,noise[k,7:31],'gesture',params,trace)
        donor=example(y,x,uniforms[k])
        dv=donor['timing'][0]
        dev=pulse.advance(k,x,dv,kb,dev) if pulse else rhythm.pulse(dev,dv,x)
        mpb=round(60000000*math.exp(dev)/env.bpm)
        if kb.cad:mpb=round(mpb*kb.cad.tempo(k))
        kb.begin(e,k,mpb)
        secs=kb.sec(kb.stop-kb.start)
        sample=hist.codebook()[2][y]
        # Instrument and user priors. Fit the residual preferences during
        # reinforcement. The rare two-hand study has its own eligibility cap.
        options=np.array([.70-.84*env.organ, .10+.7*sample[1]+.65*env.organ+.34*h[1],
            -.62+.54*sample[4]+.44*h[4]+.25*min(1.,secs-1),
            -.96+.46*sample[13]+.63*h[13]+.47*min(1.5,secs-.75)])
        if env.guarded:
            options[3]+=decoration9.bias(env,k)
            first_slot=env.sl[env.parts[k][0]]
            if getattr(first_slot,'hemi',0)>0:options+=np.array([.5,.7,-4.,-5.])
            if hasattr(first_slot,'approach'):options+=np.array([.1,.22,-.8,.20])
            if getattr(first_slot,'to_end',False):options+=np.array([.2,.6,-1.,-.6])
            if k==N-1:options[2:]-=30.
        if secs<.48:options[2]-=8
        if secs<.37:options[3]-=8
        modeid,mlogits=choose(options,ctx,noise[k,31:],'touch',params,trace)
        mode=('spread','hold','divide','ornament')[modeid]
        erng=np.random.default_rng(execution[k])
        for i in env.parts[k]:
            seg=env.sl[i]
            t=tick(seg.t);end=tick(seg.t+seg.d)
            if kb.cad:kb.cad.within_bass(i,kb)
            if kb.right:kb.right.start(i)
            if kb.memory.live and j<env.cycles:
                local=kb.memory.advance(kb,j,i,seed,protect)
            line=[(a-t,b-t,p) for a,b,p in local if t<=a<end]
            if kb.right:
                kb.right.prepare(i,protect)
            if right in ('hands','clausula','graces','phrase'):
                kb.right.segment(i,project_slot,donor,mode,execution[k],k==forced_rare,line,k==probe)
            else:
                project_slot(env,i,kb,donor,mode,erng,k==forced_rare,line,k==probe)
                if kb.right:kb.right.hear(i)
            # Keep track of the exposed pitch, not the last finger in a roll.
            sample_at=t+int(.82*(end-t))
            down=[p for p,r in kb.keys.items() if r['hand']=='R' and r['a']<=sample_at<r['u']]
            kb.solo=max(down,default=next((r['m'] for r in reversed(kb.notes) if r['hand']=='R'),None))
        observed,v,feedback=kb.finish()
        if history=='intent':feedback=hist.observe(donor['notes'])[2]
        if history=='empty':feedback=hist.start()[0]
        bankrows.append(feedback)
        state=feedback,hidden
        if detail:
            prob=hist.softmax(logits)
            log.append(dict(action=y,prob=float(prob[y]),observed=observed,profile=profile,mode=mode,strand=style,
                    donor=donor['ref'],timing=donor['timing'],mpb=mpb,v=v.tolist(),feedback=feedback.tolist(),
                    probabilities=prob.tolist(),phase_probabilities=hist.softmax(phase_logits).tolist(),
                    mode_probabilities=hist.softmax(mlogits).tolist()))
        acts.append(observed);measure.append(v)
    if len(kb.memory.history)<env.cycles:kb.memory.remember(kb,env.cycles-1)
    if getattr(kb.right,'chain23',None) and env.board.pairs23:
        import support23
        held=support23.prove(env,kb.right,kb.notes)
        env.cp=voices.audit(env.sl,env.path,held)
        if env.cp['parallels'] or env.cp['unprepared']:
            raise ValueError('unresolved counterpoint after hand change')
    else:env.cp=voices.audit(env.sl,env.path)
    return kb,np.array(acts),np.stack(measure),log

def perform(text,bass=None,key='C',meter=3,bpm=78,passes=1,instrument='harpsichord',seed=19,finish=None,
            octaves=(),seconds=None,policy='best',title='Realization',history='played',forced_rare=-1,probe=-1,
            memory='tuned',timing='auto',edit=None,forget=None,closing='key',guarded=True,right='ornaments',rh_options=None):
    if forget is not None:
        target,bar,old=forget
        if not 1<=old<target or bar<=0:raise ValueError('Use one-based pass, bar, earlier pass')
        def edit(j,k,bank):
            if j+1==target and bar==k+1:
                bank[old-1]=variation.mm.cell([],bank[old-1].q)
            return bank
    if memory not in ('off','recent','full','shuffle','imitation','transfer','tuned','tuned_flat','tuned_before','live','uniform','constant','prefix_free','before'):raise ValueError('Unknown memory mode')
    if history not in ('played','intent','empty'):raise ValueError('Invalid history')
    if policy not in ('best','clone'):raise ValueError('Invalid policy')
    signature=None
    if isinstance(meter,str) and '/' in meter:
        numerator,denominator=map(int,meter.split('/'))
        if not 1<=numerator<=255 or denominator not in (1,2,4,8,16,32,64):
            raise ValueError('Invalid time signature')
        signature=[numerator,denominator]
        meter=numerator*4/denominator
        if meter.is_integer():meter=int(meter)
    requested=right
    extension={'reading':'trained','ornaments':'trained','continuo':'trained','rules19':'rules'}.get(right)
    env=Env(text,bass,key,meter,bpm,passes,instrument,seed,finish,octaves,seconds,title,closing,guarded,extension,requested=='reading')
    if signature:env.tag['time_signature']=signature
    env.ornaments20=requested in ('ornaments','reading')
    if env.ornaments20:
        opts=rh_options or {}
        env.tag['checkpoint20']=dict(choice=opts.get('context20','full'),clock=opts.get('clock20','full'))
    if extension:
        right='hands'
        env.tag['checkpoint19']=dict(model=extension,slots=env.regions19)
    params=selected() if policy=='best' else blank()
    def realization():
        return run(env,env.seed,params,probe=probe,forced_rare=forced_rare,history=history,detail=True,memory=memory,timing=timing,
                   adjustment=0 if memory=='imitation' else None,edit=edit,right=right,rh_options=rh_options)
    import voice15
    excluded=defaultdict(set);rejections=[];octave=None
    while True:
        try:
            kb,y,v,trajectory=realization()
            break
        except voice15.Blocked as ex:
            if right!='hands':raise
            attack=ex.detail.get('attack',())
            # A terminal octave may lock the bass hand. Withhold only an
            # optional doubling, never a written attack or requested octave.
            if (octave is None and len(attack)==4 and attack[3]==1 and
                ex.detail.get('hand')=='L' and ex.i==len(env.sl)-1 and
                abs(attack[2]-env.sl[-1].b)==12 and env.sl[-1].event not in env.extra):
                env.withhold_octave18=True
                octave=ex.detail
                continue
            # Release edits, ornament reductions and substitutions have
            # failed. Exclude this one grip here, then condition the same
            # model on the remaining paths, keeping every random stream.
            if (ex.detail.get('hand')!='R' or ex.detail.get('reason')!='no_continuous_fingering'
                or len(rejections)>=4 or not 0<=ex.i<len(env.sl)):raise
            grip=env.path[ex.i]
            options=env.board.positions[ex.i] if env.reading else env.graph[0][ex.i]
            if grip not in options or len(options)<2:raise
            excluded[ex.i].add(grip)
            rejections.append(dict(slot=ex.i,grip=grip,reason=ex.detail))
            if env.reading:
                env.board.excluded=excluded
            else:
                env.graph=[]
                env.initial=tuple(dc.grip_path(env.sl,env.src['tonic'],seed,env.extra,env.graph,excluded))
    if octave:kb.witness['withheld_octave18']=octave
    if rejections:kb.witness['revoiced19']=rejections
    notes=kb.actions()
    if extension:
        from instrument.render import tuning
        env.tag.update(tuning='quarter-comma meantone, A415',
                       temperament=tuning(n['m'] for n in notes))
    for j,marker in enumerate(env.markers):
        row=trajectory[j*env.n]
        marker.update(texture='profile %d, line %d'%(row['profile'],row['strand']))
    raw=[[n['m'],n['on'],n['end']-n['on'],n['bass']] for n in notes]
    audit=check(env.line,env.src['sig'],raw,.01)
    if audit['misses']:raise ValueError(('projection missed',audit['misses'][:1]))
    return dict(**env.tag,**({'fingering':kb.witness} if hasattr(kb,'witness') else {}),right=requested,cadence_pairs=kb.cad.log if kb.cad else [],
        registration=kb.cad.registration if kb.cad else dict(rank='8',from_event=0),voicelines=kb.right.log if kb.right else [],bass=[[e['b'],e['on'],e['d'],1] for e in env.score],policy=policy,
        history=history,actions=notes,plans=env.markers,forget=forget,memory=kb.memory.log,recall=getattr(env,"bar26",memory),timing_mode=timing,trajectory=trajectory,events=raw,
        structure=[dict(**asdict(s),voicing=u) for s,u in zip(env.sl,env.path)],
        cadential=cadence9.describe(env) if env.guarded else {},counterpoint=env.cp,corrections=dict(kb.count),length=env.markers[-1]['end'])
