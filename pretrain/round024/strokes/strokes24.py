"""R024. A single explicit, post-solve keyboard illustration on a verified take.

No alternate reading, live decisions, history updates or inferred style. Run in
the same isolated player as reader.chains. See PLAN.md and README.md for scope.
"""
from copy import deepcopy
from hashlib import sha256

import assess10
import figures
import keyaudit
import legacy06
import mr09
import poly10
import reader
import sonority9
import substitution15
import validate06
from r022.movement import movement22
from r024 import fixed24, ledger24
from r024.recall import recall24
from r024.voices import voices24

MODES = ('off', 'held_up', 'held_down', 'crush', 'passing', 'alternate', 'redistribute')
PPQ = 960
HEARING = ('voices', 'strikes', 'heard_beats', 'late_attack', 'heard13', 'heard20')
LOCKED = ('grip04', 'mr04', 'clausula09', 'close07', 'basis34', 'commit34', 'step34',
          'held34', 'fork', 'handoff', 'recall24', 'rank', 'onsets', 'left_octave15')


class Decline(ValueError):
    """A visible reason to leave this particular event unchanged."""


def _need(test, reason):
    if not test:
        raise Decline(reason)


def _tick(q):
    return round(q * PPQ)


def _event_rows(p):
    return [[a['m'], a['on'], a['end'] - a['on'], a['bass']] for a in p['actions']]


def _validate(p, data):
    """Keep the archive's complete native guards, including score-specific checks."""
    if not __debug__:
        raise RuntimeError('R024 verification requires Python assertions')
    uid = p['mr06']['exercise']
    legacy06._check(p, data, uid, {})
    mr09.verify(p, keyaudit.decode(data))
    report = validate06.validate(uid, p, data, {})
    if report['motions'].get('hammer_pairs') or report['motions'].get('no_fingering'):
        raise ValueError('Invalid keyboard motion')
    omit = set(p['round024']['omit'])
    if any(n['hand'] == 'R' and n['i'] in omit and n['kind'] not in ('place','spread','resolution')
           for n in p['actions']):
        raise ValueError('Ornament in suppressed slot')
    recall24.verify(p, data)
    return {k:report[k] for k in ('literal','summary','motions','routes','opportunities')}


def _group(p, i, mode):
    s, line = p['structure'][i], p['voicelines'][i]
    event, start, stop = s['event'], s['t'], s['t'] + s['d']
    _need(i not in p['round024']['omit'], 'omitted')
    _need(not s['part'] and [start, s['d']] == list(p['bass'][event][1:3]), 'divided figure')
    _need(not any(i in (c['approach'], c['arrival']) for c in p['cadential']['cadences']),
          'cadence')
    _need(not any(i in (a,b) for a,b,*_ in p['counterpoint']['required_motion'])
          and not any(i in (a,a+1) for a,*_ in voices24._obligations(p['structure'])), 'resolution')
    _need(not any(event in (c['event']-1,c['event']) for c in
                  p['round024']['details'].get('approaches',())), 'marked approach')
    _need(line['slot'] == i and line['action'] == 'base' and not line.get('prior')
          and not any(k in line for k in LOCKED), 'committed line')
    notes = [a for a in p['actions'] if a['on'] < stop and a['end'] > start]
    right = sorted((a for a in notes if a['hand']=='R'), key=lambda a:a['m'])
    fresh = [a for a in right if a['on'] >= start]
    held = [a for a in right if a['on'] < start]
    _need(len(right) == 3 and len(held) == int(mode.startswith('held_')), 'grip or carry count')
    _need(all(a['i']==i and a['kind'] in ('place','spread') for a in fresh), 'prepared contact')
    _need(all(a['end'] <= stop and a['through']==event for a in fresh), 'outgoing tie')
    keys = [n['m'] for n in right]
    _need(keys == sorted(s['voicing']) and len(set(keys))==3 and keys[0] >= max(48,s['b']+3)
          and keys[-1]-keys[0] <= 12 and {m%12 for m in keys} <= set(s['pcs']), 'voicing')
    _need(not any(n['hand']=='L' and not n['bass'] for n in notes), 'left addition')
    return fresh, held


def _outside(s, m):
    # Use the native independent checker's implied thirds as well as the written chord.
    allowed = set(s['pcs']) | {s['b']%12}
    if s['role'] in ('53','7','_') and 3 not in dict(figures.stack(s['text'])):
        allowed.update(((s['b']+3)%12,(s['b']+4)%12))
    return m%12 not in allowed and (m - 7*s['sig'])%12 in figures.NAT


def _path(s, keys, mode):
    """Pitch, start ms, optional release ms, role. None keeps the exact final note-off."""
    if mode.startswith('held_'):
        order = keys if mode=='held_up' else keys[::-1]
        return [(order[0], 21, None, 'principal'), (order[1], 194, None, 'principal')]
    if mode=='redistribute':
        _need(7 <= keys[0]-s['b'] <= 12, 'left reach or close spacing')
        return [(keys[0], 22, None, 'left'), (keys[1], 134, None, 'principal'),
                (keys[2], 205, None, 'principal')]
    if mode=='alternate':
        # Three short sweeps with complete lifts. Each return has the opposite direction.
        rows = []
        for r, t in enumerate((17, 355, 686)):
            for j, m in enumerate(keys if r!=1 else keys[::-1]):
                rows.append((m, t+(0, 73, 142)[j], t+223+j*10 if r<2 else None,
                             'brush' if r<2 else 'principal'))
        return rows
    if mode=='crush':
        spread = [(m,t,None,'principal') for m,t in zip(keys,(18,126,235),strict=True)]
        for j in (1,2):
            m, t = spread[j][:2]
            for x in (m-1, m+1):
                if _outside(s,x) and x <= min(84, keys[0]+12):
                    return spread[:j] + [(x,t-43,t+42,'crush')] + spread[j:]
        raise Decline('no diatonic semitone within grip')
    if mode=='passing':
        # The source lifts, steps through an outside key, and returns as harmony.
        # A sustained chord plus a nearby attack alone is not a passing voice.
        for j in (0,1):
            a,b = keys[j:j+2]
            for x in range(a+1,b):
                clashes = ((x-s['b'])%12 in (1,2,5,6,10,11) or
                           j==1 and (x-keys[0])%12 in (1,2,6,10,11))
                if max(x-a,b-x)>2 or not _outside(s,x) or not clashes:
                    continue
                lead = [(keys[0],18,None,'principal')] if j else []
                tail = [] if j else [(keys[2],350,None,'principal')]
                t = 105 if j else 18
                return lead + [(a,t,t+74,'departure'), (x,t+81,t+159,'passing'),
                               (b,t+168,None,'principal'), (a,t+249,None,'principal')] + tail
        raise Decline('no dissonant diatonic path')
    raise ValueError('No stroke path for requested mode')


def _propose(q, i, mode, decoded, group):
    s = q['structure'][i]
    fresh, held = group
    keys = {n['m']:n for n in fresh}
    path = _path(s, list(keys), mode)
    cut = _tick(s['t'])
    time = keyaudit.clock(decoded[1])
    scale = time(cut+1) - time(cut)
    latest = path[-1][1]
    _need(time(_tick(s['t']+s['d'])) - time(cut) >= (latest+95)*1000*PPQ, 'short event')
    def at(ms):
        t = cut + round(ms*PPQ*1000 / scale)
        _need(abs((time(t)-time(cut))/(PPQ*1000)-ms) <= 2, 'clock within event')
        return t/PPQ
    _need(all(a['end'] >= at(latest+95) for a in fresh+held), 'short grip or early release')
    _need(all(a['on'] <= at(240) for a in fresh), 'late source attack')
    bass = next(n for n in q['actions'] if n['event']==s['event'] and n['bass'])
    _need(bass['on']==s['t'] and bass['end'] >= at(latest+50), 'bass released before stroke')
    before = [dict(n) for n in fresh]
    for m,t,u,role in path:
        if u is None:
            n = keys[m]
            n['on'] = at(t)
            if role=='left':
                n['hand'] = 'L'
        else:
            n = dict(fresh[0], on=at(t), end=at(u), m=m, kind='ornament')
            q['actions'].append(n)
    q['actions'].sort(key=lambda n:n['on'])
    q['events'] = _event_rows(q)
    from instrument import render
    q['temperament'] = render.tuning(n['m'] for n in q['actions'])
    # Only the right-hand hearing is inferred here. The redistributed key has
    # its actual left-hand support role and its original rank in the comparison.
    line = q['voicelines'][i]
    prior = {k:line.pop(k) for k in HEARING if k in line}
    notes = [(a['m'], _tick(a['on']), _tick(a['end'])) for a in q['actions'] if a['hand']=='R']
    voices = poly10.read(notes, s['voicing'], cut, _tick(s['t']+s['d']))
    strikes = {(m,t) for m,t,_ in notes if t>=cut}
    line.update(voices=voices, strikes=[[v for v in group if v[:2] in strikes] for group in voices])
    return dict(slot=i, event=s['event'], cut=cut, before=before, prior_hearing=prior)


def _assign(p, q, decoded, cut):
    """Re-solve once. Freeze every earlier finger including complete carry transfers."""
    witness = substitution15.solve(*decoded)
    _need(witness['passed'], 'no continuous fingering')
    q['fingering']['assignments'] = deepcopy(witness['assignments'])
    def index(r):
        return {(n['tick'],n['end'],n['pitch'],n['track']):n for n in r['fingering']['assignments']}
    prior = index(p)
    now = index(q)
    _need(all(k in now for k in prior if k[0] < cut), 'lost earlier contact')
    for k,n in now.items():
        if k in prior:
            n.clear()
            n.update(deepcopy(prior[k]))
    if not substitution15.verify(*decoded, q['fingering']['assignments']):
        # Restore the fresh witness and use the archive's fixed-prefix solver.
        # The sole permitted new left key has no counterpart in the old score.
        q['fingering']['assignments'] = witness['assignments']
        added_left = [n for k,n in index(q).items() if k[3]==1 and k not in prior]
        if added_left:
            # Pin just the prefix. Any incompatible left witness must decline.
            for k,n in index(q).items():
                if k[0] < cut:
                    n.clear()
                    n.update(deepcopy(prior[k]))
            _need(substitution15.verify(*decoded,q['fingering']['assignments']), 'prefix fingering')
        else:
            fixed = fixed24.constrain(p,q,decoded,cut)
            _need(fixed is not None, 'prefix fingering')
            q['fingering'] = fixed
    now = index(q)
    changed = [k for k,n in prior.items() if k in now and now[k]!=n]
    _need(not any(k[0]<cut for k in changed), 'earlier finger changed')
    return len(changed)


def _observed(p, ledger, mode, change):
    """Re-read heard intervals from the ledger, without trusting the requested shape."""
    i, start = change['slot'], change['cut']
    stop = ledger['slots'][i]['stop']
    clock = keyaudit.clock(ledger['tempo'])
    origin = clock(start)/(1000*ledger['ppq'])
    def row(n):
        return dict(action=n['action'], pitch=n['pitch'], track=n['track'],
                    on_ms=round(n['on_ms']-origin,3), off_ms=round(n['off_ms']-origin,3),
                    finger=n['physical']['finger'], voice=n['line']['voice'], role=n['line']['role'])
    sounding = [n for n in ledger['contacts'] if n['track'] and n['start']<stop and n['stop']>start]
    kept = [row(n) for n in sounding if n['start'] < start]
    fresh = [row(n) for n in sounding if n['start'] >= start]
    pitches = [n['pitch'] for n in fresh]
    expected = sorted(n['m'] for n in change['before'])
    keys = sorted(set(pitches))
    on, off = ([n[k] for n in fresh] for k in ('on_ms','off_ms'))
    _need(bool(fresh) and min(b-a for a,b in zip(on,on[1:])) >= 30, 'indistinct attacks')
    _need(all(u-t>=60 for u,t in zip(off,on)), 'shortened key')
    _need((len(kept)==1 if mode.startswith('held_') else not kept), 'unexpected hold')
    _need([k for k,n in enumerate(fresh) if n['track']==1]==([0] if mode=='redistribute' else []),
          'wrong hand')
    _need(set(expected)<=set(pitches), 'missing original pitch')
    shifts = [round(on[pitches.index(n['m'])]+origin-clock(_tick(n['on']))/(1000*ledger['ppq']),3)
              for n in change['before']]
    result = dict(attacks=fresh, carried=kept, span_ms=round(on[-1]-on[0],3),
                  cue_ms=round(origin,3), first_attack_shifts_ms=shifts)
    _need(len(fresh)>len(expected) or max(map(abs,shifts))>=35, 'near-identical timing')
    if mode.startswith('held_'):
        _need(pitches == (expected if mode=='held_up' else expected[::-1])
              and on[-1]-on[0]>=150 and kept[0]['off_ms']>on[-1]+80, 'unproved held spread')
        result['inner'] = min(expected) < kept[0]['pitch'] < max(expected)
    elif mode=='redistribute':
        _need(pitches==expected and on[1]-on[0] >= 95, 'no inter-hand stagger')
        result.update(lh_semitones=pitches[0]-ledger['slots'][i]['bass'],
                      guide_rank=list(p['structure'][i]['voicing']).index(pitches[0]))
    elif mode=='alternate':
        _need(pitches==expected+expected[::-1]+expected, 'incomplete alternating sweep')
        gaps = [on[k+3]-max(off[k:k+3]) for k in (0,3)]
        _need(min(gaps)>=70 and all(min(off[k:k+3])>on[k+2] for k in (0,3,6)), 'lost hand lift')
        result['lifts_ms'] = [round(gap,3) for gap in gaps]
    else:
        other = [j for j,m in enumerate(pitches) if m not in expected]
        _need(len(other)==1 and set(expected)<set(keys), 'missing outside key')
        j = other[0]
        _need(0<j<len(on)-1 and _outside(p['structure'][i],pitches[j]), 'unlicensed neighbour')
        step = pitches[j+1]-pitches[j]
        overlap = off[j]-on[j+1]
        result.update(overlap_ms=round(overlap,3), outside=pitches[j], target=pitches[j+1])
        if mode=='crush':
            _need(len(on)==4 and abs(step)==1 and 30<=overlap<=54
                  and off[j+1]>=off[j]+80, 'absent crushed semitone')
        else:
            _need(len(on)==5 and 1<=step<=2 and 1<=pitches[j]-pitches[j-1]<=2
                  and off[j-1]<on[j] and overlap<0 and pitches[j-1]==pitches[j+2],
                  'absent passing step')
    return result


def _compare(old, new, mode, change):
    i = change['slot']
    _need(old['tempo']==new['tempo'] and old['slots']==new['slots']
          and old['registration']==new['registration'], 'clock, registration or score changed')
    def unchanged(r):
        # Entire incoming keys, not just attacks or a clipped prefix.
        return sorted((n['start'],n['stop'],n['pitch'],n['track'],n['kind'],n['line']['voices'])
                      for n in r['contacts'] if n['slot']!=i or n['track']==0)
    _need(unchanged(old)==unchanged(new), 'outside offer or bass altered')
    def principal(r):
        return [n for n in r['contacts'] if n['slot']==i and n['track']]
    measured = principal(new)
    for n in principal(old):
        hits = [u for u in measured if u['pitch']==n['pitch']]
        _need(hits and max(u['stop'] for u in hits)==n['stop'], 'lost original release')
        if hits[-1]['track']==2:
            _need(hits[-1]['line']['voices']==n['line']['voices'], 'changed principal attribution')
    _need(not new['summary']['physical']['missing'] and old['summary']['physical']['unresolved_exact']
          == new['summary']['physical']['unresolved_exact'], 'obligation changed')


def _seal(q, log):
    trace = q['round024']
    q['strokes24'] = trace['strokes24'] = log
    trace['evidence'] = ledger24.evidence(q)


def _try(p, mode, i, decoded, old, log):
    q, group = deepcopy((p,_group(p,i,mode)))
    change = _propose(q,i,mode,decoded,group)
    data = assess10.encode(q)
    change['future_refingered'] = _assign(p,q,keyaudit.decode(data),change['cut'])
    checks = _validate(q,data)
    if mode in ('passing','crush'):
        evidence = [r for r in sonority9.analyze(data,q)['details'] if r['slot']==i]
        _need(len(evidence)==1, 'ambiguous dissonance')
        if mode=='passing':
            _need(evidence[0]['role']=='passing', 'unverified passing voice')
        else:
            _need(evidence[0]['overlap_ms']>=30, 'unverified clash')
        change['sonority'] = evidence[0]
    prior, revised = voices24.audit(p), voices24.audit(q)
    for key in ('warnings','unresolved'):
        _need(revised[key]==prior[key], 'stale voice attribution')
    digest = sha256(data).hexdigest()
    _need(digest!=log['reference'], 'identical MIDI')
    q['mr06'].update(sha256=digest, midi=digest, checks=checks)
    trace = q['round024']
    trace.update(sha256=digest, changed=digest!=trace['details']['reference'],
                 verified=checks['literal'], movement=movement22.trace(q,model='recent',quantized=False))
    entry = dict(log, applied=1, status='explicit', sha256=digest, change=change)
    _seal(q,entry)
    new = reader.performance(q)
    _compare(old,new,mode,change)
    change['observed'] = _observed(q,new,mode,change)
    _seal(q,entry)
    return q


def verify(q):
    """Revalidate the derivative, its exported log, and the observed timing."""
    data = reader.verified24(q)
    log = q['round024']['strokes24']
    if q['strokes24']!=log or log['sha256']!=q['round024']['sha256'] or legacy06.encode(q)!=data:
        raise ValueError('Detached stroke evidence')
    if q['events']!=_event_rows(q) or log['sha256']!=q['mr06']['midi']:
        raise ValueError('Detached event list or export')
    checks = _validate(q,data)
    if ledger24.canonical(checks)!=ledger24.canonical(q['mr06']['checks']):
        raise ValueError('Stale keyboard checks')
    actual = reader.performance(q)
    if log['applied']:
        change = log['change']
        if _observed(q,actual,log['mode'],change)!=change['observed']:
            raise ValueError('Stale performance observation')
    elif log['reference']!=log['sha256']:
        raise ValueError('Control or decline changed MIDI')
    return data


def apply(p, mode='off', *, event=None):
    """At one zero-based bass event, or the first verified one in score order."""
    if mode not in MODES:
        raise ValueError('Unknown stroke')
    if event is not None and (type(event)!=int or not 0<=event<len(p['bass'])):
        raise ValueError('Expected an existing zero-based bass event')
    trace = p['round024']
    if ('pince' in trace or 'strokes24' in p or 'strokes24' in trace or trace['model']!='R024'
            or p['mr09']['policy']!='mr09' or trace['mode'] not in ('reference','cadence')
            or trace['remembered']['request'] or 'ninth34' in p or 'ending33' in p):
        raise ValueError('Use a single untreated R024 reference or cadence reading')
    source = reader.verified24(p)
    if (source!=legacy06.encode(p) or p['mr06']['midi']!=trace['sha256']
            or p['events']!=_event_rows(p)):
        raise ValueError('Stale source export')
    checks = _validate(p,source)
    if ledger24.canonical(checks)!=ledger24.canonical(p['mr06']['checks']):
        raise ValueError('Stale source checks')
    old = reader.performance(p)
    decoded = keyaudit.decode(source)
    log = dict(mode=mode, requested=event, reference=trace['sha256'], source_evidence=trace['evidence'],
               sha256=trace['sha256'], applied=0, status='off' if mode=='off' else 'declined',
               stage='post_solve', declines=[])
    if mode!='off':
        for i,s in enumerate(p['structure']):
            if event is not None and s['event']!=event:
                continue
            try:
                q = _try(p,mode,i,decoded,old,log)
            except (ValueError,AssertionError) as exc:
                reason = str(exc) if isinstance(exc,Decline) else 'native verification: '+str(exc)[:140]
                log['declines'].append(dict(slot=i,event=s['event'],reason=reason))
                continue
            verify(q)
            return q
    q = deepcopy(p)
    _seal(q,log)
    verify(q)
    return q
