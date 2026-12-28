"""Renew a fading member of a held 5/3 at an existing keyboard attack.

Work inside the opt-in practice reader lock. Use only proposals before hand
commitment and return the untouched original whenever verification fails.
"""
from bisect import bisect_left
from functools import wraps
from math import log10
from unittest.mock import patch

import handoff
import figure_support
import intent_hold
import play
import speaking
import voice15
from r034 import commit34


def power(key, age):
    """Interpolate calibrated 100 ms dry power at the requested center."""
    if age<0:return 0.
    ts,bank=handoff.bank()
    if age>ts[-1] or key not in bank:return 0.
    curve=bank[key]
    j=bisect_left(ts,age)
    if not j:return 10**(curve[0]/10)
    w=(age-ts[j-1])/(ts[j]-ts[j-1])
    return 10**((curve[j-1]+w*(curve[j]-curve[j-1]))/10)


def deficits(db):
    d,t,f=db
    return tuple(min(b,c)>-55 and a<min(b,c)-12 for a,b,c in
                 ((d,t,f),(t,f,d),(f,d,t)))+(f>-55 and f>d+12,)


def saved(notes,roles,renew,at,until):
    """Exposure to a competing chord after one existing tap, in 25 ms steps."""
    # Start after the 100 ms attack. Only credit sound within this slot.
    total=[0]*4
    for n in range(4,1+int((until-at)*40)):
        t=at+n/40
        powers=[1e-15]*3
        for m,a,b in notes:
            if a<=t<b:
                powers[roles[m]]+=power(m,t-a)
        before=deficits([10*log10(x) for x in powers])
        powers[roles[renew]]=power(renew,t-at)+1e-15
        after=deficits([10*log10(x) for x in powers])
        for j in range(4):
            total[j]+=int(before[j])-int(after[j])
    return tuple(total)


def eligible(s):
    return (s['text'] in ('_', '53') and not s['part'] and not s.get('hemi')
            and not s.get('terminal') and not s.get('to_end') and s['d']>=2
            and {s['b']%12,s['degrees'].get(3),s['degrees'].get(5)}==set(s['pcs']))


def offers(plan):
    """Select on the actual, clocked alternatives of this one complete hand."""
    sl=plan['structure']
    actions=plan['actions']
    assignments={(r['tick'],r['pitch'],r['hand']):r for r in plan['fingering']['assignments']}
    for row in plan['voicelines']:
        taps=row.get('speaking',{}).get('contacts')
        if not taps or row.get('prior') or row.get('simplified') or row['action']!='base':continue
        i=row['slot']
        s=sl[i]
        if not eligible(s) or i+1>=len(sl):continue
        if any(x['b']==s['b'] and (x['text']!=s['text'] or x['pcs']!=s['pcs'] or x['part'])
               for x in sl[max(0,i-1):i+2]):continue
        mset=set(s['voicing'])
        if len(mset)!=3 or {m%12 for m in mset}!=set(s['pcs']):continue
        roles={m:(s['b']%12,s['degrees'][3],s['degrees'][5]).index(m%12) for m in mset|{s['b']}}
        if not roles.keys()<=handoff.bank()[1].keys():continue
        a=round(960*s['t'])
        b=a+round(960*s['d'])
        second=plan['trajectory'][s['event']]['mpb']/960000000
        # This slot has one constant tempo. Held notes can reach back across
        # earlier bass events at a different tempo.
        starts=[]
        for (_,on,_,_),traj in zip(plan['bass'],plan['trajectory']):
            tick=round(on*960)
            if tick>a:break
            starts.append((tick,traj['mpb']/960000000))
        def elapsed(tick):
            if tick>=a:return (tick-a)*second
            end=a
            lag=0.
            for u,rate in reversed(starts):
                lag+=(end-max(tick,u))*rate
                if u<=tick:break
                end=u
            return -lag
        notes=[(v['m'],round(v['on']*960),round(v['end']*960),v['hand'],v['kind'])
               for v in actions if v['on']*960<b-.01 and v['end']*960>a+.01]
        if any(m not in roles or (h=='L')!=(m==s['b']) for m,_,_,h,_ in notes):continue
        sounding=[(m,elapsed(u),elapsed(v)) for m,u,v,_,_ in notes]
        for tick,partner in taps:
            if not a<tick<b or elapsed(tick)<.25:continue
            # Do not thicken an existing pair, a roll or a fast division.
            if [(m,u) for m,u,v,h,_ in notes if h=='R' and abs(tick-u)*second<.2]!=[(partner,tick)]:
                continue
            active={m:(u,v) for m,u,v,h,k in notes if h=='R' and k in ('place','spread')
                    and u<tick<v and v>=tick+round(.16/second)}
            if len(active)!=2 or set(active)|{partner}!=mset:continue
            for m,(u,v) in active.items():
                witness=assignments.get((u,m,'R'))
                if not witness or 'transfer' in witness or witness['end']!=v:continue
                at=elapsed(tick)
                until=min(elapsed(b),elapsed(v),at+2.)
                if at-elapsed(u)<.6 or until-at<.45:continue
                changes=saved(sounding,roles,m,at,until)
                if changes[roles[m]]<12 or min(changes)<0:continue
                up=tick-round(.076/second)
                yield dict(slot=i,split=(u,m,up,tick,v),partner=partner,role=roles[m],steps=changes)


def insert(p,i,proposal,offer):
    if not proposal or i!=offer['slot']:return proposal
    env,kb=p.env,p.kb
    if (env.organ or env.enter[i] or env.leave[i] or env.carry[i]
        or env.score[env.sl[i].event]['multi'] or i in kb.cad.starts or i in kb.cad.land
        or i in p.forced or i in p.meter_mask or i in p.hide_rhythm
        or p.log[-1].get('prior')):return proposal
    if (any(j<len(env.sl) and env.sl[j].b==env.sl[i].b and env.sl[j].cycle==env.sl[i].cycle
            for j in (i-1,i+1) if j>=0) and not figure_support.repeated(env,i)):return proposal
    u,m,up,tick,v=offer['split']
    contacts,held,taps=proposal
    if m not in contacts or tick>=p.b or up<=p.a:return proposal
    if [x for t,x,_ in taps if t==tick]!=[offer['partner']]:return proposal
    left=max([contacts[m][0]]+[t for t,x,_ in taps if x==m and t<tick])
    if left!=u or commit34.promises(p.log).get((left,m),0)>up:return proposal
    if any(t>tick and x==m and t-g<=tick for t,x,g in taps):return proposal
    # The other original finger must sound uninterrupted through both lifts.
    remaining=set(contacts)-{offer['partner'],m}
    if len(remaining)!=1:return proposal
    other,=remaining
    if (contacts[other][0]>up or contacts[other][1]<=tick or
        any(x==other and t>up and t-g<tick for t,x,g in taps)):return proposal
    new=list(taps)
    j=next(j for j,(t,_,_) in enumerate(new) if t==tick)
    new.insert(j+1,(tick,m,tick-up))
    return contacts,held,new


def observed(stage,offer,outcome):
    """Native audit hook with no effect on inference."""


def intact(base,trial,wanted):
    if not handoff.preserves(base,trial,wanted):return False
    if any(base[k]!=trial[k] for k in ('length','instrument','time_signature')):return False
    def gestures(p):
        return [(r['action'],r['mode']) for r in p['trajectory']]
    if gestures(base)!=gestures(trial):return False
    return len(trial['actions'])==len(base['actions'])+1


def guarded(native):
    if getattr(native,'_inner_balance',False):return native
    @wraps(native)
    def read(*args,**kw):
        if not handoff.enabled.get() or kw.get('passes',1)!=1:return native(*args,**kw)
        refused=set()
        check=handoff.preserves
        def remember(base,trial,requested):
            ok=check(base,trial,requested)
            if not ok:refused.update(requested)
            return ok
        with patch.object(handoff,'preserves',remember):
            base=native(*args,**kw)
        if base['instrument']!='harpsichord':return base
        clock=[int(e['mpb']) for e in base['trajectory']]
        original=play.perform
        def matched(*a,**kwargs):
            if kwargs.get('clock33') is None:kwargs['clock33']=clock
            return original(*a,**kwargs)
        attempts=[]
        if len(refused)==1:attempts.append(('entry',None,refused))
        options=sorted(offers(base),key=lambda x:-x['steps'][x['role']])
        # Bound re-reading. Try a single split, never a series of additions.
        for o in options[:2]:attempts.append(('inside',o,{o['split']}))
        ordinary=speaking.plan
        for stage,o,wanted in attempts:
            def propose(p,i,events,amount):
                result=ordinary(p,i,events,amount)
                return insert(p,i,result,o) if o else result
            try:
                with patch.object(play,'perform',matched),patch.object(speaking,'plan',propose),intent_hold.policy(base):
                    trial=native(*args,**kw)
                safe=intact(base,trial,wanted)
            except (ValueError,AssertionError,IndexError,KeyError,RuntimeError,voice15.Blocked) as exc:
                observed(stage,o,type(exc).__name__)
                continue
            observed(stage,o,'issued' if safe else 'withdrawn')
            if safe:return trial
        return base
    read._inner_balance=True
    return read
