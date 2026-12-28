from contextlib import contextmanager, nullcontext
from functools import wraps
from collections import Counter
from . import policy

from . import drafts as draft

@policy.dispatch
def can_take(p,i):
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
    if s.event==z.event or s.b!=z.b or s.role!='_' or z.role!='_' or s.must:return
    if e.path[0]!=e.path[1] or len(set(e.path[0]))!=3:return
    if state['keep'] is not None and e.sl[2].event>=state['keep']:return
    for j,slot in enumerate((s,z)):
        if (j in state['fixed'] or j in p.kb.cad.starts or j in p.kb.cad.land
            or intent83.prior(j) or e.enter[j] or e.carry[j] or e.leave[j] or slot.part
            or e.score[slot.event]['multi'] or getattr(slot,'to_end',False) or getattr(slot,'hemi',0)):
            return
    if getattr(s,'arrival',None) or getattr(s,'approach',None) or e.carry[2]:return
    return s,z


def proposal(p,i,events,plan,seen):
    import grips04
    from r034 import commit34
    if not p:return events
    if i>1:
        if not getattr(p,'weightedArrival',False):return events
        return reserve(p,i,events,plan)
    if i==0:
        context=can_take(p,i)
        if not context:return events
        s,z=context
        if s.b!=plan['bass'] or round(960*s.d)!=plan['tick']:return events
        upper=[(a,u,m,k)for a,u,m,h,k,r in events if h=='R']
        if (sorted(m for a,u,m,k in upper)!=plan['grip'] or
            any(k not in ('place','spread') for a,u,m,k in upper)):return events
        if not any(m%12==s.degrees[3] and m not in plan['defer'] for a,u,m,k in upper):return events
        promises=commit34.promises(p.log)
        if any((a,m) in promises for a,u,m,k in upper):return events
        if plan.get('grace'):
            if i in p.omit:return events
            import poly10
            scale=poly10.scale(s,plan['third'],2)
            if scale.get(1)!=plan['grace'] or scale.get(2)!=plan['fifth']:return events
        trial=[]
        for a,u,m,h,k,r in events:
            if h=='R':
                if m in plan['defer']:continue
                if m in plan['support']:a=plan['support'][m]
                if m==plan['third'] and plan.get('lift'):
                    if p.kb.sec(plan['lift']-a)<.15:return events
                    u=plan['lift']
            trial.append((a,u,m,h,k,r))
        if plan.get('grace'):
            trial.append((plan['lift'],plan['endGrace'],plan['grace'],'R','strand',True))
        if not grips04.feasible(p,i,trial):return events
        p.pickupWeight=True
        seen.append(['lead',upper])
        return trial
    if not getattr(p,'pickupWeight',False):return events
    # All unchanged notes and held fingers remain subject to the original
    # native timing and support decisions. Reserve the first pulse only.
    if p.a!=plan['tick'] or any(r['m'] in plan['arrive'] for r in p.held):return events
    if any(m in plan['arrive'] and h=='R' and (k not in ('place','spread','strand') or
           (k=='strand' and a!=p.a)) for a,u,m,h,k,r in events):
        return events
    trial=reserve(p,i,[r for r in events if r[3]!='R' or r[2] not in plan['arrive']],plan)
    for m in plan['arrive']:
        trial.append((p.a,min(plan['ends'][m],p.b),m,'R','place',True))
    ok=grips04.feasible(p,i,trial)
    if ok:p.weightedArrival=True
    seen.append(['land',list(events),ok])
    return trial if ok else events


def reserve(p,i,events,plan):
    """The original attacks may keep their timing when the gesture is unchanged."""
    from r034 import commit34
    base=plan['events'].get(i,[])
    if len(events)!=len(base):return events
    trial=[]
    promised=commit34.promises(p.log)
    pool=base.copy()
    for a,u,m,h,k,v in sorted(events):
        row=next((r for r in pool if r[2:]==(m,h,k)),None)
        if not row:return events
        pool.remove(row)
        x,y=row[:2]
        y=min(y,p.b)
        if (h!='R' or k=='resolution' or (a,m) in promised or (x,m) in promised
                or max(abs(a-x),abs(u-y))>p.kb.ticks(.10)):
            if a!=x or u!=y:return events
        trial.append((x,y,m,h,k,v))
    if sorted(events)==sorted(trial):return events
    import grips04
    return trial if grips04.feasible(p,i,trial) else events


def choices(base):
    if len(base['structure'])<3:return []
    s,z=base['structure'][:2]
    if not s['beat'] or z['beat'] or s['voicing']!=z['voicing']:return []
    tick=round(z['t']*960)
    row=base['bass']
    if row[0][0]!=row[1][0]:return []
    upper=[n for n in base['actions'] if n['hand']=='R' and n['i']==0]
    grip=sorted(s['voicing'])
    if len(grip)!=3 or sorted(n['m']for n in upper)!=grip:return []
    ends={n['m']:round(n['end']*960) for n in upper}
    start={n['m']:round(n['on']*960) for n in upper}
    root=row[0][0]
    moves=[m for m in grip if (m-root)%12 in (0,7)]
    if len(moves)!=2 or any(ends[m]<=tick for m in moves):return []
    if any(n['kind'] not in ('place','spread') for n in upper):return []
    holds=[m for m in grip if m not in moves]
    if len(holds)!=1 or (holds[0]-root)%12 not in (3,4):return []
    if min((ends[m]-tick)*base['trajectory'][1]['mpb']/960e6 for m in moves)<.10:return []
    support=dict((base['round024'].get('join29') or {}).get('support') or ())
    table={}
    for n in base['actions']:
        table.setdefault(n['i'],[]).append((round(960*n['on']),round(960*n['end']),n['m'],n['hand'],n['kind']))
    third=holds[0]
    fifth=next((m for m in moves if (m-root)%12==7),None)
    octave=next((m for m in moves if (m-root)%12==0),None)
    if not fifth or not octave:return []
    if s['role']!='_' or z['role']!='_' or s['must'] or s['event']==z['event']:return []
    scale=base['trajectory'][0]['mpb']/960e6
    seconds=tick*scale
    if seconds<.2 or seconds>1.5:return []
    main=dict(defer=moves,tick=tick,ends=ends,starts=start,grip=grip,bass=root,support=support,
              events=table,third=third,fifth=fifth,arrive=moves,seconds=seconds)
    results=[dict(main,kind='line'),dict(main,kind='pair',defer=[octave],arrive=[octave])]
    if ends[third]-tick>100e3*960/base['trajectory'][1]['mpb']:
        lift=tick-round(min(.115,max(.065,.18*seconds))/scale)
        if (lift-start[third])*scale>=.15:
            results.append(dict(main,kind='lift',lift=lift,arrive=grip))
        if (.40<=seconds and 3<=fifth-third<=4 and
                (tick*2/3-start[third])*scale>=.18):
            # A diatonic fourth within an ascending third.
            # The written scale is checked at the decision itself.
            import figures
            letter=figures.LET[(figures.LET.index(s['bass'][0])+3)%7]
            pc=(figures.NAT[figures.LET.index(letter)]+figures.accidental(letter,s['sig']))%12
            middle=third+(pc-third)%12
            lift=tick-round(min(.16,.30*seconds)/scale)
            if 1<=middle-third<=2 and 1<=fifth-middle<=2:
                results.append(dict(main,kind='passing',arrive=grip,lift=lift,grace=middle,
                                    endGrace=tick-round(.024/scale)))
    return results


def diff(base,other,plan):
    def rows(notes,first,ref):
        out=[]
        for n in notes:
            if n['track']==2 and not ref and plan.get('grace')==n['pitch'] and n['tick']==plan['lift']+first:
                if n['end']==plan['endGrace']+first and 'transfer' not in n:continue
            if (ref and n['track']==2 and plan.get('lift') and n['pitch']==plan['third']
                    and n['tick']==first+plan['starts'][n['pitch']] and 'transfer' not in n):
                out.append(dict(n,end=first+plan['lift'],finger='free'))
                n=dict(n,tick=first+plan['tick'])
            if (not ref and n['track']==2 and plan.get('lift') and n['pitch']==plan['third']
                    and n['tick']==first+plan['starts'][n['pitch']] and n['end']==first+plan['lift']
                    and 'transfer' not in n and 1<=n['finger']<=5):
                n=dict(n,finger='free')
            if ref and n['track']==2 and n['pitch'] in plan['defer'] and n['tick']==first+plan['starts'][n['pitch']]:
                n=dict(n,tick=first+plan['tick'])
            out.append(n)
        return out
    def delta(a,b,first=0):
        lo=rows(a,first,True)
        hi=rows(b,first,False)
        return [[n for n in s if n not in t] for s,t in ((lo,hi),(hi,lo))]
    out={}
    for k in ('expanded','seed','key','time_signature','length','structure','bass','instrument','registration'):
        if base[k]!=other[k]:out[k]=True
    keys=('mpb','action','mode')
    if [[r[k]for k in keys]for r in base['trajectory']]!=[[r[k]for k in keys]for r in other['trajectory']]:out['plan']=True
    def contacts(p):
        return Counter((round(n['on']*960),round(n['end']*960),n['m'],n['hand'])for n in p['actions'])
    expected=contacts(base)
    for m in plan['arrive']:
        a,b=plan['starts'][m],plan['ends'][m]
        expected[a,b,m,'R']-=1
        expected[plan['tick'],b,m,'R']+=1
        if m==plan['third']:expected[a,plan['lift'],m,'R']+=1
    if plan.get('grace'):expected[plan['lift'],plan['endGrace'],plan['grace'],'R']+=1
    if expected!=contacts(other):out['contacts']=True
    # A precommitted timing reservation must leave the later gesture itself intact.
    def kept(perf):
        return Counter((n['i'],n['event'],n['kind'],n['hand'],n['m'],n.get('through'),
                        round(n['on']*960),round(n['end']*960)) for n in perf['actions']
                       if n['i']>=2 or n['hand']!='R')
    if kept(base)!=kept(other):out['gesture']=True
    def allocation(perf):
        report=perf['round024']
        return report['omit'],report['allocation']['fixed'],perf['counterpoint']['required_motion']
    if allocation(base)!=allocation(other):out['allocation']=True
    d=delta(*[x['fingering']['assignments'] for x in (base,other)])
    if any(d):out['fingers']=d
    left,right=[x['round024'].get('join29') for x in (base,other)]
    if bool(left)!=bool(right):out['join']=True
    elif left:
        for k in ('before','keep','pause_ms','edits','resolved'):
            if left[k]!=right[k]:out[k]=True
        a,b=[x['after']['body'] for x in (left,right)]
        if a['starts']!=b['starts'] or a['owed']!=b['owed']:out['owed']=True
        ax,bx=a['physical'],b['physical']
        if any(ax[k]!=bx[k]for k in ax if k!='rows'):out['history']=True
        d=delta(ax['rows'],bx['rows'],a['starts'][-1])
        if any(d):out['signed']=d
    return out


def test(read,args,kw,base,slots,plan):
    from r122 import speak122
    import reader,voice15
    from r082 import keep82
    raw=speak122.before.current()
    previous=keep82.preserve.current()
    endings={(round(n['on']*960),n['m']):round(n['end']*960) for n in base['actions'] if n['hand']=='R'}
    def reserve_hold(p,i,window,promised,fixed):
        previous(p,i,window,promised,fixed)
        if i<=1 or not getattr(p,'weightedArrival',False):return
        for n in window:
            a,m,u=n['a'],n['m'],n['u']
            if n['hand']!='R' or a>=p.a or m in fixed or p.log[-1].get('handoff'):continue
            end=endings.get((a,m))
            if (end and p.a<end<u<p.b and end>=promised.get((a,m),0) and
                    u-end<=p.kb.ticks(.012) and p.log[-1].get('action')!='bind'):
                n.update(u=end,off=p.kb.abs(end))
    seen=[]
    @wraps(raw)
    def offer(p,i,events):
        from . import change
        return change.propose(p,i,raw(p,i,events),plan,seen)
    try:
        with draft.drafts(slots,False),speak122.before.using(offer),keep82.preserve.using(reserve_hold):
            trial=read(*args,**kw)
        reader.verified24(trial)
        return trial,diff(base,trial,plan),seen
    except (voice15.Blocked,reader.NoReading,ValueError,AssertionError)as exc:
        return base,dict(error=str(exc)[:160]),seen
