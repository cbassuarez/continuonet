from contextlib import contextmanager, nullcontext
from functools import wraps
from collections import Counter
from . import policy

from types import SimpleNamespace
from . import rejoin as join,pulse,weight as w
check_open=w.can_take.current()

def pair(base):
    if len(base['structure'])<3:return
    s,z=base['structure'][:2]
    if s['event']==z['event'] or not s['beat'] or z['beat'] or s['voicing']!=z['voicing']:return
    tick=round(z['t']*960)
    root=base['bass'][0][0]
    n,d=base['time_signature']
    if tick*d>3840*(3 if d==8 and n>=6 and n%3==0 else 1):return
    if root!=base['bass'][1][0]:return
    grip=sorted(s['voicing'])
    if len(grip)!=3 or {(m-root)%12 for m in grip} not in ({0,3,7},{0,4,7}):return
    if s['role']!='_' or z['role']!='_' or s['must'] or z['must']:return
    table={}
    for n in base['actions']:
        table.setdefault(n['i'],[]).append((round(960*n['on']),round(960*n['end']),n['m'],n['hand'],n['kind']))
    upper=[n for n in table[0] if n[3]=='R']
    if sorted(r[2]for r in upper)!=grip or any(r[4]not in ('place','spread')for r in upper):return
    if any(r[3]=='R'for r in table[1]):return
    one,=[m for m in grip if m%12==root%12]
    third,=[m for m in grip if (m-root)%12 in (3,4)]
    fifth,=[m for m in grip if (m-root)%12==7]
    starts={r[2]:r[0]for r in upper}
    ends={r[2]:r[1]for r in upper}
    scale=base['trajectory'][0]['mpb']/960e6
    seconds=tick*scale
    lift=tick-round(min(.115,max(.065,.18*seconds))/scale)
    if not .20<=seconds<=1.5 or (lift-starts[third])*scale<.15:return
    if min(ends[m]-tick for m in (one,third))*base['trajectory'][1]['mpb']/960e6<.1:return
    return dict(kind='pair-return',bass=root,tick=tick,seconds=seconds,grip=grip,
                defer=[one],arrive=[one,third],events=table,starts=starts,ends=ends,third=third,fifth=fifth,
                lift=lift,support=dict((base['round024'].get('join29')or{}).get('support')or()))


def alone(base):
    main=pair(base)
    if not main:return
    m=main['fifth']
    a,b=main['starts'][m],main['ends'][m]
    tick=main['tick']
    if b>=tick or (b-a)*main['seconds']/tick<.15 or (tick-b)*main['seconds']/tick<.05:return
    stop=round(base['structure'][2]['t']*960)
    duration=min(b-a,stop-tick-round(.05*960e6/base['trajectory'][1]['mpb']))
    if duration!=b-a or duration*base['trajectory'][1]['mpb']/960e6<.15:return
    return dict(main,kind='short',ends={**main['ends'],m:tick+duration},oldEnd=b,
                defer=main['defer']+[m],arrive=main['arrive']+[m])


def arriving(p,i):
    # The second voicing is provisional on entry. Two upper keys must
    # belong to both plans, and the final grip is checked again at the beat.
    from r122 import speak122
    from r083 import intent83
    state=speak122._request.get()
    if not state or not p or i!=0 or not p.kb.cad:return
    e=p.env
    if e.organ or not e.guarded or len(e.sl)<3:return
    s,z=e.sl[:2]
    sig=e.tag.get('time_signature')
    if not sig or not s.beat or z.beat or s.cycle!=z.cycle:return
    if abs(s.beat+s.d-4*sig[0]/sig[1])>1e-6 or abs(s.d-z.t)>1e-6:return
    if s.event==z.event or s.b!=z.b or s.role!='_' or z.role!='_' or s.must or z.must or s.pcs!=z.pcs:return
    if state['keep'] is not None and e.sl[2].event>=state['keep']:return
    if any(len(set(v))!=3 for v in e.path[:2]) or len(set(e.path[0])&set(e.path[1]))!=2:return
    for j,slot in enumerate((s,z)):
        if (j in state['fixed'] or j in p.kb.cad.starts or j in p.kb.cad.land
            or intent83.prior(j) or e.enter[j] or e.carry[j] or e.leave[j] or slot.part
            or e.score[slot.event]['multi'] or getattr(slot,'to_end',False) or getattr(slot,'hemi',0)):
            return
    if getattr(s,'arrival',None) or getattr(s,'approach',None) or e.carry[2]:return
    return s,z


@contextmanager
def occupied(base,plan):
    import substitution15
    solve=substitution15.solve.current()
    fingers={}
    for r in base['fingering']['assignments']:
        if r['track']!=2 or r['tick']>=plan['tick'] or 'transfer'in r:continue
        m=r['pitch']
        if m in plan['arrive']:
            fingers[plan['tick'],plan['ends'][m],m]=r['finger']
        if m not in plan['defer']:
            end=plan['lift'] if m==plan['third'] else r['end']
            fingers[r['tick'],end,m]=r['finger']
    def chosen(notes,tempos,ppq):
        notes=list(notes)
        result=solve(notes,tempos,ppq)
        if not result['passed']:return result
        rows=result['assignments']
        modified=[dict(r,finger=fingers.get((r['tick'],r['end'],r['pitch']),r['finger']))
                if r['track']==2 and 'transfer'not in r else r for r in rows]
        if rows!=modified and substitution15.verify(notes,tempos,ppq,modified):
            return dict(result,assignments=modified)
        return result
    with substitution15.solve.using(chosen),policy.constrain(base):
        yield


def choices(base):
    prior=pulse.choices(base)
    if prior:return prior
    offer=alone(base)
    return [offer]if offer else []


def select(base,plans,kw):
    if plans[0]['kind']=='short':return plans
    ranked=pulse.select(base,plans,kw)
    line=next((p for p in plans if p['kind']=='line'),None)
    if (line and not any(n[3]=='R' for n in line['events'][1])
            and any(r.get('type')=='diminution'for r in base['voicelines'][2:])):
        # After ordinary offers fail, try keeping the later division that
        # shaped this phrase. Never replace an accepted earlier reading.
        ranked=[*ranked,dict(line,kind='remember')]
    return ranked


@contextmanager
def remember(base):
    """Request an exact live candidate at a later slot, before the next solve."""
    from r083 import intent83
    from r084 import contour84
    targets={i:dict(start=round(s['t']*960)) for i,s in enumerate(base['structure'])
             if i>=2 and base['voicelines'][i].get('type')=='diminution'}
    templates=intent83.prepare(SimpleNamespace(targets=targets),base).intents
    division=intent83.division.current()
    matched=set()
    def request(i,items,gate):
        q=templates.get(i)
        if q and not intent83.prior(i):
            offer,j=contour84.division(q,items,gate)
            if j is not None:
                c=items[j]
                if (c['rank']==q['rank'] and tuple(c['keys'])==q['keys']
                        and tuple(c['attack'])==q['nominal']):
                    matched.add(i)
                    return offer,j
        return division(i,items,gate)
    with intent83.division.using(request):
        yield matched


def verify_contacts(a,b,plan):
    """Check all notes, fingers, transfers and signed rows for the short note shift."""
    tick=plan['tick']
    third=plan['third']
    def expected(notes,origin=0):
        transformed=[]
        used=set()
        for n in notes:
            m=n['pitch']
            if n['track']==2 and m in plan['arrive'] and n['tick']==origin+plan['starts'][m]:
                if 'transfer' in n or m in used:return
                old=plan['oldEnd']if m==plan['fifth'] else plan['ends'][m]
                if n['end']!=origin+old:return
                if m==third:transformed.append(dict(n,end=origin+plan['lift']))
                n=dict(n,tick=origin+tick,end=origin+plan['ends'][m])
                used.add(m)
            transformed.append(n)
        if used==set(plan['arrive']):return transformed
    order=lambda rows:sorted(rows,key=lambda r:(r['tick'],r['end'],r['track'],r['pitch']))
    check=expected(a['fingering']['assignments'])
    if not check or order(check)!=order(b['fingering']['assignments']):return False
    contacts=Counter((r['tick'],r['end'],r['pitch'],r['track'])for r in check)
    if contacts!=Counter((round(n['on']*960),round(n['end']*960),n['m'],
                          0 if n['bass'] else 1 if n['hand']=='L' else 2)for n in b['actions']):return False
    before,after=[p['round024'].get('join29') for p in (a,b)]
    if bool(before)!=bool(after):return False
    if before:
        x,y=[j['after']['body']for j in (before,after)]
        signed=expected(x['physical']['rows'],x['starts'][-1])
        if not signed or order(signed)!=order(y['physical']['rows']):return False
    return True


def test(read,args,kw,base,slots,plan):
    if plan['kind']=='remember':
        with remember(base) as matched,pulse.motion.prepare(base,plan):
            new,d,trace=pulse.motion.rehearse(read,args,kw,base,slots,plan)
        if not matched:d['noMatch']=True
        for i in matched:
            for k in ('type','rank','action','keys','steps','nominal','family'):
                if base['voicelines'][i].get(k)!=new['voicelines'][i].get(k):
                    d['figure']=True
        return new,d,trace
    if plan['kind']!='short':return join.test(read,args,kw,base,slots,plan)
    def gate(p,i):
        if not p or i!=0:return
        if sorted(p.env.path[0])!=plan['grip']:return
        if not set((plan['third'],plan['defer'][0]))<=set(p.env.path[1]):return
        return check_open(p,i) or arriving(p,i)
    def enter(p,i,events,candidate,seen):
        if p and i==1 and getattr(p,'pickupWeight',False) and sorted(p.env.path[1])!=plan['grip']:
            return events
        return pulse.proposal(p,i,events,candidate,seen)
    from . import voice
    with w.can_take.using(gate),voice.propose.using(enter),occupied(base,plan):
        new,d,trace=pulse.motion.rehearse(read,args,kw,base,slots,plan)
    # The earlier duration check expects fixed offsets, which cannot describe
    # an entire short fifth moved to the next beat. Apply the full independent
    # forward contact projection above in its place, retaining all other checks.
    if verify_contacts(base,new,plan):
        d={k:v for k,v in d.items()if k not in ('contacts','fingers','signed')}
    else:d['duration']=True
    return new,d,trace
