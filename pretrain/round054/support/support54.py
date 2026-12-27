"""Restore simultaneous written 763 support in a still-uncommitted reading."""
from copy import deepcopy
from hashlib import sha256

import assess10
import history
import keyaudit
import legacy06
import meter12
import mr09
import substitution15
from r022.cadence import policy
from r022.movement import movement22
from r024 import ledger24
from r024.strokes import strokes24
from r024.strokes.normalize24 import _hearing
from r024.voices import voices24
from r029 import join29
from r042 import memory42
from r044 import back44

PPQ = 960
MS = 960000
need = join29.require
SAVED = ('observed', 'v', 'feedback')


def tick(q):
    return round(q*PPQ)


def windows(rows,s):
    """Only a literal simultaneous grip, with the written bass held."""
    a,z=tick(s['t']),tick(s['t']+s['d'])
    active=[n for n in rows if n['tick']<z and n['end']>a]
    edge=sorted({a,z}|{n[k] for n in active for k in ('tick','end') if a<n[k]<z})
    result=[]
    for x,y in zip(edge,edge[1:]):
        down=[(n['track'],n['pitch']) for n in active if n['tick']<=x<n['end']]
        if (0,s['b']) in down and sorted(m for h,m in down if h==2)==list(s['voicing']):
            if result and result[-1][1]==x:
                result[-1][1]=y
            else:
                result.append([x,y])
    return result


def candidates(p,required):
    rows=p['fingering']['assignments']
    for i in required:
        s,b=p['structure'][i:i+2]
        if (set(s['degrees'])!={7,6,3} or set(b['degrees'])!={8,5,3} or
                s['part'] or b['part'] or s['event']!=i or i in p['round024']['omit'] or
                tuple(p['bass'][i][1:3])!=(s['t'],s['d']) or windows(rows,s)):
            continue
        line=p['voicelines'][i]
        if line.get('prior') or line.get('masked') or 'heard41' in line:
            continue
        a,z=tick(s['t']),tick(s['t']+s['d'])
        probe=a+(z-a)//5
        for support in line.get('supports',()):
            rank,m=support['rank'],support['pitch']
            if (s['voicing'][rank]!=m or line.get('rank')==rank or m%12==s['degrees'][7]
                    or any(j==i and r==rank for _,j,_,_,r in p['counterpoint']['required_motion'])):
                continue
            acts=[n for n in p['actions'] if n['hand']=='R' and n['m']==m and
                  tick(n['on'])<z and tick(n['end'])>a]
            if len(acts)!=1:continue
            n=acts[0]
            x,y=tick(n['on']),tick(n['end'])
            if (n['kind'] not in ('division','place') or n['i']!=i or n['through']!=i or
                    x<=probe or y>z or support['after']!=y):
                continue
            if not all(line[k][rank]==[(m,x,y)] for k in ('voices','strikes')):continue
            assigned=[r for r in rows if (r['track'],r['tick'],r['end'],r['pitch'])==(2,x,y,m)]
            if len(assigned)!=1 or 'transfer' in assigned[0]:continue
            yield i,rank,n,assigned[0],probe


def rebuild(p,q,i,rank,old,new,notes):
    """Allow one stationary strike to change time, never a melodic attack."""
    line=q['voicelines'][i]
    initial=p['voicelines'][i]
    need(not initial.get('heard20',{}).get('beats'),'timed alternating figure')
    prior=_hearing(q,i,notes)
    need(not prior['through'] and not prior['adjacent_beats'],'changed other window')
    for k in ('voices','strikes'):
        expected=deepcopy(initial[k])
        m,x,y=expected[rank][0]
        need(x==old,'support onset')
        expected[rank]=[(m,new,y)]
        need(line[k]==expected,'voice reassignment')
    # _hearing is designed for stationary strokes. All other ranks must have
    # retained their exact strike sequences. Only they can supply heard13.
    if 'heard13' in line:
        need(all(e['rank']!=rank for e in initial['heard13']),'moving support')
        line['heard13']=deepcopy(initial['heard13'])
    for k in ('heard20','late_attack'):
        need(line.get(k)==initial.get(k),'changed activity')
    # Check the heard chains explicitly, including an alternating line that
    # could have appeared when a delayed support moved to an earlier pulse.
    import acord14
    s=q['structure'][i]
    a,z=tick(s['t']),tick(s['t']+s['d'])
    unit=q['trajectory'][i]['mpb']/(PPQ*1e6)
    fresh=[(m,(t-a)*unit,(min(u,z)-t)*unit) for t,u,m,h in notes if h==2 and a<=t<z]
    need(not list(acord14._chains(fresh,set())),'new alternating figure')
    need(q['history']=='played','nonphysical history')
    def observation(rows):
        attacks=[[r['pitch']-s['b'],(r['tick']-a)/(z-a),min(1.,(r['end']-a)/(z-a)),
                  int(r['tick']<a)] for r in rows if r['track']==2 and r['tick']<z and r['end']>a]
        tag,features,state=history.observe(attacks)
        return dict(observed=tag,v=features.tolist(),feedback=state.tolist())
    saved={k:initial_value for k,initial_value in p['trajectory'][i].items() if k in SAVED}
    need(saved==observation(p['fingering']['assignments']),'source observation')
    q['trajectory'][i].update(observation(q['fingering']['assignments']))
    return saved


def attempt(p,source,required,site,on):
    import reader
    i,rank,n,assignment,probe=site
    x=assignment['tick']
    s=p['structure'][i]
    rows=p['fingering']['assignments']
    need(tick(s['t'])<=on<=probe<x,'outside approach')
    q=deepcopy(p)
    q['actions'][p['actions'].index(n)]['on']=on/PPQ
    q['actions'].sort(key=lambda r:r['on'])
    q['events']=strokes24._event_rows(q)
    revised=q['fingering']['assignments']
    revised[rows.index(assignment)]['tick']=on
    revised.sort(key=lambda r:r['tick'])
    clock=keyaudit.clock(source[1])
    spans=windows(revised,s)
    need(any(a<=probe<b and clock(b)-clock(a)>=150*MS for a,b in spans),'support too short')
    data=assess10.encode(q)
    raw=keyaudit.decode(data)
    need(raw[1:]==source[1:] and keyaudit.scan(*raw)['passed'],'clock or key collision')
    need(substitution15.verify(*raw,revised),'continuous fingering')
    need(sorted((r['tick'],r['end'],r['pitch'],r['track']) for r in revised)==raw[0],'wrong contact')
    saved=rebuild(p,q,i,rank,x,on,raw[0])
    need(memory42.observations(p,source)==memory42.observations(q,raw),'changed recurrent history')
    motion={r for r in back44.motions(p) if back44.physical(p,r)}
    need(not back44.lost(q,motion),'lost directed motion')
    join29.complete(q,required,revised)
    need(mr09.verify(q,raw)==p['mr09']['joined'],'cadence changes')
    checks=strokes24._validate(q,data)
    a,b=voices24.audit(p),voices24.audit(q)
    need(all(a[k]==b[k] for k in ('warnings','unresolved')),'changed voice audit')
    def tags(piece,report,when):
        tag={}
        for note,row in zip(piece['actions'],report['rows'],strict=True):
            m,t=note['m'],tick(note['on'])
            if m==n['m'] and t==when and note['hand']=='R':
                need(row['voices']==['v'+str(rank)] and row['status']=='assigned','ambiguous support')
                t=x
            tag[(note['hand'],t,m)]=(row['voices'],row['roles'],row['status'])
        return tag
    need(tags(p,a,x)==tags(q,b,on),'changed attribution')
    digest=sha256(data).hexdigest()
    q['mr06'].update(sha256=digest,midi=digest,checks=checks)
    need(legacy06.encode(q)==data,'changed emission')
    trace=q['round024']
    prior=trace['details']['approaches']
    updated=policy.inspect(q,{r['event']:r['degree'] for r in prior})
    for old,row in zip(prior,updated,strict=True):
        need(not row['faults'] and all(old[k]==row[k] for k in ('slot','family','degree')),'written join')
        old.update(row)
    trace['support54']=dict(slot=i,pitch=n['m'],rank=rank,finger=assignment['finger'],before=x,after=on,
        end=assignment['end'],reference=trace['sha256'],prior_observation=saved,windows=spans)
    trace.update(sha256=digest,changed=True,verified=checks['literal'],
                 movement=movement22.trace(q,model='recent',quantized=False))
    trace['evidence']=ledger24.evidence(q)
    need(reader.verified24(q)==data,'ledger')
    doc=reader.performance(q)
    ph=doc['summary']['physical']
    need(not ph['missing'] and not ph['unresolved_exact'],'physical obligations')
    return q


def apply(p):
    """Before hand export, advance one named stationary support on a pulse."""
    import reader
    t=p['round024']
    if (t.get('mode')!='cadence' or t.get('clauses') or t.get('remembered',{}).get('request') or
        t.get('memory42',{}).get('status')=='accepted' or
        any(k in t for k in ('join29','support54','answer38','measured30','pince','strokes24',
                          'opening25','bar25','pulse33','echo25','phrasing'))):
        return p
    required=join29.sevenths(p,None)
    if not required:return p
    site=next(candidates(p,required),None)
    if site is None:return p
    i,rank,n,row,probe=site
    source=keyaudit.decode(reader.verified24(p))
    a=tick(p['structure'][i]['t'])
    half=max(1,tick(meter12.pulse(p['meter'])/2))
    choices=(a+(probe-a)//half*half,probe)
    for on in dict.fromkeys(choices):
        try:return attempt(p,source,required,site,on)
        except (ValueError,AssertionError,legacy06.Rejected):continue
    return p
