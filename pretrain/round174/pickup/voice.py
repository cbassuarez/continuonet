from contextlib import contextmanager, nullcontext
from functools import wraps
from collections import Counter
from . import policy

from . import arrival as prior,pulse,weight as w
from .motion import prepare

def single(base):
    if len(base['structure'])<3:return
    s,z=base['structure'][:2]
    if (not s['beat'] or z['beat'] or s['event']==z['event'] or s['voicing']!=z['voicing']
        or s['role']!='_' or z['role']!='_' or s['must'] or z['must']):return
    num,den=base['time_signature']
    tick=round(z['t']*960)
    span=tick*base['trajectory'][0]['mpb']/960e6
    pulseTicks=3840*(3 if den==8 and num%3==0 and num>=6 else 1)/den
    if tick>pulseTicks or not .2<=span<=2:return
    bass=base['bass'][0][0]
    grip=sorted(s['voicing'])
    pcs={(m-bass)%12 for m in grip}
    if (bass!=base['bass'][1][0] or len(set(grip))!=3 or pcs not in ({0,3},{0,4},{0,3,7},{0,4,7})):return
    table={}
    for n in base['actions']:
        table.setdefault(n['i'],[]).append((round(960*n['on']),round(960*n['end']),n['m'],n['hand'],n['kind']))
    lead=sorted(r for r in table[0] if r[3]=='R')
    beat=sorted(r for r in table[1] if r[3]=='R')
    static=[r for r in lead if r[4] in ('division','place','spread')]
    voice=[r for r in lead if r not in static]
    if voice:
        if len(voice)<2 or len(static)!=2 or len(set(r[4]for r in voice))!=1:return
        if not (voice[0][4]=='strand' or voice[0][4].startswith('diminution-')):return
        if voice[0][0]*span/tick>.090:return
        if any(r[1]>n[0] for r,n in zip(voice,voice[1:])):return
        if any(v[2]in {r[2]for r in static} for v in voice):return
        if sorted([r[2]for r in static]+[voice[0][2]])!=grip:return
        tied=voice[-1][1]>tick
        if tied:
            if voice[-1][2]!=voice[0][2] or voice[-1][1]>tick+pulseTicks/3:return
        elif not any(a==tick and m==voice[0][2] and k in (voice[0][4],'resolution') for a,u,m,h,k in beat):return
        path=[r[2] for r in voice]+[voice[0][2]]
        for j,m in enumerate(path[:-1]):
            if (m-bass)%12 not in pcs and (j==0 or not 1<=abs(path[j-1]-m)<=2 or not 1<=abs(m-path[j+1])<=2):return
        label='tie' if tied else 'return'
    else:
        if len(pcs)!=2 or sorted(r[2]for r in static)!=grip:return
        third=min((r for r in static if (r[2]-bass)%12 in (3,4)),key=lambda r:r[0])
        if third[1]<=tick or third[0]*span/tick>.15:return
        static.remove(third)
        voice=[third]
        label='held'
    moved=[r[2]for r in static if (r[1]-tick)*base['trajectory'][1]['mpb']/960e6>=.1]
    dropped=[r[2]for r in static if r[2]not in moved]
    if not moved or len(dropped)>1:return
    if dropped:
        # Only a short supporting key independently renewed on the same
        # pitch just after the barline. Never remove a held key or a melody.
        m=dropped[0]
        n=next(r for r in static if r[2]==m)
        if n[1]>=tick or not any(r[2]==m and r[4]in ('place','spread')and
                  0<=(r[0]-tick)*base['trajectory'][1]['mpb']/960e6<.08 for r in beat):return
    if any(a<u0 and m==m0 for a,u,m,h,k in beat for _,u0,m0,_,_ in static if m0 in moved):return
    return dict(kind=label,bass=bass,tick=tick,seconds=span,grip=grip,events=table,third=None,
                defer=moved,arrive=moved,dropped=dropped,voice=voice,
                starts={r[2]:r[0]for r in static},ends={r[2]:r[1]for r in static})


def choices(base):
    current=prior.choices(base)
    if current:return current
    offer=single(base)
    return [offer]if offer else []


def select(base,plans,kw):
    return plans if 'voice'in plans[0] and 'dropped'in plans[0] else prior.select(base,plans,kw)


@policy.dispatch
def propose(p,i,events,plan,seen):
    if 'dropped' not in plan or i>1 or not p:return pulse.proposal(p,i,events,plan,seen)
    import grips04
    from r034 import commit34
    promised=commit34.promises(p.log)
    if i==0:
        if not (w.can_take(p,i) or prior.arriving(p,i)):return events
        if sorted(p.env.path[0])!=plan['grip'] or p.b!=plan['tick']:return events
        if not set(plan['arrive'])<=set(p.env.path[1]):return events
        expected=sorted((a,min(u,p.b),m,h,k)for a,u,m,h,k in plan['events'][0]if h=='R')
        if sorted(r[:5]for r in events if r[3]=='R')!=expected:return events
        if any((a,m)in promised for m,a in plan['starts'].items()):return events
        trial=[r for r in events if r[3]!='R' or r[2]not in plan['starts']]
        if not grips04.feasible(p,i,trial):return events
        p.pickupWeight=True
        seen.append(['lead',plan['arrive']])
        return trial
    if not getattr(p,'pickupWeight',False) or p.a!=plan['tick'] or sorted(p.env.path[1])!=plan['grip']:return events
    if any(r['m']in plan['arrive'] for r in p.held):return events
    rest=list(events)
    kinds={}
    for m in plan['arrive']:
        early=[r for r in events if r[2]==m and r[3]=='R' and r[0]<plan['ends'][m]]
        if len(early)>1:return events
        if early:
            r=early[0]
            if (r[0],m)in promised:return events
            if r[4]not in ('place','spread','division'):
                # A tie in another voice can make the reader name the
                # supporting attack as the first key of its own division.
                if (plan['kind']!='tie' or not r[4].startswith('diminution-')
                        or r[0]-p.a>p.kb.ticks(.025) or r[1]!=plan['ends'][m]):return events
                kinds[m]=r[4]
            rest.remove(r)
    # A doubled pitch already has an independent attack on beat one.
    # Keep the original plain placement if the new, thinner grip proposes
    # spreading that identical key slightly instead.
    for m in plan['dropped']:
        matches=[r for r in plan['events'][i] if r[2]==m and r[3]=='R']
        now=[r for r in rest if r[2]==m and r[3]=='R']
        if len(matches)!=1 or len(now)!=1:return events
        ref,live=matches[0],now[0]
        if (live[4]not in ('place','spread') or ref[4]not in ('place','spread') or
                abs(ref[0]-live[0])>p.kb.ticks(.025) or min(ref[1],p.b)!=live[1] or
                (live[0],m)in promised or (ref[0],m)in promised):return events
        rest[rest.index(live)]=(ref[0],live[1],m,'R',ref[4],live[5])
    rest=w.reserve(p,i,rest,plan)
    if sorted(r[:5]for r in rest)!=sorted((a,min(u,p.b),m,h,k)for a,u,m,h,k in plan['events'][i]):return events
    trial=rest+[(p.a,min(plan['ends'][m],p.b),m,'R',kinds.get(m,'place'),True)for m in plan['arrive']]
    if not grips04.feasible(p,i,trial):return events
    p.weightedArrival=True
    seen.append(['land',plan['arrive']])
    return trial


def projection(base,other,plan):
    def expected(rows,origin=0):
        result=[]
        remaining=set(plan['starts'])
        for r in rows:
            m=r['pitch']
            if r['track']==2 and m in remaining and r['tick']==origin+plan['starts'][m]:
                if 'transfer'in r or r['end']!=origin+plan['ends'][m]:return
                remaining.remove(m)
                if m in plan['dropped']:continue
                r=dict(r,tick=origin+plan['tick'])
            result.append(r)
        if not remaining:return result
    ordered=lambda rows:sorted(rows,key=lambda r:(r['tick'],r['track'],r['pitch']))
    check=expected(base['fingering']['assignments'])
    if not check or ordered(check)!=ordered(other['fingering']['assignments']):return False
    def retained(n):
        return n['hand']!='R' or n['m'] not in plan['starts'] or n['i']>1 or round(n['on']*960)>plan['tick']
    if [n for n in base['actions'] if retained(n)]!=[n for n in other['actions']if retained(n)]:return False
    if Counter((r['tick'],r['end'],r['pitch'],r['track'])for r in check)!=Counter(
        (round(n['on']*960),round(n['end']*960),n['m'],0 if n['bass']else 1 if n['hand']=='L' else 2)
          for n in other['actions']):return False
    a,b=[x['round024'].get('join29') for x in (base,other)]
    if bool(a)!=bool(b):return False
    if a:
        x,y=[r['after']['body']for r in (a,b)]
        signed=expected(x['physical']['rows'],x['starts'][-1])
        if not signed or ordered(signed)!=ordered(y['physical']['rows']):return False
    return True


def test(read,args,kw,base,slots,plan):
    if 'dropped'not in plan:return prior.test(read,args,kw,base,slots,plan)
    with prepare(base,plan),prior.remember(base):
        new,d,seen=pulse.motion.rehearse(read,args,kw,base,slots,plan)
    if not projection(base,new,plan):d['projection']=True
    elif plan['dropped']:d={k:v for k,v in d.items() if k not in ('contacts','fingers','signed')}
    return new,d,seen
