"""Retain established inner ranks in the existing complete-hand rehearsal.

Read actual notes from the solved trial. Only the native keybed can commit
new contacts, and the entire trial is discarded on any unrelated change.
"""
from contextvars import ContextVar
from functools import wraps

request=ContextVar('inner_parts_request',default=None)
diagnostic=ContextVar('inner_diagnostic',default=None)

def count(key,n=1):
    log=diagnostic.get()
    if log is not None:log[key]+=n

def invite(read):
    @wraps(read)
    def call(*args,**kw):
        from r043 import rehearse43
        keep=(kw.get('continuation')or{}).get('keep') if type(kw.get('continuation'))is dict else None
        controls=('light','silent','bare','answer','ending','pince','stroke','upper','opening','study','remember','formula','repeat','breath')
        clean=(rehearse43.ordinary(kw) and kw.get("florid",1)!=0 and not any(kw.get(k)for k in controls)
               and kw.get('instrument','harpsichord')in ('harpsichord','organ')
               and kw.get('timing')!='straight'and not (kw.get('rh_options')or{}).get('omit'))
        token=request.set(dict(keep=keep)if clean else None)
        try:return read(*args,**kw)
        finally:request.reset(token)
    return call

def observe(notes,a,b,grip):
    """Actual stable upper positions. Only real guide contacts establish a part."""
    body=[(x,y,m)for x,y,m in notes if y>a and x<b]
    durations={m:sum(min(b,y)-max(a,x)for x,y,k in body if k==m)for m in grip}
    frame=tuple(m for m in sorted(set(grip))if durations[m]>=.45*(b-a))
    stable={}
    for m in frame:
        # An upper voice may divide, so count a moving partner as well.
        windows=[(max(a,x,u),min(b,y,v))for x,y,k in body if k==m for u,v,q in body if q>m]
        span=0;edge=a
        for x,y in sorted(windows):
            if y<=x:continue
            span+=max(0,y-max(x,edge));edge=max(y,edge)
        if span>=.31*(b-a):stable[m]=span
    return body,frame,stable

def guarded(p,i):
    e=p.env;s=e.sl[i];row=p.log[i]
    if (i+1>=len(e.sl)or i in p.kb.cad.starts or i in p.kb.cad.land or i in p.deny15 or i in p.early15
            or i in p.forced or i in p.level or i in p.mask or i in p.hide_rhythm or i in p.meter_mask
            or getattr(s,'approach',None)or getattr(s,'arrival',None)or getattr(s,'hemi',0)
            or getattr(s,'sixth19',None)or getattr(s,'terminal',False)or s.part or e.score[s.event]['multi']
            or getattr(s,'open_fifth',False)or s.role not in ('_','53','6','63')
            or len(set(e.path[i]))<3 or any(m%12 not in s.pcs for m in e.path[i])
            or row.get('simplified')or row.get('quiet83')or row.get('masked')or row.get('prior')
            or any(k in row for k in ('flow54','return40','mr04','grip04','speaking','landing141','couple170','bar169'))
            or p.hold_bass_run(i)):return True
    return False

def needs(p):
    """Follow a genuine lower or middle key to its next position in the guide.

    Keep the obligation even where the preceding motion hid a rank briefly.
    A prepared dissonance, collapsed dyad or cadence never creates a new key.
    """
    e=p.env
    stop=request.get()['keep']
    live={};heard={};last=();before=None
    notes=sorted((n['a'],n['u'],n['m'])for n in p.kb.notes if n['hand']=='R')
    for i,s in enumerate(e.sl):
        if stop is not None and s.event>=stop:break
        a,b=round(s.t*960),round((s.t+s.d)*960)
        if (not i or e.sl[i-1].cycle!=s.cycle or not s.local or before!=a
                or getattr(s,'arrival',None)or getattr(s,'approach',None)):
            live={};heard={};last=()
        before=b
        g=e.path[i]
        body,frame,stable=observe(notes,a,b,g)
        if not body or getattr(s,'approach',None)or getattr(s,'arrival',None):
            live={};heard={};last=()
            continue
        ok=not guarded(p,i)
        for rank in tuple(live):
            m=g[rank]
            old,age,start=live[rank]
            # Follow the guide's noncrossing register. A leap across a
            # whole neighbouring part is ambiguous and does not invite a fill.
            if (abs(m-old)>5 or len(set(g))<3 or (rank and old<g[rank-1]) or old>g[rank+1]
                    or (m!=old and old in g and old in stable)):

                live.pop(rank);continue
            if not any(k==m for _,_,k in body):
                count('missing')
                if ok and m not in e.enter[i]|e.carry[i]|e.leave[i] and any(k>m for _,_,k in body):
                    yield i,m,rank,old,age,start
                live[rank]=m,age,start
            elif m not in stable:
                live[rank]=m,age,start
        if len(set(g))==3:
            for r,m in enumerate(g[:-1]):
                if m not in stable:continue
                double=m%12==s.b%12 or any(k!=m and k%12==m%12 for k in frame)
                old=live.get(r)
                consecutive=old is not None and old[0]in heard
                age=old[1]+1 if consecutive else 1
                # A single transient doubling of a bass is not enough.
                if not old and double and (m not in heard or m not in last):continue
                live[r]=(m,age,old[-1]if old else i)
        heard=stable;last=frame

def gate(p,i):
    a,b=round(p.env.sl[i].t*960),p.bounds15[i]
    scale=p.tempo15[p.env.sl[i].event][1]
    # Standard internal articulation, without crossing the following cut.
    gap=round((.071 if p.env.organ else .103)*960000000/scale)
    return max(a+round(.71*(b-a)),b-gap)

def targets(p):
    if request.get()is None:return
    e=p.env
    if (not e.guarded or p.without_time or not p.depth or p.kb.memory.feel=='straight'
            or getattr(e,'entrance152',None)or getattr(e,'retained143',None)or getattr(e,'space127',None)
            or hasattr(e,'targets169')or hasattr(e,'targets170')
            or len(p.log)!=len(e.sl)or len(p.tempo15)!=len(e.score)):return
    items=list(needs(p))
    if not items:return
    from voice15 import parts
    import substitution15
    ns=parts(p.kb.notes)
    spec={}
    for i,m,r,old,age,start in sorted(items,key=lambda z:(z[0],-z[4],-z[2])):
        a=p.bounds15[i-1];b=p.bounds15[i]
        if (b-a)*p.tempo15[e.sl[i].event][1]<.29*960000000:continue
        u=gate(p,i)
        possible=[(x,y,q,h)for x,y,q,h in ns if h==2 and q==m and x<a and y<=a]
        last=max(possible,default=None)
        # Continue an existing same-pitch finger if it can still arrive at
        # the boundary on this rehearsal. Never plan a new attack on it.
        y=last[1]if last else None
        extend=last and y>=a-round((a-round(e.sl[i-1].t*960))*.3)
        if not extend and m==old:
            count('common_too_early');continue
        if extend and (guarded(p,i-1) or m not in e.path[i-1]or m in e.enter[i-1]|e.leave[i-1]|e.carry[i-1]):continue
        # Seat the new finger with the earliest actual attack of the grip.
        t=min((x for x,y,q,h in ns if h==2 and a<=x<b),default=a)
        if t-a>.13*(b-a):t=a
        if extend:t=last[0]
        trial=ns.copy()
        if extend:trial.remove(last)
        trial.append((t,u,m,2))
        # No new seconds sustained beside a stationary voice, or a brief
        # chromatic clash that was not already present on this key.
        if any((q-m)%12 in (1,11) and x<u and y>a for x,y,q,h in ns if h==2):
            count('clash');continue
        if not substitution15.solve(sorted(trial),p.tempo15,960)['passed']:
            count('hand');continue
        spec.setdefault(i,[]).append(dict(m=m,r=r,old=old,a=a,b=b,t=t,u=u,was=y if extend else None,
            age=age,origin=start))
        count('planned_tie'if extend else'planned_move')
        ns=trial
    if not spec:return
    clocks=getattr(p,'precommit_parts',{})
    return spec,{i:clocks[i]for j in spec for i in (j,j+1,j+2)if i in clocks}

def install(env,spec):
    env.inner_parts,env.precommit_parts=spec

def scheduled(p,i,events):
    """Keep already chosen non-ornamental spreads on their native clock.

    The active hand has changed. Only keep the earlier timing for the same
    actions when the notes and all their sources still agree. New gestures
    always retain their own timing. The caller separately proves the issued
    schedule, and withdraws if even one unrelated tick changed.
    """
    stored=p.env.precommit_parts.get(i)
    if not stored:return events
    old=stored
    if len(old)!=len(events):return events
    def key(x):return x[2:]+(x[0],)
    plan=[]
    for before,now in zip(sorted(old,key=key),sorted(events,key=key)):
        if before[2:]!=now[2:]:return events
        if before==now:plan.append(now);continue
        a,b,m,h,k,r=now
        if (h!='R'or k not in ('place','spread','division')or abs(a-before[0])>p.kb.ticks(.05)
                or b!=before[1]or m in p.env.enter[i]|p.env.leave[i]|p.env.carry[i]):
            plan.append(now);continue
        plan.append(before)
    return plan

def propose(p,i,events):
    import grips04
    spec=getattr(p.env,'inner_parts',None)
    if spec is None:
        if request.get()is not None:
            if not hasattr(p,'precommit_parts'):p.precommit_parts={}
            p.precommit_parts[i]=tuple(events)
        return events
    act=spec.get(i,())
    toward=[d for d in spec.get(i+1,())if d['was']is not None]
    restore=bool(act) or i-1 in spec or i-2 in spec
    if not act and not toward and not restore:return events
    edited=[]
    out=list(scheduled(p,i,events)if restore else events)
    keep=False
    try:
        for d in [*act,*toward]:
            m=d['m']
            if m not in p.env.path[i]:return events
            if d in act and d['was']is None:
                if any(n['m']==m and n['u']>p.a for n in p.held)or any(x[2]==m for x in out):return events
                out.append((d['t'],d['u'],m,'R','place',True))
                continue
            until=d['u']if d in act else p.b
            held=next((n for n in p.held if n['m']==m and n['a']==d['t']),None)
            if held:
                edited.append((held,held.copy()))
                held.update(u=until,off=p.kb.abs(until),through=p.kb.k)
            else:
                match=[j for j,(t,u,q,h,*_)in enumerate(out)if q==m and h=='R'and t==d['t']]
                if len(match)!=1:return events
                j,=match
                out[j]=(d['t'],until,*out[j][2:])
        if not grips04.feasible(p,i,out):return events
        if act:p.log[-1]['inner_parts']=act
        keep=True
        return out
    finally:
        if not keep:
            for n,was in edited:n.clear();n.update(was)

def preserves(old,new,spec,solved,check):
    spec=spec[0]
    a,b=old.right,new.right
    if a.env.path!=b.env.path or a.deny15!=b.deny15 or a.early15!=b.early15:
        count('withdraw_path');return False
    def rows(kb):
        return {(n['a'],n['m'],n['hand']):(n['u'],n['kind'],n['i'])for n in kb.notes}
    base,trial=rows(old),rows(new)
    if len(base)!=len(old.notes)or len(trial)!=len(new.notes):return False
    for i,items in spec.items():
        if b.log[i].get('inner_parts')!=items:
            count('withdraw_offer');return False
        for d in items:
            point=d['t'],d['m'],'R'
            if d['was']is not None:
                if point not in base or base[point][0]!=d['was']:return False
                base[point]=(d['u'],*base[point][1:])
            else:
                if point in base:return False
                base[point]=(d['u'],'place',i)
    if base!=trial:
        count('withdraw_contact');return False
    # Reach the new key with the actual current hand. If a common key
    # starts one slot earlier the preparation can take a different finger.
    # No earlier or outgoing assignments, transfers, or LH may change.
    windows=[]
    for left,right in sorted((min(d['a'],d['t']),d['b'])for g in spec.values()for d in g):
        if windows and left<=windows[-1][1]:
            windows[-1]=(windows[-1][0],max(right,windows[-1][1]))
        else:windows.append((left,right))
    def outside(check):
        return [r for r in check['assignments'] if r['track']!=2 or
                not any(x<=r['tick'] and r['end']<=y for x,y in windows)]
    if outside(solved)!=outside(check):
        count('withdraw_finger');return False
    count('accepted',sum(map(len,spec.values())))
    return True
