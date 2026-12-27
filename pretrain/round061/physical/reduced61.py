"""Optional final pass after *all* ordinary, explicit full alternates decline."""
from copy import deepcopy
from hashlib import sha256

import numpy as np

from r024.strokes import strokes24 as st
from r044 import back44
from r055 import guard55

need, tick = st._need, st._tick
# These are downstream of the committed-line, cadence and omission checks.
ELIGIBLE = ('grip or carry count','outgoing tie','short event','short grip or early release',
            'bass released before stroke')


def _group(p,i):
    # Re-run native gates through the line lock. Only a carry, stationary
    # outgoing tie, or insufficient length for the full brush may be relaxed.
    try:
        st._group(p,i,'alternate')
    except st.Decline as exc:
        if str(exc) not in ('grip or carry count','outgoing tie'):
            raise
    s = p['structure'][i]
    start, stop = s['t'], s['t']+s['d']
    rows = [a for a in p['actions'] if a['on']<stop and a['end']>start]
    right = sorted((a for a in rows if a['hand']=='R'),key=lambda a:a['m'])
    keys = [a['m'] for a in right]
    need(len(keys)==len(set(keys))==3 and keys==sorted(s['voicing']),'not one three-key grip')
    need(keys[0]>=max(48,s['b']+3) and keys[-1]-keys[0]<=12 and
         {m%12 for m in keys}<=set(s['pcs']),'voicing')
    need(not any(a['hand']=='L' and not a['bass'] for a in rows),'left addition')
    fresh = [a for a in right if a['on']>=start]
    need(all(a['i']==i and a['kind'] in ('place','spread') for a in fresh),'prepared contact')
    free = [a for a in fresh if a['end']<=stop and a['through']==s['event']]
    need(len(free)>=2,'fewer than two free keys')
    return right,free


def _order(keys,r):
    return keys[::-1] if r%2 else keys


def _move(q,i,width,turns,time):
    s = q['structure'][i]
    right, free = _group(q,i)
    moving = free[-width:]
    anchor = [a for a in right if a not in moving]
    need(len(moving)==width and len(anchor)==3-width,'wrong moving set')
    keys = [a['m'] for a in moving]
    cut, stop = tick(s['t']), tick(s['t']+s['d'])
    scale = time(cut+1)-time(cut)
    span = lambda u,v:(time(v)-time(u))/960000
    def at(ms):
        t = cut+round(ms*960000/scale)
        need(abs(span(cut,t)-ms)<=2,'clock within event')
        return t
    need(all(span(cut,tick(n['on']))<=240 for n in right),'late source attack')
    bass = next(n for n in q['actions'] if n['event']==s['event'] and n['bass'])
    # Seeded free attack intervals in the R059 brush range. No training claim.
    rng = np.random.default_rng([q['seed'],i,6101])
    t = float(rng.uniform(11,23))
    if anchor:
        t = max(t,span(cut,tick(anchor[0]['on']))+35)
    run = []
    for r in range(turns):
        order = _order(keys,r)
        stamps = [t]
        for _ in order[1:]:
            stamps.append(stamps[-1]+float(rng.uniform(62.5,69 if r==1 else 82)))
        release = stamps[-1]+float(rng.uniform(64,78))
        for j,m in enumerate(order):
            run.append((m,at(stamps[j]),None if r==turns-1 else at(release+7*j)))
        t = release+7*(width-1)+float(rng.uniform(78,99))
    last = run[-1][1]
    need(span(last,stop)>=95,'short event')
    need(all(span(last,tick(n['end']))>=95 for n in right),'short grip or early release')
    need(bass['on']==s['t'] and span(last,tick(bass['end']))>=50,'bass released before stroke')
    before = deepcopy(moving)
    rows = q['fingering']['assignments']
    fingers,actions = {},{}
    for a in moving:
        m = a['m']
        matching = [n for n in rows if n['track']==2 and n['pitch']==m
                    and (n['tick'],n['end'])==(tick(a['on']),tick(a['end']))]
        need(len(matching)==1 and 'transfer' not in matching[0],'moving transfer')
        fingers[m],actions[m] = matching[0],a
    for m,u,v in run:
        if v is None:
            actions[m]['on'] = u/960
            fingers[m]['tick'] = u
        else:
            q['actions'].append(dict(actions[m],on=u/960,end=v/960,kind='ornament'))
            rows.append(dict(fingers[m],tick=u,end=v))
    q['actions'].sort(key=lambda a:a['on'])
    rows.sort(key=lambda n:n['tick'])
    q['events'] = st._event_rows(q)
    line = q['voicelines'][i]
    prior = {k:line.pop(k) for k in st.HEARING if k in line}
    notes = [(a['m'],tick(a['on']),tick(a['end'])) for a in q['actions'] if a['hand']=='R']
    voices = st.poly10.read(notes,s['voicing'],cut,stop)
    strikes = {(m,t) for m,t,_ in notes if t>=cut}
    line.update(voices=voices,strikes=[[v for v in g if v[:2] in strikes] for g in voices])
    shape = dict(width=width,turns=turns,stationary=deepcopy(anchor),
                 fingers=[fingers[m]['finger'] for m in keys])
    return dict(slot=i,event=s['event'],cut=cut,before=before,prior_hearing=prior,
                future_refingered=0,reduced61=shape)


def observe(p,ledger,mode,change):
    """Reconstruct direction, physical repetitions and partial lifts from MIDI."""
    shape = change['reduced61']
    i,start = change['slot'],change['cut']
    w,h = shape['width'],shape['turns']
    need(mode=='alternate' and (w,h) in ((2,2),(2,3),(3,2)),'invalid return')
    stop = ledger['slots'][i]['stop']
    clock = st.keyaudit.clock(ledger['tempo'])
    ms = lambda u:clock(u)/(1000*ledger['ppq'])
    now = ms(start)
    sounding = [n for n in ledger['contacts'] if n['track'] and n['start']<stop and n['stop']>start]
    keys = [a['m'] for a in change['before']]
    need(len(set(keys))==w and keys==sorted(keys) and all(a['track']==2 for a in sounding),'wrong hand')
    still = [n for n in sounding if n['pitch'] not in keys]
    active = sorted((n for n in sounding if n['pitch'] in keys),key=lambda n:n['start'])
    need([n['pitch'] for n in active]==sum((_order(keys,r) for r in range(h)),[]),'return direction')
    need(sorted(keys+[n['pitch'] for n in still])==sorted(p['structure'][i]['voicing'])
         and len(still)==len(shape['stationary'])==3-w,'missing partner')
    if still:
        a,b = still[0],shape['stationary'][0]
        need((a['start'],a['stop'],a['pitch'],a['kind'])==
             (tick(b['on']),tick(b['end']),b['m'],b['kind']),'moved partner')
        need(a['start']<active[0]['start'] and a['stop']>active[-1]['start'],'partner stopped')
    on,off = ([n[k]-now for n in active] for k in ('on_ms','off_ms'))
    need(min(on)>=0 and min(b-a for a,b in zip(on,on[1:]))>=60,'indistinct attacks')
    need(all(v-u>=60 for u,v in zip(on,off)),'shortened key')
    for j,m in enumerate(keys):
        hits = [n for n in active if n['pitch']==m]
        need(all(n['physical']['finger']==shape['fingers'][j] for n in hits)
             and hits[-1]['stop']==tick(change['before'][j]['end']),'changed finger or release')
    gaps = [on[k+w]-max(off[k:k+w]) for k in range(0,(h-1)*w,w)]
    need(min(gaps)>=70 and all(min(off[k:k+w])>on[k+w-1] for k in range(0,h*w,w)),'lost lift')
    def row(n):
        return dict(action=n['action'],pitch=n['pitch'],track=n['track'],on_ms=round(n['on_ms']-now,3),
                    off_ms=round(n['off_ms']-now,3),finger=n['physical']['finger'],
                    voice=n['line']['voice'],role=n['line']['role'])
    return dict(attacks=[row(n) for n in active],carried=[row(n) for n in still if n['start']<start],
                stationary=[row(n) for n in still],cue_ms=round(now,3),span_ms=round(on[-1]-on[0],3),
                direction='up-down-up' if h==3 else 'up-down',
                moving_lifts_ms=[round(g,3) for g in gaps],whole_hand_lift=(w==3))


def _try(p,log,check,i,width,turns,clock,old,failed):
    q = deepcopy(p)
    change = _move(q,i,width,turns,clock)
    data = st.assess10.encode(q)
    raw = st.keyaudit.decode(data)
    need(st.keyaudit.scan(*raw)['passed'],'key audit')
    need(st.substitution15.verify(*raw,q['fingering']['assignments']),'fixed fingering')
    checks = st._validate(q,data)
    guard55.support(p,q,None)
    need(not back44.lost(q,{x for x in back44.motions(p) if back44.physical(p,x)}),'lost motion')
    prior,revised = st.voices24.audit(p),st.voices24.audit(q)
    need(all(prior[k]==revised[k] for k in ('warnings','unresolved')),'stale voice attribution')
    digest = sha256(data).hexdigest()
    need(digest!=log['reference'],'identical MIDI')
    q['mr06'].update(sha256=digest,midi=digest,checks=checks)
    t = q['round024']
    t.update(sha256=digest,changed=digest!=t['details']['reference'],verified=checks['literal'],
             movement=st.movement22.trace(q,model='recent',quantized=False))
    entry = dict(log,applied=1,status='explicit',sha256=digest,change=change,return_declines=failed[:])
    st._seal(q,entry)
    actual = st.reader.performance(q)
    st._compare(old,actual,log['mode'],change)
    change['observed'] = observe(q,actual,log['mode'],change)
    st._seal(q,entry)
    check(q)
    st.verify(q)
    return q


def after(p,declined,check,*,diagnostic=None):
    """Declared fallback. Every native refusal and non-participating arm stays intact."""
    log = declined['strokes24']
    if not check or log['status']!='declined' or log['mode']!='alternate':
        return declined
    clock = st.keyaudit.clock(st.keyaudit.decode(st.reader.verified24(p))[1])
    old = st.reader.performance(p)
    failed = []
    for d in log['declines']:
        if d['reason'] not in ELIGIBLE:
            continue
        i = d['slot']
        try:
            _,free = _group(p,i)
        except st.Decline as e:
            if diagnostic is not None: diagnostic.append(dict(slot=i,reason=str(e)))
            continue
        forms = [(3,2),(2,2)] if len(free)==3 else [(2,3),(2,2)]
        for w,h in forms:
            try:
                return _try(p,log,check,i,w,h,clock,old,failed)
            except (AssertionError,ValueError) as exc:
                why = str(exc) if isinstance(exc,st.Decline) else 'native verification: '+str(exc)[:130]
                rec = dict(slot=i,width=w,turns=h,reason=why)
                failed.append(rec)
                if diagnostic is not None: diagnostic.append(rec)
    return declined
