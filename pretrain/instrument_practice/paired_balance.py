"""Try one delayed finger on a repeated 5/3 after two others have rejoined."""
from contextlib import contextmanager
from math import log10
from unittest.mock import patch

import figure_support
import handoff
import inner_balance
from r034 import commit34


def flags(db,margin):
    d,t,f=db
    return tuple(min(b,c)>-55 and a<min(b,c)-margin for a,b,c in
                 ((d,t,f),(t,f,d),(f,d,t)))+(f>-55 and f>d+margin,)


def estimate(notes,roles,renew,at,until):
    """Only replace the proposed string's power. Retain the bass octave."""
    totals={margin:[0]*4 for margin in (9,12,15)}
    for n in range(4,1+int((until-at)*40)):
        t=at+n/40
        before=[1e-15]*3
        after=[1e-15]*3
        for m,start,end in notes:
            if start<=t<end:
                p=inner_balance.power(m,t-start)
                before[roles[m]]+=p
                if m!=renew:after[roles[m]]+=p
        after[roles[renew]]+=inner_balance.power(renew,t-at)
        left=[10*log10(x) for x in before]
        right=[10*log10(x) for x in after]
        for margin,changes in totals.items():
            for j,(a,b) in enumerate(zip(flags(left,margin),flags(right,margin))):
                changes[j]+=int(a)-int(b)
    if any(min(changes)<0 for changes in totals.values()):return (0,0,0,0)
    return tuple(totals[12])


def paired(plan):
    sl=plan['structure']
    keys={(f['tick'],f['pitch'],f['hand']):f for f in plan['fingering']['assignments']}
    starts=[]
    total=0.
    for (_,t,d,_),e in zip(plan['bass'],plan['trajectory']):
        rate=e['mpb']/960000000
        starts.append((round(t*960),total,rate))
        total+=round(d*960)*rate
    notes=[]
    for n in plan['actions']:
        m,u,v=n['m'],round(960*n['on']),round(960*n['end'])
        start,offset,rate=starts[n['event']]
        notes.append((m,u,v,n['hand'],offset+(u-start)*rate))
    for row in plan['voicelines']:
        taps=row.get('speaking',{}).get('contacts')
        if not taps or row.get('prior') or row.get('simplified') or row['action']!='base':continue
        i=row['slot']
        s=sl[i]
        if not inner_balance.eligible(s) or i+1>=len(sl):continue
        if not any(j>=0 and sl[j]['b']==s['b'] and sl[j]['cycle']==s['cycle']
                   for j in (i-1,i+1)):continue
        grip=set(s['voicing'])
        if len(grip)!=3 or {x%12 for x in grip}!=set(s['pcs']):continue
        roles={m:(s['b']%12,s['degrees'][3],s['degrees'][5]).index(m%12) for m in grip|{s['b']}}
        if not roles.keys()<=handoff.bank()[1].keys():continue
        a,origin,rate=starts[s['event']]
        b=a+round(960*s['d'])
        if round(960*s['t'])!=a:continue
        local=[q for q in notes if q[1]<b and q[2]>a]
        if any(m not in roles or (h=='L')!=(m==s['b']) for m,_,_,h,_ in local):continue
        sounding=[(m,on,origin+(min(v,b)-a)*rate) for m,u,v,h,on in local]
        for tick in sorted({t for t,m in taps}):
            pair=sorted(m for t,m in taps if t==tick)
            if len(set(pair))!=2 or len(pair)!=2 or (tick-a)*rate<.25:continue
            nearby=sorted((u,m) for m,u,v,h,_ in local if h=='R' and abs(u-tick)*rate<.22)
            if nearby!=[(tick,m) for m in pair]:continue
            if any(keys[tick,m,'R']['end']<=tick+round(.25/rate) for m in pair):continue
            held=[q for q in local if q[3]=='R' and q[1]<tick<q[2]]
            if len(held)!=1:continue
            m,u,v,_,on=held[0]
            if set(pair)|{m}!=grip or 'transfer' in keys[u,m,'R']:continue
            # No point in the lift may leave the upper hand silent.
            up=tick+max(1,round(.003/rate))
            strike=tick+round(.054/rate)
            if (strike-tick)*rate>.056 or (strike-up)*rate<.049:continue
            at=origin+(strike-a)*rate
            until=min(at+2.,origin+(min(b,v)-a)*rate)
            if at-on<.6 or until-at<.45:continue
            steps=estimate(sounding,roles,m,at,until)
            if steps[roles[m]]<12:continue
            yield dict(slot=i,split=(u,m,up,strike,v),partner=pair,role=roles[m],
                       steps=steps,paired=tick)


def rejoin(p,i,proposal,offer):
    if not proposal or i!=offer['slot']:return proposal
    env,kb=p.env,p.kb
    if (env.organ or env.enter[i] or env.leave[i] or env.carry[i]
        or env.score[env.sl[i].event]['multi'] or i in kb.cad.starts or i in kb.cad.land
        or i in p.forced or i in p.meter_mask or i in p.hide_rhythm or p.log[-1].get('prior')
        or not figure_support.repeated(env,i)):return proposal
    u,m,up,strike,v=offer['split']
    tick=offer['paired']
    contacts,held,taps=proposal
    if m not in contacts or strike>=p.b or tick<=p.a:return proposal
    pair=[j for j,(t,_,_) in enumerate(taps) if t==tick]
    if sorted(taps[j][1] for j in pair)!=offer['partner']:return proposal
    left=max([contacts[m][0]]+[t for t,x,_ in taps if x==m and t<tick])
    if left!=u or commit34.promises(p.log).get((left,m),0)>up:return proposal
    # The third key covers the other two lifts. Both returned notes must
    # then last until its finger has seated the key again.
    if any(left>tick-taps[j][2] or contacts[taps[j][1]][1]<=strike for j in pair):return proposal
    if any(t>tick and t-g<=strike for t,x,g in taps):return proposal
    new=list(taps)
    new.insert(pair[-1]+1,(strike,m,strike-up))
    return contacts,held,new


@contextmanager
def policy():
    """Share the existing control, two-offer budget and final hand check."""
    if not handoff.enabled.get():
        yield
        return
    previous=inner_balance.offers
    insert=inner_balance.insert
    def options(plan):
        ordinary=list(previous(plan))
        if ordinary:yield from ordinary
        else:yield from paired(plan)
    def apply(p,i,proposal,o):
        return (rejoin if 'paired' in o else insert)(p,i,proposal,o)
    with patch.object(inner_balance,'saved',estimate),patch.object(inner_balance,'offers',options), \
         patch.object(inner_balance,'insert',apply):
        yield
