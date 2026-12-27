"""One normalized performance record. Retrospective labels are never causal features."""
from collections import Counter, defaultdict
from hashlib import sha256
import json

import keyaudit
from r022.meter import meter22
from .memory24 import Memory


def canonical(value):
    return json.dumps(value,allow_nan=False,sort_keys=True,separators=(',',':'),
                      default=lambda x:x.item()).encode()


def fingerprint(value):
    return sha256(canonical(value)).hexdigest()


def evidence(p):
    """Bind the musical and physical labels as well as the separate MIDI digest."""
    keys=('key','instrument','seed','meter','time_signature','expanded','bass','fingering',
          'structure','actions','registration','voicelines','cadential','counterpoint',
          'events','temperament','mr06','trajectory')
    trace={k:v for k,v in p['round024'].items() if k!='evidence'}
    return fingerprint(dict({k:p.get(k) for k in keys},trace=trace))


def boundaries(p, clauses):
    n=len(p['bass'])
    if any(type(i)!=int or not 0<i<n for i in clauses) or len(set(clauses))!=len(clauses):
        raise ValueError('Expected distinct, noninitial bass events as clause starts')
    meter=meter22.describe(p)
    explicit=set(clauses)
    starts={0:'start'}
    for j in range(1,n):
        if meter[j-1]['cycle']!=meter[j]['cycle']:
            starts[j]='statement'
        if j in explicit:
            starts[j]='marked'
    return meter,starts


def record(p, midi, *, clauses=()):
    """All evidence points at one decoded note or a written slot in one performance."""
    from .physical.physical24 import analyze
    from .voices.voices24 import annotate
    if sha256(midi).hexdigest()!=p['round024']['sha256']:
        raise ValueError('Unexpected MIDI')
    decoded=keyaudit.decode(midi)
    notes,tempo,ppq=decoded
    time=keyaudit.clock(tempo)
    attacks=[round(q*ppq) for _,q,*_ in p['bass']]
    history=Memory(attacks,decoded)
    signature=meter22.signature(p)[:2]
    metric,starts=boundaries(p,clauses)
    physical=analyze(p,decoded,clauses=tuple(sorted(set(starts)-{0})))
    voices=annotate(p)
    omitted=set(p['round024']['omit'])
    slots=[]
    per_event=defaultdict(list)
    for index,s in enumerate(p['structure']):
        at=round(s['t']*ppq)
        slot=dict(slot=index,event=s['event'],start=at,stop=round((s['t']+s['d'])*ppq),
                  figure=s['text'],role=s['role'],bass=s['b'],voicing=list(s['voicing']),
                  required=sorted(s['must']),omit=index in omitted,
                  pulse=meter22.pulse(*signature,s['beat']))
        slots.append(slot)
        per_event[s['event']].append(index)
    locations=defaultdict(list)
    for c in p['cadential'].get('cadences',[]):
        slot=c['arrival']
        locations[slots[slot]['event']].append(dict(slot=slot,level=c['level'],kind=c['kind'],
            pc=slots[slot]['bass']%12,third=c.get('third')))
    details=p['round024']['details']
    approaches={r['event']:{k:r[k] for k in ('primary','degree','family','local_pc','clause','faults')}
                for r in details.get('approaches',[])}
    movement={r['i']:r for r in p['round024']['movement']}
    from r024.closing import closing24
    plan=closing24.score(p)
    periods=[]
    contexts=[]
    seen={}
    cycle_position={}
    clause=-1
    for j,(m,q,d,*_) in enumerate(p['bass']):
        if j in starts:
            clause+=1
        group=per_event[j]
        written=[slots[i] for i in group]
        if (not written or written[0]['start']!=attacks[j] or written[-1]['stop']!=round((q+d)*ppq)
                or any(s['bass']!=m for s in written)):
            raise ValueError('Slot and bass alignment disagree')
        key=tuple((s['bass'],s['figure'],s['stop']-s['start']) for s in written)
        old=seen.get(key)
        cycle=metric[j]['cycle']
        offset=cycle_position.setdefault(cycle, j)
        previous=cycle_position.get(cycle-1)
        repeat=previous+j-offset if previous is not None else None
        if repeat is not None and (repeat>=offset or contexts[repeat]['pitch']!=m):
            repeat=None
        memory=dict(prior_statement=repeat, prior=old,return_distance=j-old if old is not None else None,
                    prior_clause=contexts[old]['clause'] if old is not None else None,
                    latest=[history.at(i) for i in range(max(j-4,0),j)],
                    prefix16=history.fingerprint(j,16))
        forecast=closing24.predict(plan,j,periods)
        if j+1<len(attacks):
            delta=attacks[j+1]-attacks[j]
            periods.append((time(attacks[j+1])-time(attacks[j]))/(delta*1e6)
                           if abs(delta/ppq-d)<1e-7 else None)
        contexts.append(dict(event=j,tick=attacks[j],pitch=m,slots=group,clause=clause,
            boundary=starts.get(j),meter=metric[j],primary=p['key'],cadences=locations[j],
            forecast=forecast,destination=approaches.get(j),memory=memory,movement=movement.get(j)))
        seen[key]=j
    contacts=[]
    for i,(n,voice,hand) in enumerate(zip(p['actions'],voices,physical['contacts'],strict=True)):
        if i!=hand['action'] or slots[n['i']]['event']!=n['event']:
            raise ValueError('Invalid action alignment')
        t,u=round(n['on']*ppq),round(n['end']*ppq)
        track=0 if n['bass'] else 1 if n['hand']=='L' else 2
        contacts.append(dict(action=i,start=t,stop=u,pitch=n['m'],track=track,
            on_ms=time(t)/(1000*ppq),off_ms=time(u)/(1000*ppq),hand=n['hand'],kind=n['kind'],
            event=n['event'],slot=n['i'],physical=hand,line=voice))
    if sorted((r['start'],r['stop'],r['pitch'],r['track']) for r in contacts)!=notes:
        raise ValueError('Decoded MIDI does not equal annotated contacts')
    totals=Counter(r['line']['status'] for r in contacts)
    return dict(schema=24,midi=p['round024']['sha256'],seed=p['seed'],primary=p['key'],
        instrument=p['instrument'],registration=p['registration'],school=p['round024']['school'],
        ppq=ppq,tempo=tempo,events=contexts,slots=slots,contacts=contacts,joins=physical['joins'],
        summary=dict(physical=physical['summary'],attribution=dict(totals),clauses=clause+1))
