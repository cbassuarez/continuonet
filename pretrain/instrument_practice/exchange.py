"""Exchange two free restrikes in a held 5/3 before the keyboard solver.

The original physical reading is a reference and a fallback, never edited.
Only the practice bridge under speaking.policy's reader lock mounts this.
"""
from functools import lru_cache, wraps
from math import ceil
from unittest.mock import patch

import exchange_levels
import handoff
import inner_balance
import intent_hold
import play
import reader
import record
import speaking
import voice15
from r034 import commit34

METHOD = 'room'
REFUSAL = (ValueError, AssertionError, IndexError, KeyError, RuntimeError, voice15.Blocked)


def observe(event):
    """Optional diagnostic outside both the score and the response."""


def index(plan):
    return {(r['tick'],r['pitch'],r['hand']):r for r in plan['fingering']['assignments']}


def changes(o):
    t,x,g,u = o['early']
    s,y,h,v = o['late']
    return ((t,x,g,u,s),(s,y,h,v,t))


def projected(rows,o):
    """Expected assignments, preserving each physical key's gap and finger."""
    changed = rows.copy()
    for old,m,gap,prev,new in changes(o):
        before = rows[prev,m,'R']
        after = rows[old,m,'R']
        if ('transfer' in before or 'transfer' in after or before['end']!=old-gap
            or before['finger']!=after['finger'] or (new,m,'R') in rows):
            return
        changed[prev,m,'R'] = dict(before,end=new-gap)
        changed[new,m,'R'] = dict(changed.pop((old,m,'R')),tick=new)
    return changed


def repetitions(rows):
    groups = {}
    for t,m,h in rows:
        if h=='R':
            groups.setdefault(t,set()).add(m)
    seq = [groups[t] for t in sorted(groups)]
    return tuple(sum(seq[i-k:i]==seq[i:i+k] for i in range(k,len(seq)-k+1))
                 for k in (1,2,3))


def playable(old,new,o,at,a):
    for start,m,gap,prev,tick in changes(o):
        end = new[tick,m,'R']['end']
        if (tick-gap<a or at(tick)-at(tick-gap)<.049 or at(tick)-at(prev)<.485
                or at(tick-gap)-at(prev)<.20 or at(end)-at(tick)<.22):
            return False
        if not any(h=='R' and k!=m and t<=tick-gap and f['end']>tick
                   for (t,k,h),f in new.items()):
            return False
    return all(a<=b for a,b in zip(repetitions(new),repetitions(old)))


def pool(base,rows,at):
    sl = base['structure']
    keys = exchange_levels.calibration()['keys']
    for row in base['voicelines']:
        taps = row.get('speaking',{}).get('contacts')
        if (not taps or len(taps)<2 or row.get('prior') or row.get('simplified')
                or row['action']!='base'):
            continue
        i = row['slot']
        s = sl[i]
        if i+1>=len(sl) or not inner_balance.eligible(s):
            continue
        bass = s['b']
        if any(q['b']==bass and (q['pcs']!=s['pcs'] or q['text']!=s['text'] or q['part'])
               for q in sl[max(0,i-1):i+2]):
            continue
        grip = set(s['voicing'])
        if (len(grip)!=3 or bass+7 not in grip or bass+12 not in grip
                or s['degrees'][5]!=(bass+7)%12 or {m%12 for m in grip}!=set(s['pcs'])
                or any(str(m) not in keys for m in grip|{bass})):
            continue
        a = round(960*s['t'])
        b = a+round(960*s['d'])
        local = [(u,m,h) for (u,m,h),v in rows.items() if u<b and v['end']>a]
        if any(m not in grip|{bass} or (h=='L')!=(m==bass) for u,m,h in local):
            continue
        free = []
        for t,m in taps:
            if not a<t<b or (t,m,'R') not in rows:
                continue
            u = max((u for u,x,h in local if h=='R' and x==m and u<t),default=None)
            if u is None:
                continue
            gap = t-rows[u,m,'R']['end']
            if gap>0 and t-gap>=a:
                free.append((t,m,gap,u))
        for late in free:
            t,m,_,prev = late
            if m!=bass+7:
                continue
            for early in free:
                u,k,_,_ = early
                if (k==m or not prev<u<t or rows[u,k,'R']['end']<=t
                        or at(t)-at(u)<.20):
                    continue
                offer = dict(slot=i,early=early,late=late)
                new = projected(rows,offer)
                if new and playable(rows,new,offer,at,a):
                    yield offer,new


def metrics(rows,roles,at,begin,stop,wet):
    notes = [(roles[m],m,at(t),at(v['end'])-at(t)) for (t,m,_),v in rows.items()
             if m in roles and at(t)<stop and at(v['end'])+.700>begin]
    total = [0]*6
    ratio = 10**1.2
    floor = 10**-5.5
    for step in range(ceil(begin*40),ceil(stop*40)):
        now = step/40
        power = [0.]*4
        for j,m,on,d in notes:
            age = now-on
            if wet:
                power[j] += exchange_levels.power(m,age,d)
            elif 0<=age<d:
                power[j] += inner_balance.power(m,age)
        low,octave,third,fifth = power
        root = low+octave
        total[0] += fifth>floor and fifth>ratio*low
        total[1] += max(root,third,fifth)>floor and max(root,third,fifth)<=ratio*min(root,third,fifth)
        for j,(x,y,z) in enumerate(((root,third,fifth),(third,fifth,root),(fifth,root,third)),2):
            total[j] += min(y,z)>floor and ratio*x<min(y,z)
        total[5] += fifth>floor and fifth>ratio*root
    return total


def benefits(base,old,new,at,offer,wet):
    sl = base['structure']
    s = sl[offer['slot']]
    bass = s['b']
    roles = {m:1 if m==bass+12 else 3 if m==bass+7 else 2 for m in s['voicing']}
    roles[bass] = 0
    begin = min(at(min(t,u)-g) for t,_,g,_,u in changes(offer))
    stop = max(at(old[t,m,'R']['end']) for t,m,*_ in changes(offer))+.700
    # Count carried sound only for the same written chord in the same position.
    end = s['t']+s['d']
    for q in sl[offer['slot']+1:]:
        if any(q[k]!=s[k] for k in ('b','pcs','voicing','text','cycle')) or q['part']:
            break
        end = q['t']+q['d']
    stop = min(stop,at(round(960*end)))
    left,right = [metrics(rows,roles,at,begin,stop,wet) for rows in (old,new)]
    return [(a-b if i!=1 else b-a) for i,(a,b) in enumerate(zip(left,right))]


def order(base,rows,at):
    ranked = []
    n = 0
    for offer,new in pool(base,rows,at):
        n += 1
        if METHOD=='age':
            priority = (at(offer['late'][0])-at(offer['early'][0]),)
            steps = None
        else:
            steps = benefits(base,rows,new,at,offer,METHOD=='room')
            if steps[0]<=0 or min(steps)<0:
                continue
            priority = (steps[0],steps[1],sum(steps[2:]))
        ranked.append((priority,offer,steps))
    observe(dict(status='pool',count=n,eligible=len(ranked),method=METHOD))
    return sorted(ranked,key=lambda item:item[0],reverse=True)[:2]


def propose(p,i,proposal,o):
    if not proposal or i!=o['slot']:
        return proposal
    e,kb = p.env,p.kb
    if (e.organ or e.enter[i] or e.leave[i] or e.carry[i] or e.score[e.sl[i].event]['multi']
            or i in kb.cad.starts or i in kb.cad.land or i in p.forced or i in p.meter_mask
            or i in p.hide_rhythm or p.log[-1].get('prior') or p.log[-1].get('simplified')):
        return proposal
    contacts,held,taps = proposal
    changed = list(taps)
    promised = commit34.promises(p.log)
    for old,m,gap,prev,new in changes(o):
        if (m not in contacts or (old,m,gap) not in taps or not p.a<=new-gap<new<p.b
                or promised.get((prev,m),0)>new-gap):
            return proposal
        before = max([contacts[m][0]]+[t for t,x,_ in taps if x==m and t<old])
        if before!=prev or any(x==m and min(old,new)<=t<=max(old,new) and t!=old
                               for t,x,_ in taps):
            return proposal
        changed[changed.index((old,m,gap))] = new,m,gap
    changed.sort(key=lambda tap:tap[0])
    return contacts,held,changed


def preserves(base,trial,expected):
    if any(base[k]!=trial[k] for k in ('seed','instrument','expanded','key','time_signature','bpm',
                                      'bass','structure','registration','length')):
        return False
    def choices(plan):
        return [(e['mpb'],e['action'],e['mode']) for e in plan['trajectory']]
    if choices(base)!=choices(trial):
        return False
    if len(expected)!=len(trial['fingering']['assignments']) or expected!=index(trial):
        return False
    # Check the material which the transport will receive, independently of
    # the hand assignment. Both must agree with the proposed two restrikes.
    sounding = {(round(a['on']*960),a['m'],a['hand']):round(a['end']*960)
                for a in trial['actions']}
    if (len(sounding)!=len(trial['actions'])
            or sounding!={k:f['end'] for k,f in expected.items()}):
        return False
    reader.verified24(trial)
    def left(plan):
        return [e for e in plan['actions'] if e['hand']=='L']
    return left(base)==left(trial) and len(base['actions'])==len(trial['actions'])


def reread(native,args,kw,base,offer):
    clock = [int(e['mpb']) for e in base['trajectory']]
    perform,renew = play.perform,speaking.renew
    def fixed(*a,**params):
        if params.get('clock33') is None:
            params['clock33'] = clock
        return perform(*a,**params)
    def play_keys(p,i,events,amount):
        if i!=offer['slot']:
            return renew(p,i,events,amount)
        ordinary = speaking.plan
        def choose(p,i,events,amount):
            return propose(p,i,ordinary(p,i,events,amount),offer)
        # Read the taps after any pulse and support proposals. The original
        # solver still checks feasibility, commitments and physical history.
        with patch.object(speaking,'plan',choose):
            return renew(p,i,events,amount)
    with patch.object(play,'perform',fixed),patch.object(speaking,'renew',play_keys),intent_hold.policy(base):
        return native(*args,**kw)


def guarded(native):
    if getattr(native,'_exchange',False):
        return native
    @wraps(native)
    def read(*args,**kw):
        base = native(*args,**kw)
        if (METHOD=='off' or not handoff.enabled.get() or kw.get('passes',1)!=1 or kw.get('light')
                or kw.get('continuation') or kw.get('bass') or base['instrument']!='harpsichord'
                or base['registration'].get('rank')!='8'):
            return base
        try:
            rows = index(base)
            if len(rows)!=len(base['fingering']['assignments']):
                return base
            seconds = record.clock(base)[1]
            @lru_cache(maxsize=None)
            def at(tick):
                return seconds(tick/960)
            ranked = order(base,rows,at)
        except REFUSAL + (OSError,):
            return base
        for _,o,steps in ranked:
            try:
                trial = reread(native,args,kw,base,o)
                ok = preserves(base,trial,projected(rows,o))
                status = 'issued' if ok else 'withdrawn'
            except REFUSAL:
                status = 'declined'
            observe(dict(status=status,offer=o,method=METHOD,steps=steps))
            if status=='issued':
                return trial
        return base
    read._exchange = True
    return read
