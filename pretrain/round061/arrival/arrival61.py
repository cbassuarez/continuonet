"""Give a named seventh its shortest complete support before committing a whole take."""
from copy import deepcopy
from hashlib import sha256

import acord14,assess10,choice20,history,keyaudit,legacy06,mr09,poly10,substitution15
from r022.cadence import policy
from r022.movement import movement22
from r024 import ledger24
from r024.strokes import strokes24
from r024.voices import voices24
from r029 import join29
from r042 import memory42
from r043 import rehearse43
from r044 import back44
from r054.support54 import tick,MS,SAVED
from r055 import guard55

need=join29.require
MIN=80*MS
def eligible(p):
    tr=p['round024']
    return (tr['mode']=='cadence' and not tr.get('clauses') and not tr.get('remembered',{}).get('request')
            and tr.get('memory42',{}).get('status')!='accepted' and
            not tr.keys() & {'join29','support54','arrival61','answer38','measured30','pince','strokes24',
                              'opening25','bar25','pulse33','echo25','phrasing','performance54'} and
            p['history']=='played')

def proposals(p,i,time):
    """Check every attack or lift where the complete grip could start."""
    s,b=p['structure'][i:i+2]
    if (s['event']!=i or s['part'] or b['part'] or b['event']!=i+1 or
        set(s['degrees'])!={7,6,3} or set(b['degrees'])!={8,5,3} or
        (s['b']-b['b'])!=1 or i in p['round024']['omit'] or
        p['voicelines'][i].keys() & {'heard41','handoff','fork','early15','earlier15','masked'}):return
    before,after=guard55.coverage(p,i)
    if before>=MIN or after<MIN:return
    a,z=tick(s['t']),tick(b['t'])
    win=[r for r in p['fingering']['assignments'] if r['tick']<z and r['end']>a]
    crossing=[r for r in win if r['track']==2 and r['tick']<z<r['end'] and r['pitch'] in s['voicing']
              and r['pitch']%12==b['b']%12]
    if len(crossing)!=1:return
    held=crossing[0]
    step=p['trajectory'][i]['mpb']
    size=(MIN+step-1)//step
    keys={(0,s['b'])}|{(2,m) for m in s['voicing']}
    pos=sorted({a}|{r[f] for r in win for f in ('tick','end') if a<=r[f]<z})
    seen=set()
    for start in pos:
        stop=start+size
        if start<held['tick'] or stop>=z or time(stop)-time(start)<MIN:continue
        active=[r for r in win if r['tick']<stop and r['end']>start]
        if any(r['track']==2 and r['pitch'] not in s['voicing'] for r in active):continue
        if any(r['track']==2 and r['tick']>start for r in active):continue
        changed=[]
        for h,m in sorted(keys):
            note=max((r for r in win if (r['track'],r['pitch'])==(h,m) and r['tick']<=start),
                     key=lambda r:r['tick'],default=None)
            if note is None:break
            if note['end']>=stop:continue
            if note is held or note['tick']<a or 'transfer' in note:break
            length=time(stop)-time(note['end'])
            if h==0:
                if any(r['track']==1 for r in win) or not (note['tick']==a and
                    length<=.6*(time(z)-time(a)) and time(z)-time(stop)>=100*MS):break
            elif length>350*MS or time(note['end'])-time(note['tick'])<30*MS:break
            changed.append((note['tick'],m,h,note['end'],stop))
        else:
            if not 0<len(changed)<=2 or tuple(changed) in seen:continue
            if len(changed)>1 and any(q[2]==0 for q in changed):continue
            seen.add(tuple(changed))
            yield changed

def hearing(q,i,notes,changes):
    """Observe the committed durations without replacing the generator's intent."""
    s=q['structure'][i];line=q['voicelines'][i]
    a,z=tick(s['t']),tick(s['t']+s['d'])
    old=q['trajectory'][i];span=z-a
    seconds=lambda x:x*old['mpb']/(960*1e6)
    actual=[(m,t,u) for t,u,m,h in notes if h==2 and t<z and u>a]
    attacks=[(m,seconds(t-a),seconds(u-a)) for m,t,u in actual if t>=a]
    d=seconds(span)
    intervals=[(m,l,min(d,r)-l) for m,l,r in attacks]
    y,k,g=choice20.detected(attacks,s['pcs'],s['b'],d)
    chains=list(acord14._chains(intervals,set()))
    home=attacks[chains[0][0]][0] if chains else g['keys'][0] if g else s['voicing'][-1]
    if chains:y,k=2,1
    rank=min(range(3),key=lambda r:(abs(s['voicing'][r]-home),-r))
    beats=[[attacks[l][1]-attacks[j][1] for j,l in zip(c,c[1:])] for c in chains]
    heard=line['heard20']
    need((y,k,rank,len(attacks))==tuple(heard.get(key) for key in ('activity','family','voice','attacks')),
         'changed heard action')
    need([[round(v,8) for v in row] for row in beats]==[[round(v,8) for v in row] for row in heard['beats']],
         'changed shake')
    patch={(t,m):u for t,m,h,b,u in changes if h==2}
    for field in ('voices','strikes'):
        line[field]=[[(m,t,patch.get((t,m),u)) for m,t,u in voice] for voice in line[field]]
    need(line['voices']==poly10.read(actual,s['voicing'],a,z),'changed attribution')
    for _,m,h,old_end,new_end in changes:
        if h!=2:continue
        for item in line.get('supports',()):
            if item['pitch']==m and item['after']==old_end:item['after']=new_end
    old_values={k:old[k] for k in SAVED}
    obs=sorted([(m,t,u) for m,t,u in actual if t>=a],key=lambda n:n[1])
    obs=[(m,t,u) for m,t,u in actual if t<a]+obs
    def observe(data):
        tag,v,feedback=history.observe([[m-s['b'],(t-a)/span,min(1.,(u-a)/span),int(t<a)] for m,t,u in data])
        return dict(observed=tag,v=v.tolist(),feedback=feedback.tolist())
    undo={(t,m):b for t,m,h,b,u in changes if h==2}
    need(observe([(m,t,undo.get((t,m),u)) for m,t,u in obs])==old_values,'source feedback')
    old.update(observe(obs))
    return old_values

def attempt(p,source,required,i,changes):
    import reader
    q=deepcopy(p)
    tr=q['round024']
    rows=q['fingering']['assignments']
    for t,m,h,b,u in changes:
        n,=[r for r in q['actions'] if r['m']==m and tick(r['on'])==t]
        assignment,=[r for r in rows if (r['track'],r['tick'],r['pitch'])==(h,t,m)]
        need(n['i']==i==n['through'] and tick(n['end'])==assignment['end']==b and u>b and
             'transfer' not in assignment and (h==2 and n['kind'] in ('resolution','division','place','strand','spread') or
             h==2 and n['kind'].startswith('diminution-') or h==0 and n['kind']=='bass'),'protected note')
        n['end']=u/960
        assignment['end']=u
    q['events']=strokes24._event_rows(q)
    raw=assess10.encode(q)
    decoded=keyaudit.decode(raw)
    need(decoded[1:]==source[1:] and keyaudit.scan(*decoded)['passed'],'clock or reset')
    need(sorted((r['tick'],r['end'],r['pitch'],r['track']) for r in rows)==decoded[0] and
         substitution15.verify(*decoded,rows),'fingers')
    need(min(guard55.coverage(q,i))>=MIN,'incomplete support')
    old=hearing(q,i,decoded[0],changes) if any(x[2]==2 for x in changes) else None
    need(memory42.observations(p,source)==memory42.observations(q,decoded),'history')
    need(not back44.lost(q,{m for m in back44.motions(p) if back44.physical(p,m)}),'motion')
    join29.complete(q,required,rows)
    need(mr09.verify(q,decoded)==p['mr09']['joined'],'cadential obligations')
    checks=strokes24._validate(q,raw)
    prior,current=voices24.audit(p),voices24.audit(q)
    for key in ('warnings','unresolved'):need(prior[key]==current[key],'voice issues')
    for x,y in zip(prior['rows'],current['rows'],strict=True):
        need(all(x[k]==y[k] for k in ('voices','roles','status')),'voice change')
    digest=sha256(raw).hexdigest()
    q['mr06'].update(sha256=digest,midi=digest,checks=checks)
    need(legacy06.encode(q)==raw,'emission')
    prior=tr['details']['approaches']
    updated=policy.inspect(q,{r['event']:r['degree'] for r in prior})
    for prev,nextrow in zip(prior,updated,strict=True):
        need(not nextrow['faults'] and all(prev[k]==nextrow[k] for k in ('slot','family','degree')),'join')
        prev.update(nextrow)
    guard55.support(p,q,None)
    tr['arrival61']=dict(slot=i,changes=changes,prior_observation=old,source=tr['sha256'],
                         before=guard55.coverage(p,i),after=guard55.coverage(q,i))
    tr.update(sha256=digest,changed=True,verified=checks['literal'],movement=movement22.trace(q,model='recent',quantized=False))
    tr['evidence']=ledger24.evidence(q)
    need(reader.verified24(q)==raw,'ledger')
    physical=reader.performance(q)['summary']['physical']
    need(not physical['missing'] and not physical['unresolved_exact'],'missing obligations')
    return q

def apply(p):
    """Uncommitted whole-score use only. A declined proposal returns the original object."""
    import reader
    if not rehearse43.fresh() or not eligible(p):return p
    required=join29.sevenths(p,None)
    if not required:return p
    source=keyaudit.decode(reader.verified24(p))
    clock=keyaudit.clock(source[1])
    need(substitution15.verify(*source,p['fingering']['assignments']),'invalid source hand')
    try:join29.complete(p,required,p['fingering']['assignments'])
    except ValueError:return p
    for i in required:
        choices=sorted(proposals(p,i,clock),key=lambda plan:(len(plan),sum(u-b for _,_,_,b,u in plan)))
        for plan in choices[:4]:
            try:return attempt(p,source,required,i,plan)
            except (ValueError,AssertionError,legacy06.Rejected):continue
    return p
