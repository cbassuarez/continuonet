"""Keep a step of the first draft on a newly reserved third or fifth."""
from contextvars import ContextVar
from contextlib import contextmanager

import keyaudit,legacy06,substitution15
from r024 import ledger24
from hashlib import sha256
from r029 import join29
from r038.answer38 import Decline,need,original,contact,ticks
from r040 import return40
from r044 import back44
from . import fingers45

_source=ContextVar('source45',default=None)

@contextmanager
def capture(enabled):
    record=[]
    token=_source.set(record if enabled else None)
    try:yield record
    finally:_source.reset(token)

def observe(draft):
    record=_source.get()
    if record is not None and not record:record.append(draft)

def offers(source,p,raw):
    options=[]
    for prev in join29.sevenths(p,None):
        i=prev+1
        if 'reserved28' not in p['voicelines'][prev]:continue
        try:g=original(p,i,raw)
        except (ValueError,Decline):continue
        # Project only a literal, contiguous neighbor excursion, on its
        # original guide degree. A held root cannot donate an ornament.
        if g.slot in source.get('round024',{}).get('omit',()):continue
        for rank,part in enumerate(source['voicelines'][i].get('strikes',())):
            for j in range(len(part)-2):
                motif=part[j:j+3]
                try:route=return40.motif(source,g,rank,motif)
                except Decline:continue
                third=(g.s.degrees[3]-g.s.b)%12
                if (route['notes'][1][2]-g.s.b)%12==7-third:continue
                route.update(position=j,count=len(part),octave=route['notes'][0][2]-motif[0][0])
                options.append((g,route))
    return sorted(options,key=lambda x:(abs(x[1]['octave']),abs(x[1]['shift'])/(x[0].z-x[0].t)))

def fit(p,raw,g,route):
    """A cheap local refusal is never sufficient to endorse a path."""
    notes=route['notes']
    role=route['role']
    h=g.moving[role]
    key=(*ticks(h),h['m'])
    rows=p['fingering']['assignments']
    host,=[r for r in rows if contact(r)==(*key,2)]
    need('transfer' not in host,'transferred host')
    other=[r for r in rows if r!=host]
    fixed=list(fingers45.contacts(rows,{key}))
    trial=sorted([contact(r) for r in other]+[(*n,2) for n in notes])
    decoded=(trial,*raw[1:])
    need(keyaudit.scan(*decoded)['passed'],'key reset')
    paths=fingers45.choices(notes,route['rank'],g.s.voicing,g.time,fixed)
    easy=host['finger']
    adj=[easy,easy+route['steps'][1],easy]
    bad=set()
    for a,b,m,f in fixed:
        for j,(x,y,n) in enumerate(notes):
            if a<y and b>x:bad.add((j,f))
    def possible(path):
        if any((j,f) in bad for j,f in enumerate(path)):return None
        part=[dict(host,tick=x,end=y,pitch=m,finger=f)
              for f,(x,y,m) in zip(path,notes,strict=True)]
        proposal=sorted(other+part,key=contact)
        return proposal if substitution15.verify(*decoded,proposal) else None
    for k,path in enumerate(paths):
        result=possible(path)
        if result is not None:
            return result,dict(fingers=path,previous=easy,choice=k,
                          adjacent=bool(min(adj)>0 and max(adj)<=5 and possible(adj)))
    raise Decline('no ordered fingering')

def verify(p,q,g,route,rows,raw):
    import reader,mr09
    from r024.physical.physical24 import analyze
    from r024.voices import voices24
    h=g.moving[route['role']]
    i=g.slot
    changed=route['notes']
    data=reader.verified24(q)
    decoded=keyaudit.decode(data)
    need(raw[1:]==decoded[1:],'clock')
    need(sorted(contact(r) for r in rows)==decoded[0],'another contact')
    old=(*ticks(h),h['m'],2)
    need(set(decoded[0])==set(raw[0])-{old}|{(*v,2) for v in changed},'gesture limits')
    need(changed[0][0]==old[0] and changed[-1][1]==old[1],'host release')
    need(g.time(changed[0][1])-max(g.time(ticks(r)[0]) for r in g.moving.values())>=150*fingers45.UNIT
         and g.time(changed[-1][1])-g.time(changed[-1][0])>=100*fingers45.UNIT,'short anchor')
    need(q['round024']['omit']==p['round024']['omit'],'omission')
    for k in ('structure','seed','instrument','key','cadential','registration','bass','counterpoint'):
        need(q[k]==p[k],k)
    actual=[n for n in q['actions'] if n['i']==i and n['hand']=='R' and n!=g.moving[8-route['role']]]
    need([(*ticks(n),n['m']) for n in actual]==changed,'gesture')
    need([n for n in q['actions'] if n not in actual]==[n for n in p['actions'] if n!=h],'other action')
    line=q['voicelines'][i]
    observed=line.get('heard41')
    rank=route['rank']
    need(observed and observed['steps']==route['steps'] and observed['rank']==rank
         and line['heard20']['voice']==rank and line['heard20']['attacks']==4,'rehearing')
    need(list(line['strikes'][rank])==[(m,x,y) for x,y,m in changed],'voice changed')
    need(not back44.lost(q,{r for r in back44.motions(p) if back44.physical(p,r)}),'lost mark')
    need(substitution15.verify(*decoded,rows) and keyaudit.scan(*decoded)['passed'],'unverified hand')
    join29.complete(q,join29.sevenths(q,None),rows)
    need(mr09.verify(q,decoded)==p['mr09']['joined'],'cadence')
    stats=analyze(q,decoded)['summary']
    need(not stats['missing'] and not stats['unresolved_exact'],'exact motion')
    a,b=voices24.audit(p),voices24.audit(q)
    need(all(a[k]==b[k] for k in ('warnings','unresolved')),'voice attribution')
    need(all(row['voices']==['v'+str(rank)] for n,row in zip(q['actions'],b['rows']) if n in actual),
         'ambiguous contour')

def revision(p,g,route,rows):
    """A local revision of a complete uncommitted plan, before history or hand export."""
    from statistics import StatisticsError
    import assess10
    from r038 import answer38
    from r041 import listen41
    from r022.movement import movement22
    from r022.cadence import policy
    from r024.strokes import strokes24
    try:
        q=answer38.perform(p,g,route['role'],route['notes'])
    except StatisticsError as err:
        raise Decline('no measured step') from err
    q['fingering']['assignments']=rows
    line=q['voicelines'][g.slot]
    line.update(type='turn45',steps=route['steps'])
    current=line.get('heard20')
    need(current and not current.get('masked'),'hidden hand')
    keys=[dict(hand=n['hand'],m=n['m'],a=ticks(n)[0],u=ticks(n)[1])
          for n in q['actions'] if n['i']==g.slot]
    heard=listen41.heard(line,keys,g.s.voicing,g.t,g.z)
    need(heard and heard['rank']==route['rank'],'missed movement')
    line['heard41']=dict(heard,earlier={k:current[k] for k in ('activity','family','voice')})
    current.update(activity=2,family=heard['family'],voice=heard['rank'])
    data=assess10.encode(q)
    checks=strokes24._validate(q,data)
    digest=sha256(data).hexdigest()
    q['mr06'].update(sha256=digest,midi=digest,checks=checks)
    need(legacy06.encode(q)==data,'changed emission')
    trace=q['round024']
    prior=trace['details']['approaches']
    revised=policy.inspect(q,{a['event']:a['degree'] for a in prior})
    need(len(prior)==len(revised),'changed approach count')
    for row,now in zip(prior,revised):
        need(all(row[k]==now[k] for k in ('slot','degree','family')) and not now['faults'],'changed arrival')
        row.update(now)
    trace.update(sha256=digest,changed=True,verified=checks['literal'],
                 movement=movement22.trace(q,model='recent',quantized=False))
    trace['evidence']=ledger24.evidence(q)
    return q

def plan(source,p):
    import reader
    trace=p['round024']
    if (not source or source is p or 'return40' in trace or 'pulse33' in trace
            or len(source['structure'])!=len(p['structure'])):return p
    raw=keyaudit.decode(reader.verified24(p))
    rejected=[]
    attempts=0
    for g,route in offers(source,p,raw):
        try:
            chosen,details=fit(p,raw,g,route)
            attempts+=1
            q=revision(p,g,route,chosen)
            verify(p,q,g,route,chosen,raw)
        except (Decline,ValueError,AssertionError,legacy06.Rejected) as exc:
            rejected.append([g.slot,str(exc)[:100]])
            if attempts==2:break
            continue
        log=q['round024']
        original_trace=source['round024'] if 'round024' in source else source['round022']
        log['turn45']=dict(route,**details,reference=trace['sha256'],draft=original_trace['sha256'],
                           refusals=rejected)
        log['evidence']=ledger24.evidence(q)
        return q
    return p
