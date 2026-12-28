"""An already invited third may share one legal renewal of the bass.

Only mounted in the practice bridge, under the existing reader lock. The
ordinary performance remains the fallback. No released event is edited.
"""
from functools import lru_cache, wraps
from unittest.mock import patch

import exchange
import exchange_levels
import forecast
import handoff
import record
import resound
import speaking
from r034 import commit34


def movement(rows,o):
    """Expected new finger assignments, same finger and same reset time."""
    t,m,g,prev=o['third']
    tick=o['again']
    old=rows[t,m,'R']
    before=rows[prev,m,'R']
    if ('transfer' in old or 'transfer' in before or old['finger']!=before['finger']
            or (tick,m,'R') in rows or before['end']!=t-g):
        return
    result=resound.repeat(rows,o)
    result[prev,m,'R']=dict(before,end=tick-g)
    result[tick,m,'R']=dict(result.pop((t,m,'R')),tick=tick)
    return result


def alternatives(base,rows,at,o):
    i=o['slot']
    slot=base['structure'][i]
    taps=base['voicelines'][i].get('speaking',{}).get('contacts',())
    tick=o['again']
    for t,m in taps:
        if (m%12!=slot['degrees'].get(3) or not 0<abs(t-tick)<=480
                or (t,m,'R') not in rows or abs(at(t)-at(tick))>.4):
            continue
        # Only move an internal repetition of an existing key. The earlier
        # contact and its release both belong to the same score event.
        prev=max((u for u,k,h in rows if k==m and h=='R' and o['start']<=u<t),default=None)
        if prev is None or at(tick)-at(prev)<.485:
            continue
        gap=t-rows[prev,m,'R']['end']
        if (gap<=0 or at(tick)-at(tick-gap)<.049 or at(tick-gap)-at(prev)<.20
                or at(rows[t,m,'R']['end'])-at(tick)<.22):
            continue
        offer=dict(o,third=(t,m,gap,prev))
        new=movement(rows,offer)
        if not new or not any(h=='R' and k!=m and u<=min(tick-gap,o['up']) and v['end']>tick
                              for (u,k,h),v in new.items()):
            continue
        if any(a>b for a,b in zip(exchange.repetitions(new),exchange.repetitions(rows))):
            continue
        yield offer,new


def score(base,rows,other,at,o):
    s=base['structure'][o['slot']]
    m=o['key']
    roles={k:1 if k==m+12 else 3 if k==m+7 else 2 for k in s['voicing']}
    roles[m]=0
    # Charge both earlier and later lifts. Include carried sound as far as
    # the next change of grip or the end of both altered key releases.
    t,k,g,_=o['third']
    begin=at(min(t-g,o['again']-g,o['up']))
    stop=s['t']+s['d']
    for q in base['structure'][o['slot']+1:]:
        if q['part'] or any(q[key]!=s[key] for key in ('b','voicing','pcs','text','cycle')):
            break
        stop=q['t']+q['d']
    end=min(at(round(stop*960)),at(max(o['end'],rows[t,k,'R']['end']))+.700)
    before,after=[exchange.metrics(r,roles,at,begin,end,True) for r in (rows,other)]
    return [(a-b if i!=1 else b-a) for i,(a,b) in enumerate(zip(before,after))]


def choose(base,rows):
    clock=record.clock(base)[1]
    @lru_cache(maxsize=None)
    def at(tick):
        return clock(tick/960)
    single=[]
    both=[]
    n=paired=0
    for o,_ in resound.options(base,rows,at,forecast):
        n+=1
        steps=resound.benefits(base,rows,at,o)
        if steps[0]>=10 and min(steps)>=0:
            single.append((o,steps))
            continue
        if steps[0]<10:
            continue
        for offer,new in alternatives(base,rows,at,o):
            paired+=1
            delta=score(base,rows,new,at,offer)
            if delta[0]>=10 and min(delta)>=0:
                both.append((offer,delta))
    resound.observe(dict(status='pool',count=n,eligible=len(single),pairs=paired,
                         acceptedPairs=len(both),method=resound.METHOD))
    def rank(row):
        _,v=row
        return (v[0],v[1],sum(v[2:]))
    return (sorted(single,key=rank,reverse=True)+sorted(both,key=rank,reverse=True))[:2]


def align(p,i,proposal,o):
    if not proposal or i!=o['slot']:
        return proposal
    contacts,held,taps=proposal
    t,m,g,prev=o['third']
    tick=o['again']
    if (m not in contacts or (t,m,g) not in taps or not p.a<=prev<tick-g<tick<p.b
            or commit34.promises(p.log).get((prev,m),0)>tick-g
            or max([contacts[m][0]]+[u for u,k,_ in taps if k==m and u<t])!=prev
            or any(k==m and min(t,tick)<=u<=max(t,tick) and u!=t for u,k,_ in taps)):
        return proposal
    changed=list(taps)
    changed[changed.index((t,m,g))]=(tick,m,g)
    return contacts,held,sorted(changed,key=lambda tap:tap[0])


def matches(base,trial,rows,o):
    if 'third' not in o:
        return resound.preserves(base,trial,resound.repeat(rows,o),o)
    t,m,g,prev=o['third']
    expected=movement(rows,o)
    # Compare the entire new action list against a reference altered only
    # at the two nominated right-hand actions. This copy is never played.
    actions=[]
    for a in base['actions']:
        if a['hand']=='R' and a['m']==m:
            when=round(a['on']*960)
            if when==prev:
                a=dict(a,end=(o['again']-g)/960)
            elif when==t:
                a=dict(a,on=o['again']/960)
        actions.append(a)
    return expected is not None and resound.preserves(dict(base,actions=actions),trial,expected,o)


def guarded(native):
    control=resound.guarded(native,forecast)
    @wraps(native)
    def read(*args,**kw):
        if resound.METHOD!='pair':
            return control(*args,**kw)
        base=native(*args,**kw)
        if (not handoff.enabled.get() or kw.get('passes',1)!=1 or kw.get('style')!='air'
                or kw.get('light') or kw.get('continuation') or kw.get('bass')
                or kw.get('projection') is not None or base['instrument']!='harpsichord'
                or base['registration'].get('rank')!='8'):
            return base
        try:
            rows=exchange.index(base)
            if len(rows)!=len(base['fingering']['assignments']):
                return base
            with patch.object(exchange_levels,'power',forecast.power),patch.object(resound,'METHOD','room'):
                ranked=choose(base,rows)
        except exchange.REFUSAL+(OSError,):
            return base
        for o,steps in ranked:
            ordinary=speaking.plan
            def offer(p,i,events,amount):
                proposal=ordinary(p,i,events,amount)
                return align(p,i,proposal,o) if 'third' in o else proposal
            try:
                with patch.object(speaking,'plan',offer):
                    trial=resound.reread(native,args,kw,base,o)
                status='issued' if matches(base,trial,rows,o) else 'withdrawn'
            except exchange.REFUSAL:
                status='declined'
            resound.observe(dict(status=status,offer=o,steps=steps,method='pair'))
            if status=='issued':
                return trial
        return base
    return read
