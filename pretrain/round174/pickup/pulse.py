from contextlib import contextmanager, nullcontext
from functools import wraps
from collections import Counter
from . import policy

from . import motion,weight as w

def pulse(base):
    """Admit at most one written pulse, with the compound eighths grouped."""
    if len(base['structure'])<3:return
    s,z=base['structure'][:2]
    if (not s['beat'] or z['beat'] or s['event']==z['event'] or
            s['role']!='_' or z['role']!='_' or s['must'] or z['must'] or
            s['voicing']!=z['voicing'] or base['bass'][0][0]!=base['bass'][1][0]):return
    num,den=base['time_signature']
    unit=3 if den==8 and num>=6 and num%3==0 else 1
    tick=round(z['t']*960)
    seconds=tick*base['trajectory'][0]['mpb']/960e6
    if tick*den>unit*3840 or not .2<=seconds<=1.5:return
    bass=base['bass'][0][0]
    grip=sorted(s['voicing'])
    if len(set(grip))!=3:return
    pcs={(m-bass)%12 for m in grip}
    if pcs not in ({0,3},{0,4},{0,3,7},{0,4,7}):return
    table={}
    for n in base['actions']:
        table.setdefault(n['i'],[]).append((round(960*n['on']),round(960*n['end']),n['m'],n['hand'],n['kind']))
    lead=sorted(r for r in table[0] if r[3]=='R')
    beat=sorted(r for r in table[1] if r[3]=='R')
    if len(pcs)==2:
        # No fifth. Keep a third that actually occurs, even if it is doubled.
        if sorted(r[2]for r in lead)!=grip or any(r[4]not in ('place','spread') for r in lead):return
        if beat:return
        third=min((r for r in lead if (r[2]-bass)%12 in (3,4)),key=lambda r:(r[0],r[2]))
        if third[1]<=tick or third[0]>tick/3:return
        line=[third]
        support=[r for r in lead if r!=third]
        kind='double'
    else:
        # The line is already chosen by the native reader. It must begin
        # on the third and return there after a passing step or neighbour.
        line=[r for r in lead if r[4].startswith('diminution-')]
        support=[r for r in lead if r[4]in ('place','spread','division')]
        if len(support)!=2 or len(line)<3 or len(line)+2!=len(lead):return
        if len({r[4]for r in line})!=1 or line[0][0]>tick/6 or line[-1][1]>tick:return
        if (line[0][2]-bass)%12 not in (3,4):return
        if not beat or beat[0][0]!=tick or beat[0][2]!=line[0][2] or beat[0][4]not in (line[0][4],'resolution'):return
        path=line+[beat[0]]
        if any(r[1]>q[0] or abs(r[2]-q[2]) not in (1,2) for r,q in zip(path,path[1:])):return
        if sorted([line[0][2]]+[r[2]for r in support])!=grip:return
        if any(r[2] in {q[2]for q in line+beat} for r in support):return
        kind='division'
    if any((u-tick)*base['trajectory'][1]['mpb']/960e6<.10 for a,u,m,h,k in support):return
    shift=sorted(r[2] for r in support)
    return dict(kind=kind,tick=tick,bass=bass,grip=grip,seconds=seconds,line=line,static=support,
                third=line[0][2],arrive=shift,defer=shift,events=table,
                starts={r[2]:r[0]for r in support},ends={r[2]:r[1]for r in support})


def choices(base):
    prior=motion.choices(base)
    if prior:return prior
    plan=pulse(base)
    return [plan]if plan else []


def select(base,plans,kw):
    if plans[0]['kind']in ('double','division'):return plans
    return motion.select(base,plans,kw)


def proposal(p,i,events,plan,seen):
    if plan['kind']not in ('double','division')or i!=0:
        return motion.proposal(p,i,events,plan,seen)
    import grips04
    from r034 import commit34
    context=w.can_take(p,i)
    if not context:return events
    s,z=context
    if s.b!=plan['bass'] or round(s.d*960)!=plan['tick'] or plan['third']%12!=s.degrees[3]:return events
    expected=sorted((a,min(u,p.b),m,h,k) for a,u,m,h,k in plan['events'][0]if h=='R')
    if sorted(r[:5] for r in events if r[3]=='R')!=expected:return events
    promises=commit34.promises(p.log)
    if any((a,m)in promises for a,u,m,h,k in plan['static']):return events
    trial=[r for r in events if r[3]!='R' or r[2]not in plan['defer']]
    if not grips04.feasible(p,i,trial):return events
    seen.append(['lead',plan['static']])
    p.pickupWeight=True
    return trial


def test(read,args,kw,base,slots,plan):
    if plan['kind']not in ('double','division'):return motion.test(read,args,kw,base,slots,plan)
    with motion.prepare(base,plan):
        result,delta,seen=motion.rehearse(read,args,kw,base,slots,plan)
    if not delta:
        def carried(perf):
            return [n for n in perf['actions']if n['i']>1 or n['hand']!='R' or n['m']not in plan['defer']]
        if carried(base)!=carried(result):delta['line']=True
    return result,delta,seen
