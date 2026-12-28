from contextlib import contextmanager, nullcontext
from functools import wraps
from collections import Counter
from . import policy

from . import motion,pulse,weight as w

def accepts(plan):
    if plan['kind']!='line':return False
    return any(h=='R' and m in plan['arrive'] and k=='strand' and a>plan['ends'][m]
               for a,u,m,h,k in plan['events'].get(1,[]))


def reconnect(p,i,events,plan,seen):
    if (not p or i!=1 or not getattr(p,'pickupWeight',False) or p.a!=plan['tick']
            or any(r['m'] in plan['arrive'] for r in p.held)):
        return pulse.proposal(p,i,events,plan,seen)
    import grips04
    from r034 import commit34
    promised=commit34.promises(p.log)
    pool=list(events)
    joins=[]
    for m in plan['arrive']:
        hits=[n for n in events if n[2]==m and n[3]=='R' and n[0]<plan['ends'][m]]
        if len(hits)>1:return events
        if hits:
            a,u,_,_,kind,v=hits[0]
            if ((a,m) in promised or kind not in ('spread','place','strand')
                    or (kind=='strand' and a!=p.a)):return events
            pool.remove(hits[0])
        joins.append((p.a,min(plan['ends'][m],p.b),m,'R','place',True))
    rest=w.reserve(p,i,pool,plan)
    if sorted(n[:5]for n in rest)!=sorted((a,min(u,p.b),m,h,k)for a,u,m,h,k in plan['events'][i]):return events
    trial=rest+joins
    retained=[r for r in p.held if r['hand']=='R' and r['m']==plan['third']
              and r['a']==plan['starts'][r['m']]]
    if len(retained)!=1:return events
    r=retained[0]
    m=r['m']
    target=plan['ends'][m]
    saved=(r['u'],r['off'])
    if target!=r['u']:
        if not (p.a<target<r['u']<=p.b and r['u']-target<=p.kb.ticks(.025) and
                (r['a'],m)not in promised and m not in (p.env.leave[i]|p.env.carry[i]) and
                not p.log[-1].get('handoff') and p.log[-1].get('action')!='bind'):return events
    ok=False
    try:
        if target!=r['u']:r.update(u=target,off=p.kb.abs(target))
        ok=grips04.feasible(p,i,trial)
        if not ok:return events
        p.weightedArrival=True
        seen.append(['land',list(events),True])
        return trial
    finally:
        if not ok:r['u'],r['off']=saved


def test(read,args,kw,base,slots,plan):
    existing=pulse.test(read,args,kw,base,slots,plan)
    if not existing[1] or not accepts(plan):return existing
    from . import voice
    with voice.propose.using(reconnect),motion.prepare(base,plan):
        result,why,seen=motion.rehearse(read,args,kw,base,slots,plan)
    if why:return existing
    def later(p):
        return [n for n in p['actions']if n['i']>=1 and round(n['on']*960)>plan['tick']]
    if later(base)!=later(result):return existing
    return result,why,seen
