"""Long-figure proposals for the existing keyboard reader, before key commitment."""
from contextlib import contextmanager
from fractions import Fraction
from functools import lru_cache
from itertools import accumulate
import json
from pathlib import Path
from random import Random
from unittest.mock import patch

import decisions
import reader
import voice15
from r083 import intent83

ROOT=Path(__file__).resolve().parent
INTERVALS=(-4,-3,-2,-1,1,2,3,4)
SEEDS=71117


@lru_cache(None)
def weights():
    return json.loads((ROOT/'passaggio_model.json').read_text())['weights']


@lru_cache(None)
def cells():
    return json.loads((ROOT/'cell_timing.json').read_text())


def phase(meter,beat):
    pulse=pulse_ticks(meter)
    r=Fraction(beat%pulse,pulse)
    return 'down' if not beat else 'pulse' if not r else str(r)


def cell(meter,beat,width,count,rng):
    key=f'{count}|{width}|{meter[0]}/{meter[1]}'
    table=cells()
    choice=table.get(key+'|'+phase(meter,beat),table.get(key))
    if not choice:return
    # Do not import ternary divisions into binary space. An "other"
    # observation offers no identifiable replacement for these notes.
    options={}
    for name,mass in choice['p'].items():
        if name=='other':continue
        parts=tuple(map(int,name.split(':')))
        if (width%sum(parts) or (width in (480,960,1920) and sum(parts)%3==0)):continue
        options[tuple(k*width//sum(parts) for k in parts)]=mass
    if options:return rng.choices(list(options),list(options.values()))[0]


def pulse_ticks(meter):
    a,b=meter
    return (12 if a>=6 and a%3==0 else 4)*960//b


def inside_pedal(p,i):
    """The cadence detector can label every repeated dominant a half close."""
    e=p.env
    if not 0<i<len(e.sl)-1 or getattr(e.sl[i],'approach',None)!='half':return False
    a,b,c=e.sl[i-1:i+2]
    return (a.b==b.b==c.b and a.pcs==b.pcs==c.pcs and a.cycle==b.cycle==c.cycle
            and e.path[i-1]==e.path[i]==e.path[i+1] and not (e.enter[i] or e.leave[i]))


def rhythms(p,i,amount,rng):
    """Choose a moving span and a breath. Intervals here are nominal ticks."""
    sl=p.env.sl[i]
    meter=tuple(p.env.tag['time_signature'])
    top,bottom=meter
    bar=top*3840//bottom
    pulse=pulse_ticks(meter)
    approach=i in p.kb.cad.starts or getattr(sl,'approach',None)
    settle=round(pulse*1.25) if approach and not inside_pedal(p,i) else 0
    width=p.b-p.a-settle
    grain_pulse=pulse//2 if pulse>=1920 else pulse
    # The independent clock is the period the hand will actually have.
    beat=round(sl.beat*960)
    # Reserve a little preparation at the head and a landing at the end.
    grains=8 if grain_pulse==960 else 12 if grain_pulse==1440 else 4
    while grains>2 and p.kb.sec(grain_pulse/grains)<.105:grains//=2
    unit=round(grain_pulse/grains)
    available=width//unit
    if available<6:return
    simpler=i in p.early15
    for attempt in range(9):
        # Study short and long bursts at different locations. A longer host
        # can contain a breath between them. A tied entry counts once.
        level=.16+.53*amount
        if p.env.organ:level*=.85
        if simpler:level*=.64
        target=min(74,available-1,max(4,round((available-1)*level*rng.uniform(.76,1.16))))
        if attempt>=6:target=max(4,round(target*.72))
        sections=min(10,max(1,round(target/rng.uniform(6,10))))
        # Split on the metrical grid, preserving the last
        # support. Do not force the hand through an entire long note at speed.
        pad=available-target
        if pad<sections:continue
        breaks=[1]*(sections-1)+[0]
        start=round(min((pad-sum(breaks))*rng.uniform(.10,.72),pulse/unit))
        for _ in range(pad-sum(breaks)-start):
            breaks[rng.randrange(sections)]+=1
        spans=[target//sections]*sections
        for _ in range(target%sections):spans[rng.randrange(sections)]+=1
        gaps=[width-available*unit+(start+1)*unit]
        for n,extra in zip(spans,breaks):
            run=[unit]*n
            # Lengthen inside some gestures as well as at the destination.
            # A section always keeps its own arrival and a rest of the hand.
            free=max(0,extra-2)
            if free and not simpler:
                keep=rng.randint(0,min(n//2,free))
                for j in rng.sample(range(n-1),keep):
                    run[j]+=unit
                    extra-=1
            run[-1]+=extra*unit
            gaps.extend(run)
        gaps[-1]-=unit
        if gaps[-1]<=0:continue
        # Offer alternative timings where the learned table has a metrical
        # comparison. A retry uses pairs only. Preserve pulse boundaries.
        cursor=j=0
        while j+1<len(gaps):
            start=(beat+cursor)%bar
            for count in ((2,) if simpler else (3,2)):
                if j+count>len(gaps):continue
                w=sum(gaps[j:j+count])
                if (w not in (480,960,1440,1920,2880) or start%pulse+w>pulse
                        or start+w>bar or rng.random()>(.64 if simpler else .76)):continue
                alt=cell(meter,start,w,count,rng)
                if alt and p.kb.sec(min(alt))>=.102:
                    gaps[j:j+count]=alt
                    j+=count
                    cursor+=w
                    break
            else:
                cursor+=gaps[j]
                j+=1
        if sum(gaps)==width and p.kb.sec(gaps[0])>.19 and p.kb.sec(gaps[-1])>.14:
            gaps[-1]+=settle
            yield tuple(gaps)


def path(pitches,chord,gaps,clock,rng,beat,pulse,aim=0):
    """Sample a line conditioned on reachable pitches and the chosen landing."""
    pitches=dict(pitches)
    options={}
    for x,m in pitches.items():
        options[x]=tuple(y for y,n in pitches.items() if y-x in INTERVALS and
             (abs(n-m)<=2 or (x in chord and y in chord and abs(n-m)<=5)))
    n=len(gaps)
    strong=tuple(t%pulse==0 for t in accumulate(gaps,initial=beat))
    @lru_cache(None)
    def ok(j,x):
        if j==n-1:return x==aim
        if x not in chord and (strong[j] or gaps[j]*clock>.236):return False
        return any(ok(j+1,y) for y in options[x])
    if not ok(0,0):return
    row=weights()
    steps=[0]
    for j in range(1,n):
        x=steps[-1]
        pool=[y for y in options[x] if ok(j,y)]
        last=str(x-steps[-2]) if j>=2 else ''
        w=row.get(last,row[''])
        def likelihood(y):
            delta=y-x
            v=w[INTERVALS.index(delta)]
            if y in steps[-4:-1]:v*=.54
            if y not in chord and x not in chord:
                # Two passing tones can connect thirds across a fourth.
                # Discourage lingering or turning on an unprepared one.
                v*=.035 if y==steps[-2] else .52
            if len(steps)>=3 and steps[-3]==x and steps[-2]==y:v*=.025
            if y==0 and j>2 and j<n-1:v*=1.28
            return v
        steps.append(rng.choices(pool,[likelihood(y) for y in pool])[0])
    if len(set(steps))<3:return
    return tuple(steps)


def candidates(p,i,events,amount):
    s=p.env.sl[i]
    clock=p.kb.mpb/960000000
    rng=Random(f'{SEEDS}/{p.seed}/{i}'+('/retry' if i in p.early15 else ''))
    grid=list(rhythms(p,i,amount,rng))
    if not grid:return
    def propose(bass,b,beat,d,sig,pcs,must,degrees,m,dest,valid,tempo,bind,return_home,reserve,following):
        if d!=s.d:return
        prior=p.log[-1].get('prior')
        if prior and (prior[1]==m or prior[0]==p.env.path[i].index(m)):return
        if i in p.kb.cad.starts or getattr(s,'approach',None):
            # Keep every promised voice fixed and rejoin the grip before
            # the last pulse of an exceptionally extended dominant.
            if m in p.env.enter[i]|p.env.leave[i]|p.env.carry[i]:return
            return_home=True
        pulse=pulse_ticks(p.env.tag['time_signature'])
        # The native reader has bounded the voice by its two neighbours,
        # occupied keys, a possible bass octave and prepared destinations.
        pitches={k:q for k,q in valid if q not in reserve or q==m}
        if len(pitches)<3 or 0 not in pitches or m in reserve:return
        chord=frozenset(k for k,q in pitches.items() if q%12 in pcs)
        if 0 not in chord:return
        for j,gaps in enumerate(grid):
            landing=0
            if not return_home and j%3:
                landing=min(chord,key=lambda x:abs(pitches[x]-dest)+rng.random())
            steps=path(pitches,chord,gaps,clock,rng,round(beat*960),pulse,landing)
            if not steps:continue
            keys=tuple(pitches[k] for k in steps)
            if m%12 in must and sum(x for x,k in zip(gaps,steps) if k==0)<.24*sum(gaps):continue
            times=[0.]+[a*tempo/960 for a in accumulate(gaps[:-1])]
            yield dict(keys=keys,steps=list(steps),on=times,weight=1.,bind=False,
                family='turnback',id=711170+j,relation='new',
                source=dict(score='passaggio',written_ticks=list(gaps)))
    original=p.patterns
    try:
        p.patterns=propose
        yield from p.candidate_set(i,events)
    finally:
        p.patterns=original


def eligible(s,seconds,multi):
    return (s.d>=1.95 and seconds>=1.38 and not multi and not s.part
            and s.text in ('_', '6', '53', '63', '64')
            and not getattr(s,'terminal',False))


def offer(p,i,events,quiet,amount):
    e=p.env
    s=e.sl[i]
    if (quiet or i+1>=len(e.sl) or not e.guarded or i in p.omit or i in p.deny15
        or p.hold_bass_run(i) or i in p.block_scale or i in p.meter_mask or i in p.hide_rhythm
        or getattr(s,'hemi',0) or getattr(s,'to_end',False) or getattr(s,'sixth19',None)
        or intent83.prior(i) or p.forced.get(i) or e.carry[i]
        or not e.tag.get('time_signature')
        or (not inside_pedal(p,i) and (i in p.kb.cad.land or
            ((i in p.kb.cad.starts or getattr(s,'approach',None)) and
             (getattr(s,'approach',None)!='authentic' or s.d<max(6,2*e.meter)))))
        or not eligible(s,p.kb.sec(p.b-p.a),e.score[s.event]['multi'])
        or any(h=='R' and k not in ('resolution','spread','place','division')
               for _,_,_,h,k,_ in events)):
        return
    # Candidate selection sees only committed motion on earlier notes.
    prev=p.log[-2] if len(p.log)>1 else {}
    last=prev.get('rank') if prev.get('division_verified') else None
    rng=Random(f'{SEEDS}-select/{p.seed}/{i}')
    proposed=events.copy()
    p.entry(i,proposed)
    viable=list(candidates(p,i,proposed,amount))
    def merit(c):
        ps=c['keys']
        repeats=sum(ps[j:j+n]==ps[j-n:j] for n in (2,3,4) for j in range(n,len(ps)-n+1))
        leaps=[b-a for a,b in zip(ps,ps[1:])]
        turns=sum(x*y<0 for x,y in zip(leaps,leaps[1:]))
        direction=[1 if x>0 else -1 for x in leaps]
        shared=0
        if last is not None:
            prior=prev['keys']
            past=[1 if b>a else -1 for a,b in zip(prior,prior[1:])]
            shared=sum(1 for a,b in zip(direction[:5],past) if a==b)
        gaps=c['source']['source']['written_ticks']
        variation=0 if i in p.early15 else min(4,sum(a!=b for a,b in zip(gaps,gaps[1:])))
        return (.16*variation+min(len(ps),22)*.12+len(set(ps))*.47-.12*turns-.12*shared-.25*repeats
                -.45*(last==c['rank'])+.32*(ps[-1]!=ps[0])
                +(-1.2 if i in p.early15 else .32)*(c['rank']==2)+rng.uniform(-.55,.55))
    scored=[(merit(c),c) for c in viable]
    for score,c in sorted(scored,key=lambda r:r[0],reverse=True)[:8]:
        c.update(beat=s.beat,echo=None,score=score)
        if p.perform_choice(i,c,proposed):
            p.log[-1].pop('rejection',None)
            p.log[-1]['open_passage']=dict(level=amount,options=len(viable),rank=c['rank'])
            return proposed


def promote(allocation,text,bass,config,amount,light,omit,distribution):
    excluded,log=allocation(text,bass,config,amount,light,omit,distribution)
    if not excluded or not log['budget'] or distribution!='lottery':return excluded,log
    meter=str(config.get('meter',3))
    width=4*float(Fraction(meter)) if '/' in meter else float(meter)
    _,slots,_,_,_=decisions.written(text,config.get('key','C'),width,bass,
                                           config.get('passes',1),config.get('finish'))
    excluded=set(excluded)
    fixed=set(log['fixed'])
    def mass(i):
        s=slots[i]
        seconds=60*s.d/config.get('bpm',78)
        multi=i+1<len(slots) and slots[i+1].part
        return s.d if eligible(s,seconds,multi) else 0
    room=[i for i in range(len(slots)-1) if i in excluded-fixed and mass(i)]
    take=[i for i in range(len(slots)-1) if i not in excluded and not slots[i].part
          and slots[i].d<=2 and not getattr(slots[i],'terminal',False)]
    rng=Random(f'open/{config["seed"]}')
    room.sort(key=lambda i:mass(i)+rng.random(),reverse=True)
    take.sort(key=lambda i:slots[i].d+rng.random())
    added,removed=[],[]
    for i,j in zip(room,take):
        if slots[i].d<=slots[j].d:break
        added.append(i)
        removed.append(j)
    excluded.update(removed)
    excluded.difference_update(added)
    return sorted(excluded),dict(log,added=sorted(added),removed=sorted(removed))


def retry(env,denied,early,closing):
    """Reconsider one earlier long host once a new cadential grip is tried.

    A fingering failure at a medial cadence strips up to three earlier
    positions before it tries a new voicing. On that new trial alone, give
    the longest independent host the same reconsideration as at the close.
    Keep the caller's fixed omissions and the solver's own sets untouched.
    """
    restore=set()
    for j in closing:
        if j in early or j-1 in early or j in denied or j-1 in denied:continue
        hosts=[i for i in (j-3,j-2) if i>=0 and i in denied and env.sl[i].d>=4
               and eligible(env.sl[i],float('inf'),env.score[env.sl[i].event]['multi'])]
        if hosts:restore.add(max(hosts,key=lambda i:env.sl[i].d))
    return set(denied)-restore,set(early)-restore


@contextmanager
def policy(amount):
    if amount<.5 or amount>1:
        yield
        return
    with reader._LOCK:
        allocate=reader.allocate
        arrange=voice15.Player.arrange
        init=voice15.Player.__init__
        def trial(self,env,*args,**kw):
            if kw.get('closing15'):
                kw['deny15'],kw['early15']=retry(env,kw['deny15'],kw['early15'],kw['closing15'])
            init(self,env,*args,**kw)
        def positions(*args,**kw):
            return promote(allocate,*args,**kw)
        def perform(p,i,events,quiet,mode):
            p.events15=events
            result=offer(p,i,events,quiet,amount)
            return result if result is not None else arrange(p,i,events,quiet,mode)
        with patch.object(reader,'allocate',positions),patch.object(voice15.Player,'arrange',perform), \
                patch.object(voice15.Player,'__init__',trial):
            yield
