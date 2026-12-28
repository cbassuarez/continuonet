from contextlib import contextmanager, nullcontext
from functools import wraps
from collections import Counter
from . import policy

from . import weight as w
from .rank import rank
original=w.choices
propose=w.proposal
rehearse=w.test

def moving(base):
    if len(base['structure'])<3:return
    s,z=base['structure'][:2]
    if (not s['beat'] or z['beat'] or s['event']==z['event'] or
        s['role']!='_' or z['role']!='_' or s['must'] or z['must'] or
        s['voicing']!=z['voicing'] or base['bass'][0][0]!=base['bass'][1][0]):return
    tick=round(z['t']*960)
    span=tick*base['trajectory'][0]['mpb']/960e6
    if not .2<=span<=1.5:return
    bass=base['bass'][0][0]
    grip=sorted(s['voicing'])
    pcs={(m-bass)%12 for m in grip}
    if len(grip)!=3 or pcs not in ({0,3,7},{0,4,7}):return
    table={}
    for n in base['actions']:
        table.setdefault(n['i'],[]).append((round(960*n['on']),round(960*n['end']),n['m'],n['hand'],n['kind']))
    lead=[r for r in table[0] if r[3]=='R']
    support=[r for r in lead if r[4] in ('place','spread')]
    voice=sorted(r for r in lead if r[4]=='strand')
    if len(support)!=2 or len(voice)<2 or len(voice)+2!=len(lead):return
    if voice[0][0]!=0 or voice[-1][1]>tick or any(a[1]>b[0] for a,b in zip(voice,voice[1:])):return
    if any((r[2]-bass)%12 not in pcs for r in voice):return
    if not any((m-bass)%12 in (3,4) for a,u,m,h,k in support):return
    if sorted([r[2]for r in support]+[voice[0][2]])!=grip:return
    if any((u-tick)*base['trajectory'][1]['mpb']/960e6<.10 for a,u,m,h,k in support):return
    arrive=sorted(r[2]for r in support)
    if any(m in arrive for a,u,m,h,k in voice):return
    # The moving line must itself strike the missing chord member on one.
    if not any(a==tick and m==voice[0][2] and h=='R' and k=='strand' for a,u,m,h,k in table[1]):return
    if any(m in arrive and h=='R' for a,u,m,h,k in table[1]):return
    return dict(kind='moving',bass=bass,seconds=span,grip=grip,tick=tick,
                starts={m:a for a,u,m,h,k in support},ends={m:u for a,u,m,h,k in support},
                defer=arrive,arrive=arrive,events=table,third=None,voice=voice)


def choices(base):
    plans=original(base)
    if plans:return plans
    offer=moving(base)
    return [offer] if offer else []


def select(base,plans,kw):
    if plans[0]['kind']=='moving':return plans
    return rank(base,plans,kw)


def proposal(p,i,events,plan,seen):
    if i!=0 or plan['kind']!='moving':return propose(p,i,events,plan,seen)
    import grips04
    from r034 import commit34
    context=w.can_take(p,i)
    if not context:return events
    s,z=context
    if round(s.d*960)!=plan['tick'] or s.b!=plan['bass']:return events
    if sorted((a,u,m,h,k)for a,u,m,h,k,_ in events if h=='R' and k=='strand')!=plan['voice']:return events
    static=[(a,u,m,k)for a,u,m,h,k,v in events if h=='R' and k!='strand']
    if sorted(m for a,u,m,k in static)!=plan['arrive']:return events
    promises=commit34.promises(p.log)
    if any(k not in ('place','spread') or u!=p.b or (a,m) in promises or
           a!=plan['starts'][m] for a,u,m,k in static):return events
    trial=[r for r in events if r[3]!='R' or r[4]=='strand']
    if not grips04.feasible(p,i,trial):return events
    p.pickupWeight=True
    seen.append(['lead',static])
    return trial


@contextmanager
def prepare(base,plan):
    """Propose the same fingers for the moving line as when both supports sounded."""
    import substitution15
    solve=substitution15.solve.current()
    use={(n['tick'],n['end'],n['pitch']):n['finger'] for n in base['fingering']['assignments']
         if n['track']==2 and n['end']<=plan['tick'] and 'transfer' not in n}
    def keep(notes,tempo,ppq):
        notes=list(notes)
        native=solve(notes,tempo,ppq)
        if not native['passed']:return native
        rows=native['assignments']
        trial=[dict(r,finger=use.get((r['tick'],r['end'],r['pitch']),r['finger']))
               if r['track']==2 and 'transfer' not in r else r for r in rows]
        if rows!=trial and substitution15.verify(notes,tempo,ppq,trial):
            return dict(native,assignments=trial)
        return native
    with substitution15.solve.using(keep),policy.constrain(base):
        yield


def test(read,args,kw,base,slots,plan):
    from r082 import keep82
    if plan['kind']!='moving':
        first=rehearse(read,args,kw,base,slots,plan)
        if not first[1] or 'gesture' not in first[1]:return first
    raw=keep82.preserve.current()
    endings={(round(n['on']*960),n['m']):round(n['end']*960)
             for n in base['actions'] if n['hand']=='R' and n['kind'] in ('place','spread')}
    def boundary(p,i,window,promised,fixed):
        raw(p,i,window,promised,fixed)
        if i<=1 or not getattr(p,'weightedArrival',False):return
        for n in window:
            a,u,m=n['a'],n['u'],n['m']
            if n['hand']!='R' or a>=p.a or u!=p.b or m in fixed or (a,m)in promised:continue
            if p.log[-1].get('handoff') or p.log[-1].get('action')=='bind':continue
            end=endings.get((a,m))
            if end and p.a<end<u and u-end<=p.kb.ticks(.025):
                n.update(u=end,off=p.kb.abs(end))
    with keep82.preserve.using(boundary), (prepare(base,plan) if plan['kind']=='moving' else nullcontext()):
        trial,diff,seen=rehearse(read,args,kw,base,slots,plan)
    if plan['kind']=='moving' and not diff:
        def strand(perf):
            return [n for n in perf['actions']if n['kind']=='strand']
        if strand(base)!=strand(trial):diff['strand']=True
    return trial,diff,seen
