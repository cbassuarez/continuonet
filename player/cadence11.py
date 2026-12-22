"""Conditional cadence pairs. Fit and audit from raw ACoRD with python3 -B cadence11.py.
The score fixes pitch legality. A played approach can affect its answer.
"""
from pathlib import Path
from functools import lru_cache
from collections import Counter
from statistics import median
import math,json
import numpy as np
from keybed import tick,MS

ROOT=Path(__file__).resolve().parent
MODEL=ROOT/'models/cadence11.json'
REPORT=ROOT/'results/cadence11.json'
AXES=('pulse','peak_upper_keys','spread_seconds','release_fraction','early_support','step_motion','octave')
CONTEXT=('intercept','terminal','approach_length','arrival_length','bass_register','up','seventh','accent','common','local_pulse')
def clamp(v,a,b):return min(max(v,a),b)
def context(last,d1,d2,b1,b2,seventh,accent,shared,spq):
    return [1.,float(last),clamp(math.log2(d1),-1,2),clamp(math.log2(d2),-1,2),
            (b2-49)/12.,float(b2>b1),float(seventh),float(accent),shared/3,clamp(math.log2(spq/.6),-1,1)]
def measure(seq,bass,dt,d,spq):
    """Absolute offsets in seconds from bass. Descriptors use only this window."""
    ns=sorted((a,m,min(b,dt)) for m,a,b in seq if m>bass and a<dt-.033 and b>=.033)
    # Include held upper keys in the peak even when no new finger attacks.
    changes=sorted([(max(a,0),1) for a,m,b in ns]+[(b,-1) for a,m,b in ns])
    peak=cur=0
    for t,delta in changes:
        cur+=delta
        if t>=0:peak=max(peak,cur)
    start=[a for a,m,b in ns if -.055<=a<min(.46*dt,.45) and b-a>=.04]
    spread=max(start)-min(start) if len(start)>1 else 0.
    arrivals=sum(a<=min(.17,.25*dt)<b for a,m,b in ns)
    release=median([b/dt for a,m,b in ns if a<=min(.22,.35*dt)] or [.77])
    movement=any(0<abs(m-p)<=2 and .06<=t-a<=.40 and -.05<=t-b<=.14 and t>=.075
                 for a,m,b in ns for t,p,u in ns)
    doubled=any(m==bass+12 and b-a>.12 for a,m,b in ns)
    return [clamp(dt/(d*spq),.6,1.75),min(6,peak),min(.32,spread),release,
            min(arrivals,6),float(movement),float(doubled)]
def rows():
    from trajectories import inputs
    scores,takes,midi=inputs()
    for r in takes:
        w,who,num=r['piece'],r['player'],r['take']
        seq=scores[w];key=w,who,num;raw=midi[key];g=r['groups']
        found={(m,t) for m,t,d in raw}
        anchor=[q['t'] if (e['b'],q['t']) in found else None for e,q in zip(seq,g)]
        exclude={(e['b'],t) for e,t in zip(seq,anchor) if t is not None}
        upper=[(m,t,t+d) for m,t,d in raw if d>=.025 and (m,t) not in exclude]
        for i,(a,b) in enumerate(zip(seq,seq[1:])):
            if a['do'] is None or (b['b']-a['b'])%12!=5:continue
            if b['multi'] or a['parts'][-1]['fam'] not in ('53','7','_') or b['family'] not in ('53','_'):continue
            t,u=anchor[i:i+2]
            terminal=i+2==len(seq)
            if t is None or u is None:continue
            # Avoid counting an already sounding terminal low octave as a
            # delayed written bass attack. Skip this uncertain alignment.
            if terminal and any(m==b['b']-12 and t<x<u-.12 and x+dur>u for m,x,dur in raw):continue
            if not terminal and (anchor[i+2] is None or b['do'] is None):continue
            v=max(x+dur for m,x,dur in raw) if terminal else anchor[i+2]
            if not (.16<u-t<8 and .16<v-u<8):continue
            pulse=[]
            for j in range(max(0,i-10),i):
                l,k=anchor[j:j+2]
                if l is not None and k is not None and seq[j]['do'] is not None and .125<k-l<5:
                    pulse.append((k-l)/seq[j]['d'])
            if len(pulse)<3:continue
            spq=median(pulse)
            def window(start,stop):
                return [(m,l-start,k-start) for m,l,k in upper if l<stop-.055 and k>start+.033]
            pre=window(t,u);post=window(u,v)
            sa=measure(pre,a['b'],u-t,a['d'],spq)
            sb=measure(post,b['b'],v-u,b['d'],spq)
            if not sa[1] or not sb[1]:continue
            shared=len(set(a['parts'][-1]['tones'])&set(b['parts'][0]['tones']))
            features=context(terminal,a['d'],b['d'],a['b'],b['b'],a['parts'][-1]['fam']=='7',b['accent'],shared,spq)
            yield (*key,i),features,sa,sb

def fit(X,Y,weights,ridge=35.):
    regularizer=np.eye(X.shape[1])*ridge;regularizer[0,0]=0.
    return np.linalg.solve((X.T*weights)@X+regularizer,(X.T*weights)@Y)
def train():
    ids,X,A,B=map(np.asarray,zip(*rows()))
    X=X.astype(float);w=ids[:,0].astype(int);last=X[:,1]>0
    training=w<=3
    balance=1./np.array([sum(w==q) for q in w])
    balance*=training.sum()/balance[training].sum()
    scales=np.array([.30,1.,.11,.26,1.,1.,1.])
    history=(A-[1.,3.,.08,.8,3.,0.,0.])/scales
    XA=np.column_stack([X,history])
    def solve(x,y):return fit(x[training],y[training],balance[training])
    wa=solve(X,A);wb=solve(X,B);wc=solve(XA,B)
    model=dict(axes=AXES,context=CONTEXT,scales=scales.tolist(),approach=wa.tolist(),arrival=wb.tolist(),paired=wc.tolist())
    MODEL.write_text(json.dumps(model,indent=1,allow_nan=False)+'\n')
    load.cache_clear()
    def test(flag):
        def err(z):return np.sqrt(np.mean((z[flag]-B[flag])**2,axis=0)).tolist() if sum(flag) else []
        return dict(pairs=int(sum(flag)),players=len(set(ids[flag,1])),positions=len(set(map(tuple,ids[flag][:,[0,3]]))),
            earlier_mean=A[flag].mean(0).tolist() if sum(flag) else [],later_mean=B[flag].mean(0).tolist() if sum(flag) else [],
            arrival_score_only_rmse=err(X@wb),arrival_with_approach_rmse=err(XA@wc))
    result=dict(axes=AXES,training=test(training),training_terminal=test(training&last),
            training_internal=test(training&~last),
            tests={str(k):dict(all=test(w==k),terminal=test((w==k)&last),internal=test((w==k)&~last)) for k in (4,5)},
            source='Raw ACoRD MIDI, score and aligned anchors. Fit works 001–003, equal weight per work. Test 004,005 separately.',
            method='Fifth descents or fourth ascents to root-position triads. A multi-stack penultimate is measured across its complete bass window and classified by its last stack. Nonterminal examples are proxies for internal cadences. Require exact bass anchors and at least three recent pulse estimates. Exclude ambiguous low-octave final arrivals. Upper keys exclude scored bass attacks. Pulse is duration normalized to median earlier seconds per written quarter, capped at 1.75. Use last release for final sound duration. Attack spread capped at 320 ms. Release is the median normalized key release among early supporting attacks. Octave and step motion are binary proxies.',
            limits='Five written works with repeated players. Final examples share one position per work. The recording supplies no registration labels. Registration, extra-key eligibility, scaled timing, ending conventions and transfer to other cadence kinds are editorial. Voicing and physical constraints can override the model. The raw paired and unpaired comparisons on works 4 and 5 informed the decision to retain the unpaired octave head.')
    REPORT.write_text(json.dumps(result,indent=1,allow_nan=False)+'\n')
    for k,record in result['tests'].items():
        print(k,record['all']['pairs'],record['terminal']['pairs'], np.round(record['all']['arrival_score_only_rmse'],3),np.round(record['all']['arrival_with_approach_rmse'],3))
    print(result['training']['pairs'],result['training_terminal']['pairs'])
@lru_cache(None)
def load():
    d=json.loads(MODEL.read_text())
    return {k:np.array(d[k]) for k in ('approach','arrival','paired','scales')}

def prediction(x,heard=None):
    d=load()
    if heard is None:return x@d['arrival']
    z=(np.array(heard)-[1,3,.08,.8,3,0,0])/d['scales']
    out=np.concatenate((x,z))@d['paired']
    # The extra octave head did not transfer consistently across works.
    out[-1]=x@d['arrival'][:,-1]
    return out

def values(row):
    return {k:round(float(x),6) for k,x in zip(AXES,row)}

def strength(kind,level):
    clear={'authentic':1.,'local':.84,'plagal':.83,'half':.51,'phrygian':.47,'evaded':.13,'written':.26}
    return clear.get(kind,.24)*{'terminal':1.,'internal':.32,'turnaround':.19}.get(level,.27)

class Player:
    def __init__(self,env,seed):
        self.e=env;self.seed=int(seed);self.kb=None
        self.log=[];self.starts={};self.land={};self.clock={};self.design={}
        self.registration={'rank':'8','from_event':0}
        self.lift=None
        sl=env.sl
        entries=list(env.cadences.get('cadences',[]))
        if len(sl)>=2 and not any(x['arrival']==len(sl)-1 for x in entries):
            # Unclassified last figures still have a release. Preserve their
            # written function without promoting them to authentic closures.
            entries.append(dict(arrival=len(sl)-1,approach=len(sl)-2,kind='written',level='terminal'))
        d=load()
        for item in entries:
            i=item['approach'];j=item['arrival'];a=sl[i];b=sl[j]
            kind=item['kind'];level=item['level'];last=level=='terminal'
            power=strength(kind,level)
            v=env.score[a.event];w=env.score[b.event]
            x=np.array(context(last,v['d'],w['d'],a.b,b.b,a.role=='7',w['accent'],len(set(a.pcs)&set(b.pcs)),60/env.bpm))
            earlier=x@d['approach'];later=prediction(x)
            rng=np.random.default_rng([self.seed,j,317])
            row=dict(approach=i,arrival=j,kind=kind,level=level,strength=power,
                approach_figure=a.text,arrival_figure=b.text,held_bass=a.event==b.event,
                approach_target=values(earlier),score_only=values(later),arrival_target=values(later),
                width_draw=float(rng.random()),color_draw=float(rng.random()),
                approach_event=a.event,arrival_event=b.event)
            self.design[j]=x
            if row['held_bass']:
                row['written_change']=[p for p,q in ((4,3),(7,6),(9,8),(6,5))
                    if p in a.degrees and p not in b.degrees and q in b.degrees]
            self.log.append(row)
            self.starts[i]=row;self.land[j]=row
            # The same bass can carry several figures. Its pulse changes once.
            for role,k in [('approach',a.event),('arrival',b.event)]:
                priority=(int(last),int(role=='arrival'),power)
                if k not in self.clock or priority>self.clock[k][0]:
                    self.clock[k]=(priority,row,role,x)
            if last and power>=.8 and b.role in ('53','_') and not getattr(b,'open_fifth',False):
                # Eight-foot solo is the ordinary sound. The brighter option
                # assumes prepared manuals. Registration is not a MIDI label.
                threshold=.29 if env.organ else .155
                if row['color_draw']<threshold and env.cycles>=4:
                    self.lift=(env.cycles-1)*env.n
                    row['registration_intent']='8+4 after lift'
                elif row['color_draw']<threshold*.62 and env.cycles==1 and len(sl)>=5:
                    self.registration.update(rank='8+4')
                    row['registration_intent']='8+4 from start'
    def _read(self,row,x):
        kb=self.kb
        if kb is None or row['held_bass'] or 'heard' in row:return
        if kb.k!=row['approach_event']:return
        e=kb.e;seconds=kb.sec(kb.stop-kb.start)
        start=kb.time-seconds*MS*1000
        seq=[(n['m'],(n['onset']-start)/(MS*1000),(n['off']-start)/(MS*1000))
             for n in kb.notes if n['hand']=='R' and n['u']>kb.start and n['a']<kb.stop]
        heard=measure(seq,e['b'],seconds,e['d'],60/self.e.bpm)
        row['heard']=values(heard)
        row['arrival_target']=values(prediction(x,heard))
    def within_bass(self,i,kb):
        # The tempo event has already begun. For a written resolution
        # within it, hear only the segment that just finished.
        row=self.land.get(i)
        if not row or not row['held_bass'] or 'heard' in row:return
        s=self.e.sl[row['approach']];a=tick(s.t);b=tick(s.t+s.d)
        seq=[(n['m'],kb.sec(n['a']-a),kb.sec(n['u']-a)) for n in kb.notes
             if n['hand']=='R' and n['u']>a and n['a']<b]
        heard=measure(seq,s.b,kb.sec(b-a),s.d,60/self.e.bpm)
        row['heard']=values(heard)
        row['arrival_target']=values(prediction(self.design[i],heard))
    def tempo(self,k):
        entry=self.clock.get(k)
        if not entry:return 1.
        _,row,role,x=entry
        if role=='arrival':self._read(row,x)
        power=row['strength'];last=row['level']=='terminal'
        pulse=row[role+'_target']['pulse']
        change=clamp(pulse-1,-.095,.23)
        if role=='approach':
            scale=.37*change+power*(.115 if last else .052)
        else:
            scale=.55*change+power*(.265 if last else .045)
        if row['kind']=='evaded':scale=min(.015,scale)
        # A suggested quickening never forces a faster written repetition.
        result=1.+clamp(scale,0,.39)
        row[role+'_scale']=result
        return result
    def ornament(self,i):
        if i==len(self.e.sl)-1:return -30.
        row=self.starts.get(i) or self.land.get(i)
        if row is None:return 0.
        pen=i in self.starts
        profile=row['approach_target' if pen else 'arrival_target']
        likelihood=clamp(profile['step_motion'],0,.35)
        influence=clamp((likelihood-.075)*2.8,-.18,.5)
        if pen:
            # A leading tone may be decorated only where it can still
            # realize the required landing. Physical rules keep precedence.
            val=influence+(.72 if row['kind'] in ('authentic','local') else .31)*row['strength']
            if row['kind']=='evaded':val-=.28
        else:
            val=influence-.34-1.20*row['strength']
            if row.get('heard',{}).get('step_motion',0):val-=.53
            if row['kind']=='evaded':val+=.54
        row['approach_bias' if pen else 'arrival_bias']=round(val,5)
        return val
    def _register(self,kb):
        if self.lift!=kb.k:return
        self.lift=None
        # Do not change rank under a held key. The written bass stays on
        # the same manual until this separate passage begins.
        if all(n['off']+68*MS<=kb.abs(kb.start) for n in kb.keys.values() if n['hand']=='R'):
            self.registration.update(from_event=kb.k,rank='8+4')
        else:self.log[-1]['registration_intent']='retain 8 due to overlap'
    def arrange(self,i,events,kb):
        self.kb=kb
        self._register(kb)
        if self.log:self.log[-1]['registration']=self.registration
        row=self.land.get(i) or self.starts.get(i)
        if not row:return events
        env=self.e;s=env.sl[i];v=env.path[i]
        arrival=i==row['arrival'];terminal=row['level']=='terminal'
        final=arrival and terminal
        role='arrival' if arrival else 'approach'
        profile=row[role+'_target'];power=row['strength']
        t=tick(s.t);end=tick(s.t+s.d);d=end-t
        duration=kb.sec(d);fixed=env.enter[i]|env.leave[i]|env.carry[i]
        rng=np.random.default_rng([self.seed,i,120029])
        # Move only ordinary free chord fingers. Preserve all taps in a
        # moving voice, ties, required resolutions and the step into a close.
        plain=('place','spread')
        free=[j for j,(l,u,m,h,k,b) in enumerate(events) if h=='R' and k in plain and m in v and m not in fixed]
        protected={m for a,u,m,h,k,b in events if h=='R' and k not in plain}
        ranks=sorted((j for j in free if events[j][2] not in protected),key=lambda j:(events[j][0],events[j][2]))
        # Hold the early voices of the approach back a little to distinguish
        # the arrival. A lively approach leaves room for a clearer answer.
        target=clamp(profile['spread_seconds'],.0,.25)*(.52+.44*power)
        if arrival and row.get('heard',{}).get('step_motion'):target*=.67
        if env.organ:target*=.44
        intensity=clamp(profile['early_support']-2.,-.6,1.)
        target*=1.-.12*intensity
        if duration<.31:return events
        times=[]
        for q,j in enumerate(ranks):
            a,u,m,h,tag,must=events[j]
            if a-t>kb.ticks(.18):continue
            fraction=(q+1)/len(ranks) if fixed or len(ranks)==1 else q/max(1,len(ranks)-1)
            shifted=t+kb.ticks(min(.21*duration,target*fraction))
            proposed=round(.31*a+.69*shifted)
            if m in kb.keys:
                old=kb.keys[m]
                if kb.abs(proposed)<max(old['off']+50*MS,old['onset']+147*MS):proposed=a
            if u-proposed<kb.ticks(.085):continue
            if final:
                # The lower support releases first while the top can ring
                # into the end. Existing ties and resolution attacks stay.
                early=(2-v.index(m))*.014
                tail=(.014+early)*(.6 if env.organ else 1.)
                u=max(proposed+kb.ticks(.080),end-kb.ticks(tail))
            elif u<end and m not in env.path[i+1]:
                goal=clamp(profile['release_fraction'],.58,.965)
                if arrival:goal+=.035*power
                if not arrival and terminal:goal-=.065*power
                if env.organ:goal=max(.92,goal)
                gate=clamp(.53*((u-t)/d)+.47*goal,.70 if must else .55,.96)
                stop=round(t+d*gate)
                if m==env.sl[i+1].b or m==env.sl[i+1].b+12 or m in env.enter[i+1]:stop=min(stop,u)
                if stop-proposed>=kb.ticks(.085):u=stop
            events[j]=(proposed,u,m,h,tag,must)
            times.append((m,round(kb.sec(proposed-t),4),round(kb.sec(u-t),4)))
        row[role+'_free_keys']=times
        # Add one bass octave at a genuinely closing, unambiguous arrival.
        # Its hand must fit before and throughout the new chord.
        if (final and not getattr(env,"withhold_octave18",False) and power>=.8 and not s.part and not kb.e['multi'] and s.event not in env.extra and
            s.role in ('53','_') and not getattr(s,'open_fifth',False) and duration>=.55 and
            not any(h=='L' and k!='bass' for a,u,m,h,k,b in events)):
            octave=clamp(profile['octave'],.1,.88)
            desired=clamp(.34+.28*(profile['peak_upper_keys']-3.)+.42*octave+.15*env.organ,.12,.91)
            row['octave_probability']=desired
            if row['width_draw']<desired:
                occupied=set(v)|{m for a,u,m,h,k,b in events if h=='R'}
                occupied.update(n['m'] for n in kb.keys.values() if n['hand']=='R' and n['u']>t)
                for m in (s.b-12,s.b+12):
                    if not 36<=m<min(occupied):continue
                    a=t+kb.ticks(min(.11*duration,.009+target*.42))
                    if m in kb.keys:
                        n=kb.keys[m]
                        if kb.abs(a)<max(n['off']+56*MS,n['onset']+155*MS):continue
                    events.append((a,end-kb.ticks(.035),m,'L','cadence-octave',True))
                    row['added_octave']=m;kb.count['cadence_octaves']+=1
                    break
        return events

if __name__=='__main__':
    import sys
    if '--test' not in sys.argv:train()
    assert measure([(72,0,.55),(74,.56,.7),(72,.71,1)],48,1.,1.,1.)[5]==1.
    assert measure([(60,0,1),(67,.04,1),(72,.08,1)],48,1.,1.,1.)[1]==3
    assert measure([(60,-.6,1),(67,-.4,.7),(72,-.1,.8)],48,1.,1.,1.)[1]==3
    assert all(np.isfinite(x).all() for x in load().values())
    print('Cadence pair measurement checks passed')
