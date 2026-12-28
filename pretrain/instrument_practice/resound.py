"""One same-key bass repetition on a strong pulse in the opt-in air study.

Reserve the written attack on track zero. The extra played contact belongs
to the left hand, track one, under the existing verified upper hand.
"""
from functools import lru_cache, wraps
from unittest.mock import patch

import exchange
import exchange_levels
import grips04
import handoff
import inner_balance
import intent_hold
import play
import reader
import record
from r117 import renew117

METHOD = 'room'


def observe(event):
    """Optional native receipt, never part of a reading."""


def repeat(rows,o):
    out = rows.copy()
    m = o['key']
    key = o['start'],m,'L'
    out[key] = dict(rows[key],end=o['up'])
    out[o['again'],m,'L'] = dict(rows[key],tick=o['again'],track=1)
    return out


def stable(sl,i):
    s = sl[i]
    if not inner_balance.eligible(s) or s.get('arrival') or s.get('approach'):
        return False
    for sign in (-1,1):
        j = i+sign
        while 0<=j<len(sl) and sl[j]['b']==s['b']:
            if sl[j]['part'] or sl[j]['text']!=s['text'] or sl[j]['pcs']!=s['pcs']:
                return False
            j += sign
    return True


def options(base,rows,at,forecast=None):
    sig = tuple(base['time_signature'])
    if sig not in ((4,4),(2,2),(3,4),(3,2)):
        return
    bar = 3840*sig[0]//sig[1]
    stride = bar//2 if sig in ((4,4),(2,2)) else bar
    sl = base['structure']
    keys = exchange_levels.calibration()['keys']
    for row in base['voicelines']:
        i = row['slot']
        if (i+1==len(sl) or row.get('prior') or row.get('simplified')
                or row['action']!='base' or not stable(sl,i)):
            continue
        s = sl[i]
        m = s['b']
        a = round(s['t']*960)
        b = a+round(s['d']*960)
        grip = set(s['voicing'])
        if (b-a<bar or round(s['beat']*960)%bar or len(grip)!=3 or m+7 not in grip
                or m+12 not in grip or s['degrees'][5]!=(m+7)%12
                or {x%12 for x in grip}!=set(s['pcs']) or any(str(x) not in keys for x in grip|{m})):
            continue
        active = [r for r in rows.values() if r['tick']<b and r['end']>a]
        left = [r for r in active if r['hand']=='L']
        if (len(left)!=1 or left[0].get('track')!=0 or left[0]['tick']!=a or left[0]['pitch']!=m
                or 'transfer' in left[0] or left[0]['end']>b
                or any(r['pitch'] not in grip for r in active if r['hand']=='R')):
            continue
        end = left[0]['end']
        gap = round(.076*960000000/base['trajectory'][s['event']]['mpb'])
        for tick in range(a+stride,end,stride):
            up = tick-gap
            if (at(tick)-at(a)<1.6 or at(end)-at(tick)<.8 or at(tick)-at(a)>5.
                    or not any(r['hand']=='R' and r['tick']<=up and r['end']>tick for r in active)):
                continue
            key = keys[str(m)]
            age = (at(up)-at(a))*1000
            down = exchange_levels.held(key,age)
            drop = exchange_levels.held(key,100)-down
            if down>-37:
                continue
            if drop<15 and not (forecast and METHOD=='room'
                    and forecast.due(m,at(tick)-at(a),at(min(end,tick+stride))-at(a))):
                continue
            yield dict(slot=i,key=m,start=a,up=up,again=tick,end=end),drop


def benefits(base,rows,at,o):
    s = base['structure'][o['slot']]
    m = o['key']
    roles = {k:1 if k==m+12 else 3 if k==m+7 else 2 for k in s['voicing']}
    roles[m] = 0
    start = at(o['up'])
    stop = at(round((s['t']+s['d'])*960))
    before,after = (exchange.metrics(f,roles,at,start,stop,True) for f in (rows,repeat(rows,o)))
    return [(a-b if i!=1 else b-a) for i,(a,b) in enumerate(zip(before,after))]


def order(base,rows,forecast=None):
    clock = record.clock(base)[1]
    @lru_cache(maxsize=None)
    def at(tick):
        return clock(tick/960)
    n = 0
    ranked = []
    for o,drop in options(base,rows,at,forecast):
        n += 1
        if METHOD=='fade':
            steps,priority = None,(drop,)
        else:
            steps = benefits(base,rows,at,o)
            if steps[0]<10 or min(steps)<0:
                continue
            priority = (steps[0],steps[1],sum(steps[2:]))
        ranked.append((priority,o,steps))
    observe(dict(status='pool',count=n,eligible=len(ranked),method=METHOD))
    return sorted(ranked,key=lambda x:x[0],reverse=True)[:2]


def split(p,i,events,o):
    if i!=o['slot'] or not events:
        return events
    e,kb = p.env,p.kb
    if (e.organ or e.enter[i] or e.leave[i] or e.carry[i] or i in p.forced or i in p.meter_mask
            or i in p.hide_rhythm or p.log[-1].get('prior') or p.log[-1].get('simplified')
            or i in kb.cad.starts or i in kb.cad.land or e.score[e.sl[i].event]['multi']):
        return events
    a,m,up,tick,end = [o[k] for k in ('start','key','up','again','end')]
    old = a,end,m,'L','bass',True
    if (a!=p.a or end>p.b or old not in events or kb.sec(tick-up)<.049
            or any(h=='L' and k!='bass' for _,_,_,h,k,_ in events)):
        return events
    trial = list(events)
    trial[trial.index(old)] = (a,up,m,'L','bass',True)
    trial.append((tick,end,m,'L','repeat',True))
    return trial if grips04.feasible(p,i,trial) else events


def reread(native,args,kw,base,o):
    clock = [int(e['mpb']) for e in base['trajectory']]
    perform,renew = play.perform,renew117.renew
    def fixed(*a,**params):
        if params.get('clock33') is None:
            params['clock33'] = clock
        return perform(*a,**params)
    def propose(p,i,events):
        return split(p,i,renew(p,i,events),o)
    with patch.object(play,'perform',fixed),patch.object(renew117,'renew',propose),intent_hold.policy(base):
        return native(*args,**kw)


def preserves(base,trial,expected,o):
    if any(base[k]!=trial[k] for k in ('seed','instrument','expanded','key','time_signature','bpm',
                                      'bass','structure','registration','length')):
        return False
    def choices(p):
        return [(e['mpb'],e['action'],e['mode']) for e in p['trajectory']]
    if choices(base)!=choices(trial):
        return False
    if len(expected)!=len(trial['fingering']['assignments']) or expected!=exchange.index(trial):
        return False
    # Compare unchanged action metadata as well as the assigned hand.
    wanted = []
    for a in base['actions']:
        if a['hand']=='L' and a['m']==o['key'] and round(a['on']*960)==o['start']:
            if a['kind']!='bass' or not a['bass']:
                return False
            wanted += [dict(a,end=o['up']/960),dict(a,on=o['again']/960,bass=0,kind='repeat')]
        else:
            wanted.append(a)
    def stamp(a):
        return a['on'],a['m'],a['hand']
    if sorted(trial['actions'],key=stamp)!=sorted(wanted,key=stamp):
        return False
    reader.verified24(trial)
    return True


def guarded(native,forecast=None):
    if getattr(native,'_resound',False):
        return native
    @wraps(native)
    def read(*args,**kw):
        base = native(*args,**kw)
        if (METHOD=='off' or not handoff.enabled.get() or kw.get('passes',1)!=1
                or kw.get('style')!='air' or kw.get('light') or kw.get('continuation')
                or kw.get('bass') or base['instrument']!='harpsichord'
                or base['registration'].get('rank')!='8'):
            return base
        try:
            rows = exchange.index(base)
            if len(rows)!=len(base['fingering']['assignments']):
                return base
            if forecast:
                with patch.object(exchange_levels,'power',forecast.power):
                    ranked = order(base,rows,forecast)
            else:
                ranked = order(base,rows)
        except exchange.REFUSAL + (OSError,):
            return base
        for _,o,steps in ranked:
            try:
                trial = reread(native,args,kw,base,o)
                status = 'issued' if preserves(base,trial,repeat(rows,o),o) else 'withdrawn'
            except exchange.REFUSAL:
                status = 'declined'
            observe(dict(status=status,offer=o,method=METHOD,steps=steps))
            if status=='issued':
                return trial
        return base
    read._resound = True
    return read
