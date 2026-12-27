"""Complete a Phrygian sixth without obscuring the bass in the right hand.
All alternatives run before a single take is returned. The caller owns the
original cadence search, its fixed clock, the public reading and the ledger.
"""
from contextvars import ContextVar
from types import SimpleNamespace
from hashlib import sha256

_ACTIVE=ContextVar('sixth80',default=None)

def need(ok,message):
    if not ok:raise ValueError(message)

def approach(a,b):
    """Use the spelling, literal figures and the recognized local function together."""
    if (a.role!='6' or b.role not in ('_','53') or getattr(a,'phrygian',None)!=b.b%12
        or a.part or a.b-b.b!=1 or a.degrees.get(6)!=(b.b-2)%12 or
        set(a.degrees)!={1,3,6} or a.b%12 in a.must or b.part
        or (a.degrees[3]-a.b)%12 not in (3,4)
        or (b.degrees.get(3,b.b)-b.b)%12 not in (3,4)):return False
    names='CDEFGAB'
    return (names.index(a.bass[0])-names.index(b.bass[0]))%7==1

def places(p,marked):
    """Hear the actual octave, including any held or intervening key."""
    targets={}
    for r in p['cadential'].get('cadences',()):
        if r['kind']!='phrygian':continue
        i=r['approach']
        s,t=p['structure'][i:i+2]
        if marked.get(t['event'])=='pass':continue
        if not approach(SimpleNamespace(**s,phrygian=t['b']%12),SimpleNamespace(**t)):continue
        x,y=round(960*s['t']),round(960*t['t'])
        hits=[q['pitch'] for q in p['fingering']['assignments']
              if q['track']==2 and q['tick']<y and q['end']>x and q['pitch']%12==s['b']%12]
        if hits:targets[i]=dict(slot=i,start=x,join=y,low=s['b'],hits=hits)
    return targets

def choose(r,i,protect,rank,binding=None):
    import cadence9
    e=r.env
    a,b=e.sl[i:i+2]
    u,v=e.path[i:i+2]
    layers,edges,_=e.graph
    need(v in layers[i+1],'unlisted destination')
    right=layers[i+1].index(v)
    original=cadence9.motions(a,b,u,v)
    def score(g):
        need(i==0 or e.path[i-1]in layers[i-1],'unlisted lead')
        mass=edges[i][layers[i].index(g),right]
        if i:mass*=edges[i-1][layers[i-1].index(e.path[i-1]),layers[i].index(g)]
        return (int(g!=u),-len(set(g)&set(u)),sum(abs(x-y)for x,y in zip(g,u)),-mass,g)
    import sixth19
    if rank==1:
        # The existing sixth vocabulary can let two lines meet on a key.
        # A shared unison is played and audited as one physical key.
        use=[g for g in sixth19.unisons(a,()) if min(g)>a.b+12*int(a.event in e.extra)]
        order=lambda g:(-len(set(g)&set(u)),sum(abs(x-y)for x,y in zip(g,u)),g)
    else:
        use=layers[i];order=score
    legal=[]
    for g in sorted(use,key=order):
        if any(m%12==a.b%12 for m in g):continue
        if binding is not None and g[binding[0]]!=binding[1]:continue
        steps=cadence9.motions(a,b,g,v)
        if not steps or not set(original)<=set(steps):continue
        trial=e.path[:i]+[g]+e.path[i+1:]
        enter,leave,carry,cp=protect(e.sl,trial)
        if cp['parallels'] or cp['unprepared'] or any(z[-1] is None for z in cp['required_motion']):continue
        if not enter[i]<=e.enter[i] or carry[i]!=e.carry[i] or (i and leave[i-1]!=e.leave[i-1]):continue
        # protect() computes structural commitments. An ornament from the
        # previous event can independently require this exact voice to arrive.
        bound=e.enter[i]-enter[i]
        if any(m in bound and g[j]!=m for j,m in enumerate(u)) or not bound<=set(g):continue
        enter[i].update(bound)
        legal.append((g,enter,leave,carry))
    need(bool(legal),'no free inversion')
    g,enter,leave,carry=legal[0]
    e.path[i]=g
    for j in range(i,i+2):
        e.enter[j],e.leave[j],e.carry[j]=enter[j],leave[j],carry[j]
    return dict(earlier=u,now=g,choices=len(legal))

def revoice(r,i,protect):
    state=_ACTIVE.get()
    if state is None or i not in state.targets:return
    s=r.env.sl[i]
    need(s.b==state.targets[i]['low'],'changed target')
    s.depart80=True
    if state.rank!=2:state.log[i]=choose(r,i,protect,state.rank)

def return_note(r,i,voice,f,notes,kind,timing):
    """Consider a return before binding a pickup to a still future attack."""
    state=_ACTIVE.get()
    if state is None or state.rank!=2 or i+1 not in state.targets or kind!='line':return
    s=r.env.sl[i+1];steps=f['steps']
    if (len(notes)!=3 or notes[-1]%12!=s.b%12 or abs(notes[0]-notes[1]) not in (1,2)
           or notes[0]!=r.env.path[i][voice] or steps[0]!=0 or abs(steps[1])!=1):return
    import play,ornament11
    goal=notes[0]
    info=choose(r,i+1,play.protect,1,(voice,goal))
    info.update(redirect=[notes[-1],goal],voice=voice)
    state.log[i+1]=info
    steps=tuple(steps[:-1])+(0,)
    return (dict(f,steps=steps,family='neighbor'),tuple(notes[:-1])+(goal,),
            ornament11.family(steps),dict(timing,steps=list(steps)))

def settled(i):
    s=_ACTIVE.get()
    return s is not None and s.rank in (1,2) and i-1 in s.targets

def lift(i,n,order):
    """Keep the prior end. The normal solver still protects ties and substitutions."""
    s=_ACTIVE.get()
    if s is None or (i not in s.targets and not (s.rank==2 and i+1 in s.targets)):return order
    return s.up.get((n['a'],n['m']),order)

def rehearsal(targets,base,rank):
    notes=base['fingering']['assignments']
    cut=min(t['start']for t in targets.values())
    return SimpleNamespace(targets=targets,rank=rank,log={},
        up={(n['tick'],n['pitch']):n['end']for n in notes if n['track']==2 and n['tick']<cut and (cut<n['end'] or rank==2)},
        bass={(n['tick'],n['pitch']):n['end']for n in notes if n['track']==0})

def joint(notes,s,t):
    """Longest continuous support of 3, 6 and the actual bass together, in ticks."""
    x,y=round(960*s['t']),round(960*t['t'])
    active=[q for q in notes if q[0]<y and q[1]>x]
    points=sorted({x,y}|{n for l,u,m,h in active for n in (l,u)if x<n<y})
    wanted={s['degrees'][3],s['degrees'][6]}
    span=best=0
    for l,r in zip(points,points[1:]):
        now=[(m,h) for a,u,m,h in active if a<=l<u]
        if (s['b'],0)in now and wanted<={m%12 for m,h in now if h==2}:
            span+=r-l;best=max(best,span)
        else:span=0
    return best

def verify(base,candidate,targets,marked,rank):
    import substitution15,keyaudit,legacy06
    from r024.fixed24 import constrain
    from r022.cadence import policy
    before=keyaudit.decode(legacy06.encode(base))
    after=keyaudit.decode(legacy06.encode(candidate))
    need(not places(candidate,marked),'departing pitch')
    cut=min(t['start']for t in targets.values())
    if rank==2:
        j=min(targets)-1
        original,final=(p['voicelines'][j] for p in (base,candidate))
        need(all(n['action']=='bind'for n in (original,final))and original['rank']==final['rank']
            and final['keys'][:-1]==original['keys'][:-1]and final['onsets']==original['onsets'],'different lead')
    need(before[1:]==after[1:],'clock')
    for k in ('seed','key','expanded','bass','registration','meter','instrument'):
        need(base[k]==candidate[k],k)
    def prefix(raw):return [r for r in raw[0]if r[0]<cut or r[3]!=2]
    need([r for r in before[0] if r[3]!=2]==[r for r in after[0] if r[3]!=2],'bass hand')
    need(prefix(before)==prefix(after),'prefix')
    for i,(s,t)in enumerate(zip(base['structure'],candidate['structure'],strict=True)):
        need(s==t or (i in targets and dict(s,voicing=t['voicing'])==t),'other grip')
    for i,r in targets.items():
        t=r['join'];root=(r['low']-1)%12
        s,d=candidate['structure'][i:i+2]
        span=r['join']-r['start']
        limit=round(min(.20*span,80*960000/base['trajectory'][s['event']]['mpb']))
        old=joint(before[0],s,d);new=joint(after[0],s,d)
        need(new>=min(limit,old),'thinner preparation')
        r.update(jointTicks=[old,new])
        mark=t+round(960*d['d'])//5
        third=d['degrees'][3]
        def clear(ns):return any(u<=mark<v and h==2 and n%12==third for u,v,n,h in ns)
        need(not clear(before[0]) or clear(after[0]),'late third')
        need(any(n%12==(root-2)%12 and h==2 and y==t and
                 any(h2==2 and a==t and m==n+2 for a,u,m,h2 in after[0])
                 for x,y,n,h in after[0]),'upper step')
    need(base['counterpoint']['required_motion']==candidate['counterpoint']['required_motion'],'counterpoint')
    reports=policy.inspect(candidate,marked)
    need(not any(q['faults'] for q in reports),'cadence')
    state=constrain(base,candidate,after,cut)
    need(state and substitution15.verify(*after,state['assignments']),'fixed fingers')
    def pinned(rows):
        return {(n['tick'],n['track'],n['pitch']):n for n in rows if n['track']!=2 or n['tick']<cut}
    need(pinned(base['fingering']['assignments'])==pinned(state['assignments']),'changed earlier fingers')
    candidate['fingering']=state
    return reports

def retry(base,job,respond,marked,record):
    """Prefer an unchanged reading. Otherwise reconsider the smallest possible grip."""
    import legacy06
    from r022.cadence import worker
    from r043 import rehearse43
    targets=places(base,marked)
    if not targets:return base
    reasons=[]
    info=record['sixth80']=dict(targets=list(targets.values()),declines=reasons)
    for rank in range(3):
        if rank==2 and (not rehearse43.fresh() or len(targets)!=1 or not min(targets)):continue
        state=rehearsal(targets,base,rank)
        additional=[]
        try:
            token=_ACTIVE.set(state)
            try:
                with worker._install('learned',marked,additional,base,bass=state.bass):
                    other=respond(job)
            finally:_ACTIVE.reset(token)
            need(state.log.keys()==targets.keys(),'missing attempt')
            reports=verify(base,other,targets,marked,rank)
        except (ValueError,legacy06.Rejected,AssertionError)as exc:
            reasons.append(str(exc)[:180])
            continue
        stamp=sha256(legacy06.encode(other)).hexdigest()
        info.update(plan=('inversion','unison','neighbor')[rank],decision=list(state.log.values()),
                    offered=additional,selected=stamp)
        record.update(changed=stamp!=record['reference'],approaches=reports)
        return other
    return base

# If the original solve was declined there is no prefix to constrain. Only
# the model's own sixth rule is added, with the same seed and all usual tests.
REQUIRE=ContextVar('require80',default=False)

def solve(call,job,respond,mode,landings):
    try:return call(job,respond,mode,landings)
    except ValueError as exc:
        if (mode!='learned' or landings or exc.args[:1]!=('No verified reading',)
                or len(exc.args)!=2 or not exc.args[1]
                or any(r.get('stage')!='score-specific' for r in exc.args[1])):raise
        token=REQUIRE.set(True)
        try:
            try:p=call(job,respond,mode,landings)
            except ValueError:raise exc from None
        finally:REQUIRE.reset(token)
        if not any(r['kind']=='phrygian'for r in p['cadential']['cadences']):raise
        p['r022_cadence']['required80']=True
        return p
