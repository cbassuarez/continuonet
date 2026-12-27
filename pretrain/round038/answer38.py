"""An adjacent-finger answer after a tied root has settled on the local fifth.

Use the original solved performance as the proposal. The provisional score,
finger assignments and any emitted continuation must agree before commitment.
"""
from contextvars import ContextVar
from copy import deepcopy
from functools import wraps
from hashlib import sha256
from types import SimpleNamespace

import assess10
import keyaudit
import legacy06
from r024 import ledger24
from r029 import join29

PPQ = 960
UNIT = PPQ * 1000
_RESTORE = ContextVar("restore38", default=False)


def observe(base, record):
    """Only mark activity the first solve actually put on a faulty arrival."""
    if not _RESTORE.get():
        return
    record['displaced'] = []
    for row in record['faults']:
        slot = row['slot'] + 1
        kinds = sorted({a['kind'] for a in base['actions'] if a['i']==slot and a['hand']=='R'
                        and a['kind'] not in ('place','spread','resolution')})
        if kinds and slot-1 in record['held']:
            record['displaced'].append(dict(slot=slot,kinds=kinds))


class Decline(Exception):
    pass


def need(ok,msg):
    if not ok:
        raise Decline(msg)


def ticks(note):
    return round(note['on']*PPQ),round(note['end']*PPQ)


def contact(a):
    return a['tick'],a['end'],a['pitch'],a['track']


def original(p,i,raw):
    need(i>0 and i-1 in join29.sevenths(p,None),'no written arrival')
    s=p['structure'][i]
    t,z=[round(v*PPQ) for v in (s['t'],s['t']+s['d'])]
    check=t+(z-t)//5
    need(i not in p['round024']['omit'],'omitted')
    need(i+1<len(p['structure']) and not s['part'] and tuple(p['bass'][s['event']][1:3])==(s['t'],s['d']),'terminal or divided')
    need(not any(h['start']<=s['t']<h['arrival'] for h in p['cadential']['hemiolas']),'hemiola')
    need(not any(c['arrival']==i and c['kind']=='phrygian' for c in p['cadential']['cadences']),'marked close')
    approach=p['structure'][i-1]
    need(set(approach['degrees'])=={7,6,3} and set(s['degrees'])=={8,5,3},'figures')
    roots=[m for m in s['voicing'] if m%12==s['b']%12]
    need(len(roots)==1,'common root')
    kept=roots[0]
    need(len(s['voicing'])==len(approach['voicing'])==3,'three voices')
    line=p['voicelines'][i]
    need(line['action']=='base' and not line.get('prior') and
         not {'grip04','fork','mr04','handoff','clausula09','onsets'}&line.keys() and
         line.get('close07',{}).get('result')!='played','committed line')
    sounding=[a for a in p['actions'] if ticks(a)[0]<z and ticks(a)[1]>t]
    right=[a for a in sounding if a['hand']=='R']
    fresh=[a for a in right if ticks(a)[0]>=t]
    held=[a for a in right if ticks(a)[0]<t]
    bass=[a for a in sounding if a['bass'] and ticks(a)[0]==t and a['m']==s['b']]
    need(len(held)==1 and held[0]['m']==kept and len(fresh)==2 and len(bass)==1,'two moving voices and one tie')
    need(all(a['i']==i and a['kind'] in ('place','spread','resolution') for a in fresh),'occupied')
    need(all(x<=check<y for x,y in map(ticks,right+bass)),'early chord')
    by_pc={a['m']%12:a for a in fresh}
    need(set(by_pc)=={s['degrees'][3],s['degrees'][5]},'destinations')
    time=keyaudit.clock(raw[1])
    scale=time(t+1)-time(t)
    need(time(z)-time(t)==scale*(z-t),'tempo change')
    return SimpleNamespace(s=SimpleNamespace(**s),t=t,z=z,check=check,time=time,scale=scale,
        moving={d:by_pc[s['degrees'][d]] for d in (3,5)},held=held[0],bass=bass[0],slot=i)


def propose(g,role,direction):
    import cadence9,poly10
    h=g.moving[role]
    m=h['m']
    a,b=ticks(h)
    need(b<=g.z and h['through']==h['event'],'outgoing tie')
    aux=poly10.scale(g.s,m,1).get(direction)
    need(aux is not None and abs(m-aux) in (1,2),'step')
    need(aux%12 not in cadence9.excluded(g.s) and aux%12 not in g.s.pcs,'alteration or unison')
    third=(g.s.degrees[3]-g.s.b)%12
    need(third in (3,4) and (aux-g.s.b)%12!=7-third,'opposite third')
    chord=[aux if x==m else x for x in g.s.voicing]
    need(chord==sorted(set(chord)) and chord[-1]-chord[0]<=12 and
         max(g.s.b+1,35)<=aux<=84,'register or crossing')
    def ms(v):
        return round(v*UNIT/g.scale)
    joint=max(ticks(n)[0] for n in g.moving.values())
    lift=max(g.check+1,g.t+round(.32*(g.z-g.t)),joint+ms(180))
    enter=lift+ms(14)
    release=enter+ms(108)
    last=release+ms(14)
    need(b-last>=ms(170),'no room for return')
    need(all(ticks(n)[1]>last for n in (g.bass,g.held,g.moving[8-role])),'support ended')

    return [(a,lift,m),(enter,release,aux),(last,b,m)]


def perform(p,g,role,proposed):
    from r024.strokes.normalize24 import _hearing
    from statistics import median
    import inflect13
    from instrument import render
    h=g.moving[role]
    (a,_,m),(enter,_,aux),(last,_,_)=proposed
    rank=g.s.voicing.index(m)
    kind='diminution-'+'TAS'[rank]
    q=deepcopy(p)
    j=next(j for j,x in enumerate(p['actions']) if x is h)
    q['actions'][j:j+1]=[dict(h,on=x/PPQ,end=y/PPQ,m=k,kind=kind) for x,y,k in proposed]
    q['actions'].sort(key=lambda n:n['on'])
    q['events']=[[n['m'],n['on'],n['end']-n['on'],n['bass']] for n in q['actions']]
    q['temperament']=render.tuning(n['m'] for n in q['actions'])
    line=q['voicelines'][g.slot]
    # Refresh attacks, beat windows (including a beat closed on the next slot),
    # detected activity, voice tracks and end-of-event timing from actual keys.
    before=_hearing(q,g.slot,keyaudit.decode(assess10.encode(q))[0])
    need(not before['through'],'unexpected outgoing transfer')
    need(list(line['strikes'][rank])==[(k,x,y) for x,y,k in proposed],'unassigned gesture')
    sign=1 if aux>m else -1
    gaps=[(g.time(v)-g.time(u))/(UNIT*1000) for u,v in ((a,enter),(enter,last))]
    if 'heard13' in line:
        line['heard13']=[dict(i=g.slot,rank=rank,shape=inflect13.label((0,sign,0)),keys=(m,aux,m),
                              direction=-sign,last=m,speed=median(x for x in gaps if .055<=x<=.32),gaps=gaps)]
    line.update(action='line',type='answer38',family='neighbor',keys=[m,aux,m],
                onsets=[a,enter,last],rank=rank)
    return q


def pin(q,orig,proposed,decoded):
    import fingers15,substitution15
    rows=q['fingering']['assignments']
    host,=[r for r in rows if contact(r)==orig]
    need('transfer' not in host,'host transfer')
    rows.remove(host)
    part=[dict(host,tick=a,end=b,pitch=m) for a,b,m in proposed]
    rows.extend(part)
    rows.sort(key=contact)
    f=host['finger']
    sign=1 if proposed[1][2]>orig[2] else -1
    alt=f+sign
    need(alt in fingers15.FINGERS,'finger boundary')
    part[1]['finger']=alt
    need(substitution15.verify(*decoded,rows),'finger assignment')
    return [f,alt,f]


def preserved(p,q,g,orig,proposed,raw,data):
    need(g.slot not in q['round024']['omit'],'omitted')
    ns,tempo,ppq=keyaudit.decode(data)
    need((tempo,ppq)==raw[1:],'clock')
    old={(a,b,m,k) for a,b,m,k in raw[0]}
    need(orig in old and (proposed[0][0],proposed[-1][1],proposed[0][2],2)==orig
         and proposed[-1][2]==orig[2],'outer limits')
    need(proposed[0][1]>g.check and proposed[1][0]>g.check,'early change')
    need(all(any(k==m and track==2 and a<=g.check<b for a,b,k,track in ns)
             for m in g.s.voicing),'early chord')
    added={(*v,2) for v in proposed}
    need(len(ns)==len(old)+2 and set(ns)==(old-{orig})|added,'other contact')
    before={contact(a):a for a in p['fingering']['assignments']}
    after={contact(a):a for a in q['fingering']['assignments']}
    need(all(after.get(k)==r for k,r in before.items() if k!=orig),'assignment')
    need(all(after[(*v,2)]['finger']==before[orig]['finger'] for v in proposed[::2]),'principal finger')
    need(all(q[k]==p[k] for k in ('seed','registration','instrument','bass','structure','counterpoint')),'score')


def validate(p,q,g,orig,proposed,raw,data):
    import mr09,keyaudit
    from r024.strokes import strokes24
    from r024.physical.physical24 import analyze
    from r022.cadence import policy
    preserved(p,q,g,orig,proposed,raw,data)
    decoded=keyaudit.decode(data)
    checks=strokes24._validate(q,data)
    need(mr09.verify(q,decoded)==p['mr09']['joined'],'MR09')
    src=p['round024']['details']['approaches']
    marks={r['event']:r['degree'] for r in src}
    new=policy.inspect(q,marks)
    need(len(new)==len(src) and not any(r['faults'] for r in new),'cadences')
    for r in new:
        if r['family']=='retained-seventh':
            fixed,=[v['start'] for v in r['lines'] if v['fixed']]
            need(any(x<r['join']<u and m==fixed and h==2 for x,u,m,h in decoded[0]),'literal tie')
    need(not analyze(q,decoded)['summary']['unresolved_exact'],'exact motion')


    need(keyaudit.scan(*decoded)['passed'],'keyboard')
    join29.complete(q,join29.sevenths(q,None),q['fingering']['assignments'])
    return checks,new


def join(q, g, orig, notes, request, projection):
    """Compare the *committed* keys, including shifts and projection edits."""
    trace=q['round024']
    old=trace['join29']
    new=join29.judge(q,request,join29.state_of(request.get('after')),projection)
    for k in ('before','keep','pause_ms','resolved'):
        need(new[k]==old[k],'changed entrance')
    before,after=[v['after']['body'] for v in (old,new)]
    for k in ('last','owed','starts','closed','instrument','stages'):
        need(before[k]==after[k],'changed boundary')
    left,right=before['physical'],after['physical']
    need(left['tempo']==right['tempo'] and left['cut']==right['cut'],'changed clock')
    origin=after['starts'][-1]
    def relative(rows):
        return [join29.contact29._shift(r,-origin) for r in rows]
    prior=relative(left['rows'])
    revised=relative(right['rows'])
    host=[r for r in prior if contact(r)==orig]
    need(len(host)==1,'projected host')
    prior.remove(host[0])
    parts=[n for n in q['fingering']['assignments'] if contact(n) in {(*v,2) for v in notes}]
    need(len(parts)==3 and host[0]['finger']==parts[0]['finger'] and 'transfer' not in host[0],
         'changed fingers at boundary')
    need(sorted(prior+parts,key=contact)==sorted(revised,key=contact),'changed projected contacts')
    wanted=join29.sevenths(q,new['keep'])
    join29.complete(q,{g.slot-1:wanted[g.slot-1]},revised)
    for n in (g.bass,g.held,*[v for v in g.moving.values() if v['m']!=orig[2]]):
        need(any(r['tick']==ticks(n)[0] and r['end']>notes[-1][0] and r['pitch']==n['m'] and
                 (r['track']==2)==(n['hand']=='R') for r in revised),'projected support')
    trace['join29']=dict(old,**new)


def attempt(p,g,route,log,raw,request,projection):
    import reader
    from r024.voices import voices24
    from r022.movement import movement22
    role,notes=route['role'],route['notes']
    orig=(*ticks(g.moving[role]),g.moving[role]['m'],2)
    q=perform(p,g,role,notes)
    data=assess10.encode(q)
    fingers=pin(q,orig,notes,keyaudit.decode(data))
    checks,approaches=validate(p,q,g,orig,notes,raw,data)
    old,new=voices24.audit(p),voices24.audit(q)
    need(all(new[k]==old[k] for k in ('warnings','unresolved')),'voice attribution')
    digest=sha256(data).hexdigest()
    q['mr06'].update(sha256=digest,midi=digest,checks=checks)
    need(legacy06.encode(q)==data,'emission')
    trace=q['round024']
    for src,row in zip(trace['details']['approaches'],approaches,strict=True):
        need(src['slot']==row['slot'],'changed approach')
        src.update(row)
    trace.update(sha256=digest,changed=digest!=trace['details']['reference'],
                 verified=checks['literal'],movement=movement22.trace(q,model='recent',quantized=False))
    trace['answer38']=dict(log,status='played',slot=g.slot,route=dict(route,fingers=fingers),sha256=digest)
    trace['evidence']=ledger24.evidence(q)
    if request is not None:
        join(q,g,orig,notes,request,projection)
        trace['evidence']=ledger24.evidence(q)
    obs=reader.performance(q)
    voice='v'+str(g.s.voicing.index(orig[2]))
    actual=[r for r in obs['contacts'] if (r['start'],r['stop'],r['pitch']) in notes and r['track']==2]
    need(len(actual)==3 and all(r['line']['voices']==[voice] for r in actual),'ambiguous rank')
    return q


def routes(p,g,mode,log):
    from .learning import rank38
    choices=[]
    for role in (5,3):
        for direction in (-1,1):
            try:
                notes=propose(g,role,direction)
            except Decline as exc:
                log['screen'].append(dict(slot=g.slot,role=role,direction=direction,reason=str(exc)))
                continue
            score=(0 if mode=='fixed' else rank38.predict(p,g,role,direction,notes,quantized=mode=='byte'))
            choices.append(dict(role=role,direction=direction,notes=notes,score=score))
    return sorted(choices,key=lambda c:-c['score'])


def choose(p,slot,mode,request,projection):
    import reader
    trace=p['round024']
    raw=keyaudit.decode(reader.verified38(p))
    log=dict(status='declined',requested=slot,rank=mode,reference=trace['sha256'],
             screen=[],attempts=[],sha256=trace['sha256'])
    targets=([r['slot'] for r in trace.get('ground28',{}).get('displaced',())]
             if slot=='restore' else [slot])
    keep=(request or {}).get('keep')
    for i in targets:
        try:
            need(0<i<len(p['structure']),'no arrival')
            need(keep is None or p['structure'][i]['event']<keep,'preview')
            need(p['key'].endswith('m'),'primary mode')
            join29.complete(p,join29.sevenths(p,None),p['fingering']['assignments'])
            g=original(p,i,raw)
        except (Decline,ValueError) as exc:
            log['screen'].append(dict(slot=i,reason=str(exc)))
            continue
        for route in routes(p,g,mode,log):
            row=dict(slot=i,**route)
            log['attempts'].append(row)
            try:
                return attempt(p,g,route,log,raw,request,projection)
            except (Decline,ValueError,AssertionError) as exc:
                row['reason']=str(exc) or 'native validation'
    trace['answer38']=log
    trace['evidence']=ledger24.evidence(p)
    return p


def planned(lock):
    def decorate(read):
        @wraps(read)
        def call(*args,answer=None,**kw):
            if answer is None:
                return read(*args,**kw)
            cfg=answer if type(answer) is dict else dict(slot=answer)
            slot,mode=cfg.get('slot'),cfg.get('rank','byte')
            if (cfg.keys()-{'slot','rank'} or mode not in ('fixed','byte','float')
                or (slot!='restore' and (type(slot)!=int or slot<0))):
                raise ValueError('Expected an arrival index or restore, with fixed, byte or float order')
            if (kw.get('clauses') or kw.get('breath') or any(kw.get(k) is not None
                for k in ('remember','stroke','pince','study','repeat','opening','upper'))):
                raise ValueError('Use an arrival study on its own')
            with lock:
                token=_RESTORE.set(slot=='restore')
                try:
                    p=read(*args,**kw)
                finally:
                    _RESTORE.reset(token)
                return choose(p,slot,mode,kw.get('continuation'),kw.get('projection'))
        return call
    return decorate
