"""Optional closing choices before voicing and at the hand, using only written lookahead.
Run in a dedicated process. schulenberg_free selects the private player.
"""
import math
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
import json
import numpy as np
from schulenberg_free import priority_runtime,grips04
import cadence9,figures,decisions,voice20,poly10,grace_runtime,grace_clock,adapter
from close_balance import probability,features

DATA=Path(__file__).resolve().parents[2]/'local/rhythm/micro-07/balance.json'


@lru_cache(None)
def weights():return json.loads(DATA.read_text())


def thirds(sl,home,meter,practice='context',sections=(),melody=None,local=None):
    """Pitch names at explicitly supplied local minor centers are MIDI classes.
    Sections denote the beat of the last harmony, in quarters from the start.
    melody maps those beats to sounding upper MIDI pitches, including carries.
    """
    if practice not in ('context','section','off'):raise ValueError(practice)
    trace=[]
    if practice=='off':return trace
    for i,b in enumerate(sl[1:],1):
        a=sl[i-1];tonic=(local or {}).get(b.t,home)
        if tonic is None or b.b%12!=tonic or b.role not in ('53','_'):continue
        if (b.b-a.b)%12!=5 or a.role not in ('53','_','7'):continue
        q=(b.degrees.get(3)-b.b)%12
        entry=dict(slot=i,beat=b.t,source=b.text,quality=q,proposed=b.text,raised=False)
        trace.append(entry)
        following=sl[i+1] if i+1<len(sl) else None
        same=b.t in sections
        long=b.d>=meter and b.beat==0 and b.d>=a.d
        prepared=i>=2 and sl[i-2].b==a.b and 4 in sl[i-2].degrees and a.part>0
        lead=(b.b-a.degrees.get(3,-20))%12==1
        if not lead and tonic==home and 3 not in dict(figures.stack(a.text)):
            lead=(cadence9.alter(a,True).degrees[3]-b.b)%12==11
        entry.update(prepared=prepared,strong=long,explicit_boundary=same,leading=lead)
        written=dict(figures.stack(b.text))
        fixed={(m-b.b)%12 for m in (melody or {}).get(b.t,[])}
        if not following:reason='terminal policy owns final'
        elif 3 in written:reason='written third'
        elif b.text not in ('_','5'):reason='preserve other written intervals'
        elif q!=3:reason='not a minor tonic here'
        elif not lead:reason='no confirmed dominant'
        elif 3 in fixed:reason='minor third in a supplied part'
        elif 4 in fixed:reason='major third in a supplied part'
        elif b.part or following.event==b.event:reason='figure continues'
        elif (following.b-b.b)%12==5 and following.role in ('_','53','7') and not same:
            reason='possible dominant of next chord'
        elif practice!='section':reason='no general internal major-third rule'
        elif same or long and prepared and following.b%12!=tonic:
            reason='explicit section break' if same else 'long downbeat after 4-3'
        else:reason='continuing phrase'
        if reason in ('explicit section break','long downbeat after 4-3','major third in a supplied part'):
            new=cadence9.alter(b,True)
            if (new.degrees[3]-b.b)%12==4:
                entry.update(raised=True,proposed=new.text,quality=4)
            else:reason='unavailable spelling'
        entry['reason']=reason
    return trace


def resolve(config,practice,sections=(),melody=None,local=None):
    # Expand once for classification across repeat boundaries. Apply the
    # changes by event and part in the actual planner, preserving cycle IDs.
    m=config['meter']
    meter=float(Fraction(m)*4) if isinstance(m,str) else m
    src,sl,score,markers,line=decisions.written(config['text'],config['key'],meter,config.get('bass'),
                         config.get('passes',1),config.get('finish'))
    home=src['tonic'] if str(config['key']).endswith('m') else None
    trace=thirds(sl,home,meter,practice,sections,melody,local)
    return trace,line


def effective(written,trace):
    edits={r['slot']:r['proposed'] for r in trace if r['raised']}
    if not edits:return written
    out=[];j=0
    for token in written.replace('|',' | ').split():
        if token=='|':out.append(token);continue
        core,star,d=token.partition('*');name,_,fig=core.partition(':')
        f=(fig or '_').split('-')
        if any(j+k in edits for k in range(len(f))):
            token=name+':'+'-'.join(edits.get(j+k,q) for k,q in enumerate(f))+star+d
        out.append(token);j+=len(f)
    return ' '.join(out)


def balance(p,ev,genre,side):
    e=p.env;j=ev['arrival']
    a,b=e.sl[j-1:j+1]
    if ev['kind']=='half':kind='HC'
    elif ev['kind'] in ('local','authentic') and a.degrees.get(3)==(b.b-1)%12:
        pc=(e.path[j][-1]-b.b)%12
        if pc not in (0,3,4,7):return
        kind='PAC' if pc==0 else 'IAC'
    else:return
    profile=weights()
    f=lambda s:dict(d=s.d,timesig=priority_runtime.signature(e),beat=s.beat)
    x=features(f(a),f(b),'final' if ev['level']=='terminal' else 'internal',kind,genre,profile['model'])
    predicted=probability(profile['weights'],x)
    # The annotations are for a written upper part. Soften the odds when
    # transferring to a keyboard grip. An interpretation can favor either side.
    odds=math.log(predicted/(1.-predicted))
    shift={'auto':0.,'dominant':-2.,'arrival':2.}[side]
    prob=1/(1+math.exp(-(.65*odds+shift)))
    rng=np.random.default_rng([p.seed,j,73507])
    target=j if rng.random()<prob else j-1
    return dict(kind=kind,estimated=predicted,arrival_chance=prob,chosen=target,
                arrival=j,genre=genre,side=side,draw=float(rng.random()))


def offer(p,i,events,genre,side):
    """Decorate an unoccupied fresh contact. Preserve its two boundaries.
    A reserved resolution must sound first. A sounding suspension never lifts.
    """
    e=p.env;kb=p.kb;v=p.log[-1]
    if (p.school!='continuo' or i in p.omit or i in p.level or i in p.forced or
            getattr(e.sl[i],'hemi',False) or e.reading or e.organ or p.without_time):return events
    hit=None
    for ev in e.cadences['cadences']:
        if i not in (ev['arrival'],ev['approach']):continue
        info=balance(p,ev,genre,side)
        if info is not None and info['chosen']==i:hit=info;break
    if hit is None:return events
    v['close07']=hit;hit['result']='already moving'
    if v['action']!='base' or 'mr04' in v or any(k in ('strand','ornament','tremolo','head') for t,u,m,h,k,o in events):return events
    s=e.sl[i];arrival=i==hit['arrival']
    recent=arrival and i and ('grip04' in p.log[-2] or
            p.log[-2].get('heard20',{}).get('activity')==2)
    # The side model never supplies overall incidence. Reserve room to abstain.
    hit['result']='rest'
    # Editorial allowance for answering an active approach. Genre evidence
    # concerns marks on both notes and gives no mandate to reverse the side.
    hit['allow']=({'sarabande':.42,'allemande':.18}.get(genre,.29) if recent else .74)
    if hit['draw']>hit['allow']:return events
    hit['result']='no free contact'
    opts=[]
    for j,(a,b,m,h,k,fixed) in enumerate(events):
        if h!='R' or m in e.carry[i] or m in e.carry.get(i+1,()):continue
        if m not in e.path[i] or kb.sec(b-a)<.61 or m%12 not in s.pcs:continue
        if any(x['m']==m and x['u']>p.a for x in p.held):continue
        if not arrival and m%12==getattr(s,'leading',-1):priority=3
        elif arrival and (m-s.b)%12 in (0,3,4):priority=2
        else:priority=1
        opts.append((priority,m,j,a,b))
    for _,m,j,a,b in sorted(opts,reverse=True):
        upper=poly10.scale(s,m,2)
        for sign in ((-1,1) if arrival else (1,-1)):
            n=upper.get(sign)
            if not arrival and m%12==getattr(s,'leading',-1) and sign==1:n=m+1
            if n is None or n in e.path[i] or n<=s.b or n>84 or n%12 in cadence9.excluded(s):continue
            if abs(n-m)>2:continue
            repeats=1 if arrival or kb.sec(b-a)<1.0 else 2
            keys=[m,n]*repeats+[m]
            rng=np.random.default_rng([p.seed,i,7751])
            shaped=grace_clock.contacts(dict(speed=.65),keys,kb.sec(b-a),rng,
                                         grace_runtime.read('gestures.json'),adapter.model())
            if not shaped:continue
            # Leave an arriving resolution audible before the excursion.
            delay=max(0.,.18-shaped[1][1])
            ts=[a]+[a+kb.ticks(on+delay) for _,on,_ in shaped[1:]]
            if kb.sec(b-ts[-1])<.17:continue
            changes=[(t,ts[l+1]-kb.ticks(.014) if l+1<len(ts) else b,k,'R','close07',k==m)
                     for l,(t,k) in enumerate(zip(ts,keys))]
            out=events[:j]+changes+events[j+1:]
            if not grips04.feasible(p,i,out):continue
            hit.update(result='played',principal=m,keys=keys,onsets=ts,end=b,role='arrival' if arrival else 'approach')
            v.update(type='practice',action='line',family='shake' if repeats==2 else 'neighbor',
                     rank=e.path[i].index(m),steps=[0,sign]*repeats+[0],keys=keys,onsets=ts)
            return out
    return events


def perform(config,*,practice='context',sections=(),melody=None,local=None,genre='unspecified',
            preferences=None,side='auto',mode='free'):
    import schulenberg_space as space
    if config.get('right','ornaments')!='ornaments' or config.get('seconds') is not None or config.get('guarded',True) is False:
        raise ValueError('Expected the complete guarded MR06 bass path')
    trace,text=resolve(config,practice,sections,melody,local)
    chosen=(preferences or {}).get(genre,side)
    if chosen not in ('auto','dominant','arrival','off'):raise ValueError(chosen)
    old=voice20.Player.project
    plan=cadence9.plan
    previous=(priority_runtime.enabled,priority_runtime.style,priority_runtime.adjust,priority_runtime.trace)
    def written(sl,score,src,meter,style):
        for decision in trace:
            if decision['raised']:
                i=decision['slot'];s=sl[i]
                assert s.t==decision['beat'] and s.text==decision['source']
                sl[i]=cadence9.alter(s,True)
                score[s.event]['parts'][s.part]['tones']=list(sl[i].pcs)
                score[s.event]['alter']=1
        return plan(sl,score,src,meter,style)
    def project(player,i,events,quiet,how):
        base=old(player,i,events,quiet,how)
        return offer(player,i,base,genre,chosen)
    try:
        cadence9.plan=written
        if chosen!='off':voice20.Player.project=project
        priority_runtime.enabled=True;priority_runtime.trace=[]
        priority_runtime.adjust=space.adjust('free') if mode=='free' else space.original
        priority_runtime.style=genre
        p=grips04.perform(**config)
        assert p['expanded']==text
        p.update(written=text,expanded=effective(text,trace),third07=trace)
        return p
    finally:
        voice20.Player.project=old;cadence9.plan=plan
        priority_runtime.enabled,priority_runtime.style,priority_runtime.adjust,priority_runtime.trace=previous
