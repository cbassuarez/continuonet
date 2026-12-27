"""Recover an earlier player's performed gesture on a newly reserved arrival."""
from contextlib import contextmanager
from contextvars import ContextVar

import cadence9
import keyaudit
import legacy06
import poly10
import substitution15
from r022.cadence import policy
from r028 import ground28
from r029 import join29
from r038.answer38 import Decline,need,original,contact,ticks,UNIT


def motif(base,g,rank,part):
    """The evidence is a line of real, separate presses, not a proposed figure."""
    i=g.slot
    old=base['structure'][i]['voicing'][rank]
    role=next((d for d in (3,5) if g.s.degrees[d]==old%12),None)
    need(role is not None,'held role')
    need(part[0][0]==part[-1][0]==old,'open contour')
    need(all(abs(m-n) in (1,2) and a<b<=x<y
             for (m,a,b),(n,x,y) in zip(part,part[1:])),'separate steps')
    right={(a['m'],*ticks(a)):a['kind'] for a in base['actions'] if a['i']==i and a['hand']=='R'}
    need(all(tuple(row) in right for row in part),'unmatched strikes')
    need(any(right[tuple(row)] not in ('place','spread','resolution') for row in part),'no division')
    h=g.moving[role]
    home=h['m']
    a,b=ticks(h)
    need(b<=g.z and h['through']==h['event'],'outgoing tie')
    path=[home+m-old for m,_,_ in part]
    steps=[0]
    scale=poly10.scale(g.s,home)
    banned=cadence9.excluded(g.s)
    for last,m in zip(path,path[1:]):
        steps.append(steps[-1]+(1 if m>last else -1))
        need(scale.get(steps[-1])==m and m%12 not in banned,'spelling')
        if m==home:continue
        need(m%12 not in g.s.pcs,'chord tone')
        chord=[m if x==home else x for x in g.s.voicing]
        need(chord==sorted(set(chord)) and chord[-1]-chord[0]<=12 and
             max(g.s.b+1,35)<=m<=84,'crossing or reach')
    # Keep the duration and gaps of every internal note. Displace as a unit
    # only as far as needed for the new attack, return and sounding support.
    def ms(n):
        return round(n*UNIT/g.scale)
    joint=max(ticks(n)[0] for n in g.moving.values())
    first=max(g.check+1,joint+ms(150))
    support=min(ticks(n)[1] for n in (g.bass,g.held,g.moving[8-role]))
    final=min(b-ms(100),support-1)
    lo,hi=first-part[0][2],final-part[-1][1]
    need(lo<=hi,'will not fit')
    shift=max(lo,min(0,hi))
    need(abs(shift)*4<=g.z-g.t,'too far from beat')
    notes=[(x+shift if j else a, y+shift if j<len(part)-1 else b, path[j])
           for j,(_,x,y) in enumerate(part)]
    return dict(slot=i,role=role,rank=g.s.voicing.index(home),source_rank=rank,
                original=part,notes=notes,steps=steps,shift=shift)


def proposals(base,p,log):
    raw=keyaudit.decode(legacy06.encode(p))
    candidates=[]
    for j in p['round024']['ground28']['held']:
        i=j+1
        try:
            g=original(p,i,raw)
        except (Decline,ValueError) as exc:
            log.append(dict(slot=i,reason=str(exc)))
            continue
        for rank,part in enumerate(base['voicelines'][i].get('strikes',())):
            if len(part)<3:continue
            try:
                candidates.append((g,motif(base,g,rank,part)))
            except Decline as exc:
                log.append(dict(slot=i,rank=rank,reason=str(exc)))
    return sorted(candidates,key=lambda x:abs(x[1]['shift'])/(x[0].z-x[0].t))


_gesture=ContextVar('gesture40',default=None)


@contextmanager
def invite(g,route):
    token=_gesture.set((g,route))
    try:
        yield
    finally:
        _gesture.reset(token)


def project(r,i,out):
    """Before the native keybed, fingering, hearing and subsequent choices."""
    pair=_gesture.get()
    if pair is None:return out
    g,route=pair
    if (i!=g.slot or r.log[-1]['action']!='base' or r.log[-1].get('simplified')
        or r.log[-2].get('reserved28')!=g.held['m'] or tuple(r.env.path[i])!=tuple(g.s.voicing)):
        return out
    notes,rank=route['notes'],route['rank']
    matches=[j for j,(x,y,m,h,k,v) in enumerate(out) if h=='R' and m==notes[0][2]
             and k in ('place','resolution','spread')]
    if len(matches)!=1:return out
    out=out.copy()
    out.pop(matches[0])
    out.extend((x,y,m,'R','diminution-'+'TAS'[rank],True) for x,y,m in notes)
    r.log[-1].update(action='line',rank=rank,type='return40',steps=route['steps'],
                     family='neighbor' if len(notes)==3 else 'division',
                     keys=tuple(m for x,y,m in notes),onsets=[x for x,y,m in notes])
    r.kb.count['divided']+=1
    return out


def replay(base,p,packet,respond,g,route):
    record=p['round024']['ground28']
    cfg=packet['config']
    req=cfg['round022']
    marks=policy.requests(req.get('landings'))
    boundaries=ground28.written(base,marks)
    marks.update({r['event']:r['degree'] for r in boundaries.values()})
    required={i:boundaries[i] for i in record['held']}
    muted=sorted(set(cfg['rh_options']['omit'])|set(record['suppressed']))
    job=dict(packet,config=dict(cfg,rh_options=dict(cfg['rh_options'],omit=muted),
                               round022=dict(req,landings=marks)))
    with ground28.schedule(base,required),invite(g,route):
        q=ground28.handle(job,respond)
    row=q['voicelines'][g.slot]
    need(row.get('type')=='return40','withdrawn')
    need(list(row['strikes'][route['rank']])==[(m,x,y) for x,y,m in route['notes']],'changed gesture')
    ground28.prove(base,q,record['start'],muted,extension=record.get('continued39'))
    ground28.prove(p,q,g.t,muted)
    return q


def hand(p,q,g,route,raw):
    """Only the divided principal gets new fingers at the arrival."""
    import fingers15
    old={contact(r):r for r in p['fingering']['assignments']}
    new={contact(r):r for r in q['fingering']['assignments']}
    notes=route['notes']
    host=g.moving[route['role']]
    before=old[(*ticks(host),host['m'],2)]
    need('transfer' not in before,'host substitution')
    parts=[new.get((*v,2)) for v in notes]
    need(all(r and 'transfer' not in r for r in parts),'lost or substituted press')
    support=g.moving[8-route['role']]
    key=(*ticks(support),support['m'],2)
    need(key in new,'other voice moved')
    new[key].clear()
    new[key].update(old[key])
    # A scalar turn has one finger for each step, in pitch order. Give the
    # existing finger priority, trying another only for a still unplayed host.
    original_finger=before['finger']
    for start in sorted(fingers15.FINGERS,key=lambda f:abs(f-original_finger)):
        path=[start+s for s in route['steps']]
        if any(f not in fingers15.FINGERS for f in path):continue
        for n,f in zip(parts,path,strict=True):
            n['finger']=f
        if substitution15.verify(*raw,q['fingering']['assignments']):
            return dict(previous=original_finger,fingers=path)
    raise Decline('no adjacent fingers')


def finish(p,q,g,route):
    from r024.physical.physical24 import analyze
    from r024.voices import voices24
    old=p['round024']
    trace=q['round022']
    need(p['structure']==q['structure'] and p['counterpoint']==q['counterpoint'],'changed score')
    need(q['cadential']==p['cadential'],'changed cadence')
    other=g.moving[8-route['role']]
    notes=route['notes']
    seq=[a for a in q['actions'] if a['i']==g.slot and a['hand']=='R']
    need(other in seq,'support')
    seq.remove(other)
    need([(*ticks(n),n['m']) for n in seq]==notes,'changed contacts')
    # Future hearings can move attacks and lifts slightly, but must keep the
    # actual pitch, source and order of every subsequent note in this hand.
    def future(x):
        return [a for a in x['actions'] if a['i']>g.slot and a['hand']=='R']
    prior,now=future(p),future(q)
    need(len(prior)==len(now),'later count')
    raw=keyaudit.decode(legacy06.encode(q))
    when=keyaudit.clock(raw[1])
    delta=[]
    for a,b in zip(prior,now):
        need(dict(a,on=b['on'],end=b['end'])==b,'later line')
        delta.extend(abs(when(x)-when(y)) for x,y in zip(ticks(a),ticks(b)))
    drift=max(delta,default=0)
    need(drift<=90*UNIT,'later timing')
    fingering=hand(p,q,g,route,raw)
    need(keyaudit.scan(*raw)['passed'],'keyboard')
    stat=analyze(q,raw)['summary']
    need(not stat['missing'] and not stat['unresolved_exact'],'physical motion')
    required=join29.sevenths(p,None)
    before=old['details']['approaches']
    after=trace['details']['approaches']
    identity=lambda rows:[(r['slot'],r['degree'],r['family']) for r in rows]
    need(identity(before)==identity(after),'different arrival')
    for x,y in zip(before,after):
        if 'clause' in x:y['clause']=x['clause']
    join29.complete(q,required,q['fingering']['assignments'])
    a,b=voices24.audit(p),voices24.audit(q)
    need(all(a[k]==b[k] for k in ('warnings','unresolved')),'voice attribution')
    voice='v'+str(route['rank'])
    need(all(row['voices']==[voice] for n,row in zip(q['actions'],b['rows']) if n in seq),'ambiguous gesture')
    heard=q['voicelines'][g.slot]['heard20']
    need(heard.get('activity') and heard['attacks']==len(notes)+1,'missing hearing')
    trace.update(ground28=old['ground28'],changed=True)
    if 'coverage24' in old:trace['coverage24']=old['coverage24']
    return dict(**route,**fingering,later_ms=round(drift/UNIT,3),retimed=sum(x!=y for x,y in zip(prior,now)))


def plan(base,ordinary,packet,respond):
    """A declined replay must leave both the corrected score and its evidence alone."""
    from r036 import prepare36
    from r038 import answer38
    original_trace=ordinary['round022']
    record=original_trace.get('ground28',{})
    if (not record.get('selected') or prepare36._stream.get() or
        answer38._RESTORE.get() is not None or 'hand28' in original_trace):
        return ordinary
    omit=sorted(set(packet['config']['rh_options']['omit'])|set(record['suppressed']))
    p=dict(ordinary,round024=dict(original_trace,omit=omit))
    try:
        join29.complete(p,join29.sevenths(p,None),p['fingering']['assignments'])
        offers=proposals(base,p,[])
    except (ValueError,AssertionError,legacy06.Rejected):
        return ordinary
    refusals=[]
    for g,route in offers[:2]:
        try:
            q=replay(base,p,packet,respond,g,route)
            result=finish(p,q,g,route)
        except (Decline,ValueError,AssertionError,legacy06.Rejected) as exc:
            refusals.append(dict(slot=g.slot,role=route['role'],reason=str(exc.args[0])[:100]
                                if exc.args else 'native validation'))
            continue
        q['round022']['return40']=dict(reference=original_trace['sha256'],route=result,refusals=refusals)
        return q
    return ordinary
