"""An optional string realization of the same R106 score, harmony, clock and returns."""
from collections import defaultdict
from fractions import Fraction
from functools import lru_cache
import json
from math import exp
from pathlib import Path
from random import Random

import figures
import viol_gesture
from bow_return import Returns
from hands import fingering, options, pitches, plan_register, shapes, utility
from meter_profile import contexts, forecast
from opportunity import features
from r024.ledger24 import fingerprint
from r029.join29 import require, state_of

RESPONSE=True
POSITIONS={'tasto':set(),'direct':set()}


@lru_cache(None)
def bank(name):
    return json.loads(Path(__file__).with_name(name+'.json').read_text())


def choose(kind,s,previous,elapsed,available,solo,rich,bass):
    if solo=='unison':
        # Keep written octaves when both strings are accessible. Otherwise play the bass alone.
        octave=shapes(kind,bass,(bass+12,))
        if octave:
            return max(octave,key=lambda shape:utility(bank('hands')[kind]['weights'],previous,shape,elapsed,kind=kind))
    # A player may thin the proposal. Never infer a new harmony from an ornamental neighbour.
    wanted=set(s.pcs).intersection(available)-{s.b%12}
    if solo or not rich:
        wanted.clear()
    head=bank('hands')[kind]['weights']
    def value(shape):
        pc={m%12 for m in pitches(kind,shape)}
        return (utility(head,previous,shape,elapsed,kind=kind) + 4*len(pc.intersection(s.must))
                + 1.5*int(s.degrees.get(3) in pc))
    return max(options(kind,bass,wanted),key=value)


def ornament(s,seconds,meter,style,amount,rng,*,sounded=True,bow_rhythm=False):
    if amount<=0 or s.d<1.5 or seconds<.72:
        return None
    if style=='sicilienne':
        # Tentative performance-practice prior. Keep the choice open.
        amount *= .25
    # Use the written-sign head as a bounded proposal, leaving the failed performance fit out.
    w=bank('time')['pretrain']['written']
    x=features(s.d,seconds,s.beat,meter)
    z=sum(a*b for a,b in zip(w,x,strict=True))
    # Use only the relative time effect on later key renewal. Center at a one-second host.
    # This combination of two tasks is an editorial proposal, not a calibrated joint fit.
    slope=bank('divisions')['renewed']['weights']['clock'][-1]
    shift=slope*(x[-1]-features(s.d,1.,s.beat,meter)[-1])
    chance=amount/(1+exp(-z-shift))
    if rng.random() >= chance:
        return None
    # Only the two fresh attacks need to fit the same written measure.
    # The longer support may already have been sounding for several bars.
    beat=s.beat+s.d-1
    bar=float(Fraction(meter))*4
    if bow_rhythm:
        beat=round(beat*960)%round(bar*960)/960
    if beat<0 or beat+1>bar+1.e-6:
        return None
    if not sounded:
        # Rejoining a held bass is a rest and one onset. Never apply a
        # learned ratio for two successive pitched attacks to that gap.
        return dict(kind='rejoin',split=.50,offer=chance)
    context=contexts(style,meter,beat,1.)
    model=bank('rhythm')
    # Keep the estimate for general pairs in the trace. A third returning
    # to its starting note is a narrower class (see THIRD_TIMING.md).
    # On this class the general estimate lost to a constant.
    return dict(kind='return',phase=context[2],generalPairDotted=forecast(model['counts'],context,4),
                split=.50,offer=chance)


def project(c,result,kind,prior,*,bow_rhythm=False,interior=None,second=None,unisson=None):
    def render(proposal,plan,ending=None):
        return _project(c,proposal,kind,prior,bow_rhythm=bow_rhythm,interior=interior,plan=plan,
                        unisson=ending)
    if second is not None:
        if unisson and c.get('school')=='couperin' and c.get('florid',0)>0:
            # Settle any earlier placement first. A different final grip
            # must never change the acceptance of an earlier proposal.
            return second(c,result,render,finish=lambda r,p:render(r,p,unisson))
        return second(c,result,render)
    return render(result,None,unisson)


def _project(c,result,kind,prior,*,bow_rhythm,interior,plan,unisson=None):
    meter=str(c['meter']) if '/' in str(c['meter']) else str(c['meter'])+'/4'
    parse=lambda text: figures.read(text,c['key'],float(Fraction(meter))*4)
    written=parse(c['text'])
    each=len(written['events'])
    body=each*c['passes']
    keep=(c.get('continuation') or {}).get('keep')
    parts=defaultdict(list)
    for i,s in enumerate(written['slots']):
        parts[s.event].append((i,s))
    if c.get('finish') and keep is None:
        for i,s in enumerate(parse(c['finish'])['slots']):
            parts[each+s.event].append((len(written['slots'])+i,s))
    # Decide once on the complete written phrase before visiting any repeat.
    register=plan_register(kind,[s.b for run in parts.values() for _,s in run])
    bass=result['bass']
    limit=keep if keep is not None else len(bass)
    source=result['notes']
    prev=tuple(tuple(pos) for pos in prior.get('shape',[]))
    elapsed=prior.get('elapsed',1.)
    bow=prior.get('bow',1)
    viol=prior.get('viol')
    sections=result.get('trace',{}).get('sections',[]) if RESPONSE else []
    boundaries={row['stop'] for row in sections}
    memory=Returns(sections,prior.get('returns',{}),POSITIONS)
    issued=[]
    notes=[]
    previous_notes=[]
    rng=Random(result['seed']+1037)
    style=c.get('style','')
    long_bow=style in ('air','loure','sarabande','sicilienne','pavane')
    for i in range(limit):
        memory.begin(i)
        slot=i%each if i<body else each+i-body
        a=bass[i]
        b=bass[i+1] if i+1<len(bass) else result['length']
        require(b>a and slot in parts,'Missing bass position')
        if slot in c.get('silent',[]):
            viol=viol_gesture.rest(viol,b-a)
            elapsed+=b-a
            continue
        segments=parts[slot]
        for k,(index,s) in enumerate(segments):
            start=a+(b-a)*k/len(segments)
            span=(b-a)/len(segments)
            end=start+span-min(.2*span,.027)
            active={m%12 for m,on,off,_ in source if on<end and off>start+.01}
            solo=next((mode for j,lo,hi,mode in c.get('hands',[])
                       if j==slot and lo<=k/len(segments)<hi),None)
            rich=not solo and index not in c.get('light',[]) and c.get('florid',0)>0
            eligible=rich and span>.42 and (s.beat==0 or s.must)
            double=eligible and rng.random()<.32*c['florid']
            grip=choose(kind,s,prev,elapsed,active,solo,double,register[s.b])
            protected=bool(solo or index in c.get('light',[]))
            grip,echo=memory.plan(grip,prev,s,i+1==limit,span,elapsed,protected)
            study=plan is not None and rich and not echo and len(segments)==1 and i<body
            if study:
                grip=plan.before(grip,i,span,long_bow,s,active,prev,elapsed,eligible,
                                 i+1<limit and i+1 not in boundaries,choose)
            offer=None
            if rich and len(segments)==1 and i+1<limit:
                # A new way to divide a single note must not redraw any
                # later double stops, including those on a different strain.
                local=Random(result['seed']+8191*(i+1))
                offer=ornament(s,span,meter,style,c['florid'],local,sounded=len(grip)==1,
                               bow_rhythm=bow_rhythm)
            lift=None
            if offer:
                unit=span/s.d
                lift=(start+span-unit,start+span-unit*(1-offer['split']))
            stroke=dict(connected=long_bow or echo,strong=s.beat==0,echo=echo)
            release=lift if len(grip)>1 else None
            if study and len(grip)==2:
                grip=plan.prepare(grip,i,parts,bass,each,body,limit,register,viol,start,span,
                                  long_bow,s,release,boundaries,choose)
            if study and release:
                stroke['allow_return']=plan.supported
            group,info,after=viol_gesture.play(grip,start,span,viol,lift=release,**stroke)
            if bow_rhythm and release and not info['division'] and 'upperExit' not in info:
                # An attempted lift changes damping and available bow length.
                # Recompute from the incoming state when a reversal prevents it.
                group,info,after=viol_gesture.play(grip,start,span,viol,lift=None,**stroke)
            if (interior and rich and len(grip)==2 and len(segments)==1 and not echo
                    and i+1<limit and i+1 not in boundaries and i<body):
                group,info,after=interior(
                    group,info,after,slot=s,meter=meter,start=start,span=span,source=source,
                    amount=c['florid'],style=style,seed=result['seed'],event=i)
            if study and len(grip)==2 and not plan.voiced(grip,group):
                # A crossing or lift may consume all the proposed support.
                # Return to the incoming hand and try the written bass alone.
                grip=grip[:1]
                group,info,after=viol_gesture.play(grip,start,span,viol,**stroke)
                plan.receipts[i]=dict(action='single',reason='no overlap during contact')
            if (unisson and c.get('school')=='couperin' and rich and not echo
                    and len(segments)==1 and i>0 and i+1==limit==len(bass)
                    and keep is None and issued and issued[-1]['event']==i-1
                    and result.get('join29',{}).get('after',{}).get('body',{}).get('closed',True)):
                prev_slot=(i-1)%each if i-1<body else each+i-1-body
                pair=unisson(s=s,penult=parts[prev_slot][-1][1],tonic=figures.keyinfo(c['key'])[1],
                             previous=issued[-1],previous_notes=previous_notes,source=source,
                             bank=POSITIONS.get('unisson',{}),prior=viol,start=start,span=span,
                             connected=long_bow,grip=grip,ordinary=info)
                if pair is not None:
                    grip,group,info,after=pair
            keys=pitches(kind,grip)
            left=fingering(grip)
            require(left is not None,'Unplayable string shape')
            viol=after
            if offer and offer['kind']=='return':
                # The departing finger releases before the home fret is seated.
                # Harmony arriving in that gap cannot support this excursion.
                until=lift[1]
                if bow_rhythm:
                    until-=.006+.007*info['contacts'][0]['stop_n']
                heard={m%12 for m,on,off,_ in source if on<until and off>lift[0]}
                move=viol_gesture.quick_return(group,info,viol,lift,heard.intersection(s.pcs))
                if move:
                    offer.update(move)
            memory.commit(group,info,grip,s.b,span,echo,protected)
            info.update(division=offer if info['division'] else None,stroke='bow',right=None)
            if study:
                plan.observe(i,grip,info,offer)
            bow=viol['direction']
            notes.extend(group)
            previous_notes=group
            issued.append(dict(event=i,part=k,at=start,until=max(n[2] for n in group),
                               shape=grip,fingers=left,pitches=keys,written=s.b,**info))
            elapsed=span
            prev=grip
    notes.sort(key=lambda n:(n[1],n[0]))
    require(all(0<=on<off<=result['length']+1.e-8 for _,on,off,_ in notes),'String time range')
    trace=result.setdefault('trace',{})
    trace.update(instrument=kind,grips=issued,proposalSHA256=result['sha256'])
    result.update(notes=notes,sha256=fingerprint([notes,bass,result['length']]))
    return dict(kind=kind,shape=prev,elapsed=elapsed,bow=bow,viol=viol,
                returns=memory.finish())

def realize(config,keyboard,*,bow_rhythm=False,interior=None,second=None,unisson=None):
    c=json.loads(config)
    kind=c.get('instrument')
    if kind != 'viol':
        return keyboard(config)
    try:
        incoming=(c.get('continuation') or {}).get('after')
        prior={}
        if incoming:
            body=dict(state_of(incoming))
            prior=body.pop('stringHand')
            require(prior['kind']==kind,'Instrument changed during a reading')
            c['continuation']['after']=dict(body=body,digest=fingerprint(body))
        proposal=json.dumps(dict(c,instrument='harpsichord'))
        result=json.loads(keyboard(proposal))
        if 'error' in result:
            return json.dumps(result)
        hand=project(c,result,kind,prior,bow_rhythm=bow_rhythm,interior=interior,second=second,
                     unisson=unisson)
        if 'join29' in result:
            join=result['join29']
            join['before']=incoming and incoming['digest']
            # A closed reading has no successor. Leave its terminal proof intact.
            if not join['after']['body']['closed']:
                body=dict(state_of(join['after']),stringHand=hand)
                join['after']=dict(body=body,digest=fingerprint(body))
        return json.dumps(result,allow_nan=False)
    except (ValueError,IndexError,KeyError,TypeError) as exc:
        return json.dumps(dict(error='String hand: '+str(exc)[:240]))
