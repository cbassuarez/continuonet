"""Shape a broken chord on the known fingers and invite a scalar answer."""
from collections import defaultdict
from contextvars import ContextVar
from math import sin, tau, ceil
import overhold181 as holds

pending=ContextVar('passage182',default=None)


def curves(flow, slot, fingers, ends, unit, pulse):
    """Lean into a turn or a change of position. Give time back on the way."""
    times=flow['times']
    keys=flow['pitches']
    if (len(keys)<11 or flow.get('brush69') or flow.get('reply164') or
            flow.get('move155') or flow.get('ring160')):
        return {}
    from fingers15 import pos
    from r066 import hold66
    a,d=round(slot['t']*960),round(slot['d']*960)
    ticks=lambda ms:round(ms*960000/unit)
    reserved={r[0] for field in ('draws62','extra62') for r in flow.get(field,())}
    for r in flow['ring66']:
        j=r['index']
        reserved.update(times[j-2:j+1])
        if r.get('edits'):
            reserved.update(times[j+1:j+3])
    changes={}
    played=times.copy()
    for j in range(2,len(keys)-4):
        t=times[j]
        if t in reserved:
            continue
        before,now,after=keys[j-1:j+2]
        prior=times[j-1]
        if any((tick,m) not in fingers for tick,m in ((prior,before),(t,now),(times[j+1],after))):
            continue
        f,g,h=[fingers[times[k],keys[k]] for k in (j-1,j,j+1)]
        turn=(now-before)*(after-now)<0
        stretch=abs(pos(now)-pos(before))/10-abs(f-g)
        crossing=(g-f)*(now-before)<0
        phase=(round(slot['beat']*960)+t-a)/pulse
        # Delay the first stroke after a pulse, then gather towards the next.
        # Leave room for a finger passing across, or a change of direction.
        ms=25*sin(tau*phase)+min(16,max(-6,stretch*4))+12*crossing
        if turn:
            ms+=15 if now>before else 8
        elif (after-now)*(h-g)>0:
            ms-=6
        lo=max(played[j-1]+ticks(64),played[j-2]+ticks(151),t-ticks(34))
        hi=min(times[j+1]-ticks(64),times[j+2]-ticks(151),t+ticks(38),ends[t,now]-ticks(44))
        # Keep the existing overlaps, including an earlier chord tone.
        for q in range(max(0,j-3),j):
            off=ends[times[q],keys[q]]
            if off>t:
                hi=min(hi,max(t,off-ticks(16)))
            elif keys[q]==now:
                lo=max(lo,off+ticks(53))
        if lo>hi:
            continue
        candidate=min(hi,max(lo,t+ticks(ms)))
        if (abs(candidate-t)<ticks(5) or candidate==t or
            hold66.occupies_anchor([(0,now,min(t,candidate),max(t,candidate))],a,a+d)):
            continue
        changes[t]=candidate
        played[j]=candidate
    return changes


def plan(base):
    from r110 import prefix110
    from r066 import hold66
    import gesture176
    meter=prefix110.size(base['time_signature'])
    if not meter or not meter[1]:
        return {}
    fingers={(f['tick'],f['pitch']):f['finger'] for f in base['fingering']['assignments']
             if f['hand']=='R' and 'transfer' not in f}
    keep=(base['round024'].get('join29') or {}).get('keep')
    result={}
    for i,row in enumerate(base['voicelines']):
        flow=row.get('flow54')
        if not flow or flow.get('mode')!='wave':
            continue
        slot=base['structure'][i]
        if keep is not None and slot['event']>=keep-1:
            continue
        unit=int(base['trajectory'][slot['event']]['mpb'])
        ids=[k for k,n in enumerate(base['actions']) if n['i']==i and n['hand']=='R']
        rows=gesture176.vector(base,ids)
        ends={(x[0],x[2]):x[1] for x in rows}
        if any(pair not in ends for pair in zip(flow['times'],flow['pitches'])):
            continue
        changes=curves(flow,slot,fingers,ends,unit,meter[1])
        if not changes:
            continue
        def windows(times):
            return list(hold66.windows(base['seed'],slot['event'],unit,times,
                        flow['pitches'],flow['extra62'],flow.get('incoming'),flow.get('brush69')))
        original_windows=windows(flow['times'])
        if original_windows!=windows([changes.get(t,t) for t in flow['times']]):
            continue
        for k,x in zip(ids,rows):
            if x[0] in changes:
                result[k]=(x,(changes[x[0]],*x[1:]))
    return result


def apply(p,i,events):
    trial=pending.get()
    if not trial or i not in trial['waves']:
        return events
    row=p.log[-1]
    flow=row.get('flow54')
    expected,changes=trial['waves'][i]
    if not flow or flow['times']!=expected:
        return events
    out=[(changes.get(t,t) if h=='R' else t,u,m,h,k,r) for t,u,m,h,k,r in events]
    from r064 import guide64
    if guide64.voices([e for e in out if e[3]=='R'],p.env.path[i],p.a,p.b)!=flow['parts64']:
        return events
    flow['times']=[changes.get(t,t) for t in expected]
    row['pace182']=sorted(changes.items())
    if row.get('hold181'):
        row['hold181']=[(changes.get(t,t),m,a,b) for t,m,a,b in row['hold181']]
    return out


def admitted(base,edits):
    """Reduce displacement to keep the same fingers through a rapid turn."""
    import keyaudit,reader,substitution15
    notes,tempo,ppq=keyaudit.decode(reader.verified24(base))
    before=base['fingering']['assignments']
    remove=set()
    for gain in (1.,1.,.74,.5):
        proposed={}
        for k,(x,y) in edits.items():
            if k in remove:
                continue
            t=x[0]+round((y[0]-x[0])*gain)
            if t!=x[0]:
                proposed[k]=(x,(t,*y[1:]))
        at={(x[0],x[2],2):y[0] for x,y in proposed.values()}
        bed=sorted((at.get((t,m,h),t),u,m,h) for t,u,m,h in notes)
        if not keyaudit.scan(bed,tempo,ppq)['passed']:
            continue
        check=substitution15.solve(bed,tempo,ppq)
        if not check['passed']:
            continue
        expect=[dict(n,tick=at.get((n['tick'],n['pitch'],n['track']),n['tick'])) for n in before]
        def right(rows):
            return sorted((f['tick'],f['pitch'],f['finger']) for f in rows if f['track']==2)
        if right(expect)==right(check['assignments']):
            return proposed
        # Keep the approach, turn and departure together at a difficult crossing.
        changed=[a[0] for a,b in zip(right(expect),right(check['assignments'])) if a!=b]
        remove.update(k for k,(x,y) in proposed.items() if any(abs(t-y[0])*x[8]<145*960000 for t in changed))
    return {}


def run_plan(base):
    """Divide one freely moving outer key. Carry the rest of the grip."""
    if base['round024']['florid']<.7:
        return
    from playing.scalar import straight
    from figures import Slot
    from poly10 import scale
    from r110 import prefix110
    rows=base['voicelines']
    if any(straight(r.get('keys',())) for r in rows):
        return
    keep=(base['round024'].get('join29') or {}).get('keep')
    meter=prefix110.size(base['time_signature'])
    if not meter or meter[1]<8:
        return
    options=[]
    notes=[(round(n['on']*960),round(n['end']*960),n['m'],n['hand']) for n in base['actions']]
    for i in range(len(rows)-2):
        r=rows[i]
        s=base['structure'][i]
        if (s['part'] or s['role'] not in ('_','53','6','63') or s['d']<1
                or (keep is not None and s['event']>=keep-2) or i in base['round024']['omit']
                or r.get('action')!='base' or r.get('prior') or r.get('hold181') or r.get('flow54')
                or r.get('pickup174') or r.get('shared_grip') or r.get('landing141') or r.get('ending54')
                or r.get('couple170') or r.get('simplified')):
            continue
        selected=[j for j,n in enumerate(base['actions']) if n['i']==i and n['hand']=='R']
        if not selected or any(base['actions'][k]['kind'] not in ('spread','place','division') for k in selected):
            continue
        unit=int(base['trajectory'][s['event']]['mpb'])
        ticks=lambda ms:ceil(ms*960000/unit)
        slot=Slot(s['b'],s['bass'],s['t'],s['d'],s['event'],0,s['text'],s['role'],s['pcs'],s['must'],
                   {int(k):v for k,v in s['degrees'].items()},s['sig'],s['beat'])
        start,end=round(960*s['t']),round(960*(s['t']+s['d']))
        near=bool((i and rows[i-1].get('flow54')) or rows[i+1].get('flow54'))
        for k in selected:
            t,u,m,_=notes[k]
            if u>end or t<start or u-t<ticks(434) or m%12 not in s['pcs'] or m%12 in s['must']:
                continue
            by_step=scale(slot,m,4)
            for sign in (-1,1):
                if m not in (s['voicing'][0],s['voicing'][-1]):
                    continue
                for n in (4,3):
                    keys=[by_step.get(sign*j)for j in range(n+1)]
                    if None in keys or keys[-1]%12 not in s['pcs'] or min(keys)<max(42,s['b']+3) or max(keys)>84:
                        continue
                    destination=base['structure'][i+1]['voicing'][-1 if sign>0 else 0]
                    if abs(keys[-1]-destination)>9:
                        continue
                    # Start from a played chord member. Fall on an actual
                    # subdivision of this pulse. Keep room for the landing.
                    step=meter[1]//(6 if meter[1]==1440 else 4)
                    while step>ticks(180):
                        step//=2
                    if step<ticks(85):
                        continue
                    origin=start-round(s['beat']*960)
                    last=origin+((u-ticks(94)-origin)//step)*step
                    first=last-n*step
                    if first<t-ticks(30):
                        continue
                    times=[t]+[first+j*step for j in range(1,n+1)]
                    times[1]+=round(.10*step)
                    times[-2]-=round(.06*step)
                    if times[1]-t<ticks(75):
                        continue
                    others=[(x,y,z) for l,(x,y,z,h) in enumerate(notes) if l!=k and h=='R' and x<u and y>times[1]]
                    if any(z in keys or abs(z-keys[-1])>12 or z%12 not in s['pcs'] for x,y,z in others):
                        continue
                    if any(x>times[1]-ticks(60) for x,y,z in others):
                        continue
                    # The last three or four strokes have ordinary scalar
                    # fingering. Leave their neighbor down just briefly.
                    ends=[x+ticks(13) for x in times[1:]]+[u]
                    spec=dict(i=i,k=k,m=m,t=t,u=u,kind=base['actions'][k]['kind'],
                              keys=keys,onsets=times,ends=ends)
                    score=(4*near+n+.7*(sign==1)-.12*abs(keys[-1]-destination)
                           -.25*len(others)-.5*abs(times[1]-t-step)/step)
                    options.append((score,spec))
    if not options:
        return
    import reader,keyaudit
    decoded=keyaudit.decode(reader.verified24(base))
    for _,spec in sorted(options,key=lambda x:x[0],reverse=True)[:10]:
        x=spec['onsets'][1]
        unit=int(base['trajectory'][base['structure'][spec['i']]['event']]['mpb'])
        for gap in (0,48,78):
            trial=dict(spec,ends=list(spec['ends']))
            if gap:
                trial['ends'][0]=x-ceil(gap*960000/unit)
                if trial['ends'][0]-trial['t']<ceil(74*960000/unit):
                    continue
            if possible(decoded,trial):
                return trial


def possible(decoded,spec):
    import keyaudit,substitution15
    notes,tempo,ppq=decoded
    raw=(spec['t'],spec['u'],spec['m'],2)
    if raw not in notes:
        return False
    codes=list(zip(spec['onsets'],spec['keys']))
    test=sorted([n for n in notes if n!=raw]+[(a,b,m,2)for (a,m),b in zip(codes,spec['ends'])])
    if not keyaudit.scan(test,tempo,ppq)['passed']:
        return False
    check=substitution15.solve(test,tempo,ppq)
    return check['passed'] and fingered(check['assignments'],spec)


def fingered(hands,spec):
    from playing import scalar
    hand={(f['tick'],f['pitch']):f['finger']for f in hands if f['hand']=='R'and 'transfer'not in f}
    motion=list(zip(spec['onsets'],spec['keys']))
    if any(k not in hand for k in motion):
        return False
    if spec['ends'][0]<spec['onsets'][1]:
        # After a real lift the hand can change position before the continuous steps.
        motion=motion[1:]
    for x,y in zip(motion,motion[1:]):
        lo,hi=sorted((x[1],y[1]))
        if scalar.costs(lo,hi,x[1]<y[1])[hand[x]][hand[y]]>=6:
            return False
    return True


def answer(p,i,events):
    state=pending.get()
    if not state or not state['run'] or i!=state['run']['i']:
        return events
    spec=state['run']
    e=p.env
    s=e.sl[i]
    m=spec['m']
    if (p.log[-1].get('action')!='base' or i in p.omit or i in p.deny15 or i in p.block_scale
        or p.kb.memory.feel=='straight' or i in p.kb.cad.starts or i in p.kb.cad.land
        or m in e.enter[i]|e.carry[i]|e.leave[i] or getattr(s,'hemi',0) or getattr(s,'approach',None)
        or getattr(s,'sixth19',None) or e.score[s.event]['multi'] or p.forced.get(i)):
        return events
    for j,(t,u,k,h,kind,req) in enumerate(events):
        if (t,u,k,h,kind)!=(spec['t'],spec['u'],m,'R',spec['kind']):
            continue
        trial=events.copy()
        trial[j]=(t,spec['ends'][0],k,h,kind,req)
        trial.extend((x,y,key,'R','passage182',True)
                     for x,y,key in list(zip(spec['onsets'],spec['ends'],spec['keys']))[1:])
        import grips04
        if not grips04.feasible(p,i,trial):
            return events
        p.log[-1]['run182']=spec
        return trial
    return events


def verify_line(base,trial,spec):
    from playing import shared_grip
    import reader,keyaudit,substitution15,acoustics11
    from collections import Counter
    if trial['voicelines'][spec['i']].get('run182')!=spec:
        return 'no run'
    for k in ('seed','key','instrument','meter','length','time_signature','structure','bass',
              'expanded','registration','counterpoint'):
        if base[k]!=trial[k]:
            return k
    if not shared_grip.same_boundary(base,trial):
        return 'join'
    before,clock,unit=keyaudit.decode(reader.verified24(base))
    dec=keyaudit.decode(reader.verified24(trial))
    if (dec[1]!=clock or dec[2]!=unit or not keyaudit.scan(*dec)['passed']
            or not substitution15.verify(*dec,trial['fingering']['assignments'])):
        return 'hand'
    expected=Counter(before)
    expected[spec['t'],spec['u'],spec['m'],2]-=1
    for a,b,m in zip(spec['onsets'],spec['ends'],spec['keys']):
        expected[a,b,m,2]+=1
    if expected!=Counter(dec[0]):
        return 'outside'
    ranks=list(acoustics11.registered(base))
    issued=[(n,v) for n,v in zip(trial['actions'],acoustics11.registered(trial)) if n['kind']!='passage182']
    old=base['actions'].copy()
    k=spec['k']
    old[k]=dict(old[k],end=spec['ends'][0]/960)
    if issued!=list(zip(old,ranks)):
        return 'registration'
    if not fingered(trial['fingering']['assignments'],spec):
        return 'crossing'
    return None


def rehearse(read,args,kw,original,slots,adapter):
    base=holds.rehearse(read,args,kw,original,slots,adapter)
    from r043 import rehearse43
    if (base['instrument']!='harpsichord' or pending.get() or not rehearse43.ordinary(kw)
        or kw.get('timing')=='straight' or base['round024']['sha256'] in holds.preserved()
        or original['round024']['sha256'] in holds.preserved()
        or not base['round024']['florid'] or (kw.get('rh_options')or{}).get('omit')):
        return base
    if len(base['voicelines'])!=len(base['structure']) or not base['voicelines']:
        return base
    import voice15
    try:
        return propose(read,args,kw,original,slots,adapter,base)
    except (ValueError,AssertionError,voice15.Blocked,KeyError,IndexError,StopIteration) as exc:
        adapter.log('declined182',type(exc).__name__,str(exc)[:64])
        return base


def propose(read,args,kw,original,slots,adapter,base):
    from r174.pickup import drafts
    import reader
    edits=plan(base)
    if edits:
        edits=admitted(base,edits)
    line=run_plan(base) if not edits else None
    sites=[line['i']] if line else []
    if not edits and not sites:
        return base
    waves={}
    for old,new in edits.values():
        i=old[5]
        waves.setdefault(i,(base['voicelines'][i]['flow54']['times'],{}))[1][old[0]]=new[0]
    # Repeat the parent's admitted holds on the same proposed motions.
    plan181=defaultdict(dict)
    for i,row in enumerate(base['voicelines']):
        for t,m,u,end in row.get('hold181',()):
            kind=next(n['kind'] for n in base['actions'] if n['i']==i and
                      n['m']==m and n['hand']=='R' and round(960*n['on'])==t)
            plan181[i][t,u,m,kind]=end
    prior=holds.anchors(original,min(set(waves)|set(plan181)|set(sites)))
    token=holds.pending.set((plan181,prior))
    session=pending.set(dict(waves=waves,run=line))
    try:
        with reader._LOCK,drafts.drafts(slots,False):
            trial=read(*args,**kw)
        if sites:
            reason=verify_line(base,trial,line)
            if reason is None:
                adapter.log('running182',[i for i,r in enumerate(trial['voicelines']) if r.get('run182')])
                return trial
            adapter.log('refused182',reason)
            return base
        reason=adapter.check(base,trial,edits,[list(edits)],marker='pace182')
        if reason is None:
            adapter.log('paced182',sorted(edits))
            return trial
        adapter.log('blocked182',reason)
    finally:
        pending.reset(session)
        holds.pending.reset(token)
    return base
