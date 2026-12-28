"""Shape one sounded trill before commitment. Never choose pitches or move its edges."""
from functools import lru_cache
from math import exp,log
from pathlib import Path
from random import Random
import json

@lru_cache(1)
def prior():
    return json.loads(Path(__file__).with_name('shake.json').read_bytes())

def sample(gaps,rng):
    model=prior()
    n=len(gaps)
    d=sum(gaps)/n
    v=log(min(.155,max(.070,d))/.090)
    mu=model['mu']
    # One draw per musical feature over the *whole* gesture. Independent
    # residual variance (sd[0]) represents uncertain attacks, not phrasing.
    z=[mu[j]+v*mu[j+5]+rng.gauss(0.,sd) for j,sd in enumerate(model['sd'][1:])]
    weights=[]
    for j in range(n):
        x=j*2/(n-1)-1
        r=z[0]*(j==0)+z[1]*(j==n-1)+z[2]*x+(-1)**j*(z[3]+z[4]*x)
        weights.append(exp(r))
    return [sum(gaps)*w/sum(weights) for w in weights]

def project(kb,on,desired,lag,ending,appui):
    # Project whole profiles in gap space. Clipping cumulative times one
    # at a time forces flat runs against the repeated-key floor.
    n=len(desired)
    total=kb.sec(on[-1]-on[0])
    g=desired.copy();g[0]+=lag
    low=[.063]*n;high=[.153]*n
    first=.153 if ending else .209
    low[0]=max(low[0]+lag,.18 if appui else .0)
    high[0]=first+lag
    if sum(low)>total or sum(high)<total:return
    # Dykstra's projections onto interval, pair and total-duration sets.
    clips=[0.]*n;pair=[0.]*(n-1)
    minimum=.1485
    for _ in range(80):
        before=g.copy()
        for j in range(n):
            x=g[j]+clips[j]
            g[j]=min(high[j],max(low[j],x))
            clips[j]=x-g[j]
        for j in range(n-1):
            prev=pair[j]
            pair[j]=min(0.,(g[j]+g[j+1]+2*prev-minimum)*.5)
            g[j]+=prev-pair[j];g[j+1]+=prev-pair[j]
        drift=(sum(g)-total)/n
        g=[x-drift for x in g]
        if max(abs(v-u)for u,v in zip(g,before))<1.e-7:break
    z=[on[0]]+[on[0]+kb.ticks(sum(g[:j]))for j in range(1,n)]+[on[-1]]
    if min(kb.sec(v-u)for u,v in zip(z,z[1:]))<=.061:return
    if min(kb.sec(v-u)for u,v in zip(z,z[2:]))<.147:return
    if max(kb.sec(v-u)for u,v in zip(z[1:],z[2:]))>=.155:return
    if not low[0]-.001<=kb.sec(z[1]-z[0])<=high[0]+.001:return
    return z

def section(row,events):
    # Require actual independent contacts as well as musical intent.
    end=row.get('ending54')or {}
    if row.get('clausula09') or row.get('flow54'):return
    if end.get('mode')in ('flourish','combined'):
        keys,on=list(end['pitches']),list(end['times'])
        lo=len(on)-5 if end['mode']=='combined' else 0
        tag='ending'
        stop=len(on)
    elif row.get('type')=='trill' or (row.get('type')in ('practice','print') and
                              row.get('family')in ('shake','tremblement')):
        tag=row['type'];keys=list(row['keys']);on=list(row['onsets'])
        lo=0
        # Preserve the fixed cadence division and the chosen exit unaltered.
        stop=(row.get('fork')or {}).get('prefix',len(on))
    else:return
    if len(keys)!=len(on)or stop>len(keys)or lo<0 or stop-lo<4:return
    index={(a,m):j for j,(a,b,m,h,*_)in enumerate(events)if h=='R'}
    if stop and (on[lo],keys[lo])not in index and row.get('continuation86'):lo+=1
    if stop-lo<4 or abs(keys[lo]-keys[lo+1])not in (1,2):return
    for j in range(lo+2,stop):
        if keys[j]!=keys[j-2]:stop=j;break
    if not 4<=stop-lo<=13:return
    loc=[index.get((on[j],keys[j]))for j in range(lo,stop)]
    if None in loc:return
    return tag,on,keys,lo,stop,loc

def build(p,i,events):
    import grips04
    row=p.log[-1];kb=p.kb
    sl=section(row,events)
    if not sl:return
    tag,full,keys,lo,stop,loc=sl
    on=full[lo:stop]
    gaps=[kb.sec(v-u)for u,v in zip(on,on[1:])]
    lag=(row.get('timing')or {}).get('delay',0.)if not lo else 0.
    gaps[0]-=lag
    if min(gaps)<.055 or gaps[0]>.31 or max(gaps[1:])>.180 or sum(gaps)/len(gaps)>.155:return
    rng=Random(f'trill-shape/{p.env.seed}/{i}/{len(on)}')
    appui=(row.get('close07')or{}).get('result')=='played'
    z=project(kb,on,sample(gaps,rng),lag,tag=='ending',appui)
    if not z or max(abs(kb.sec(a-b))for a,b in zip(z,on))<.004:return
    plan=list(events)
    for j,k in enumerate(loc[:-1]):
        a,b,*rest=events[k]
        # Maintain each release-to-attack gap, preserving the final release.
        lift=on[j+1]-b
        if lift<0 or kb.sec(lift)>.045:return
        u=z[j+1]-lift
        if kb.sec(u-z[j])<.031:return
        plan[k]=(z[j],u,*rest)
    if not grips04.feasible(p,i,plan):return
    return plan,dict(kind=tag,keys=keys[lo:stop],before=on,after=z,offset=lo,
                     release=events[loc[-1]][1],lag=lag)

def annotate(row,info,kb):
    row['shake_shape']=info
    lo=info['offset'];z=info['after']
    if info['kind']=='ending':
        on=list(row['ending54']['times'])
        on[lo:lo+len(z)]=z
        row['ending54']['times']=on
        return
    on=list(row['onsets'])
    changes=[kb.sec(t-s)for s,t in zip(info['before'],z)]
    on[lo:lo+len(z)]=z
    row['onsets']=on
    if (row.get('close07')or {}).get('result')=='played':
        row['close07']['onsets']=on
    if row.get('continuation86'):
        h=row['continuation86']
        h['returns']=[t for t,k in zip(on[1:],row['keys'][1:])if k==h['pitch']]
    t=row.get('timing')or {}
    if 'prefix_gaps'in t:
        t['prefix_gaps']=[kb.sec(b-a)for a,b in zip(on,on[1:1+len(t['prefix_gaps'])])]
    if all(q in t for q in ('gaps','on','off'))and len(t['gaps'])==len(on)-1:
        for field in ('gaps','on','off'):t[field]=list(t[field])
        for j,(a,b)in enumerate(zip(changes,changes[1:]),lo):
            t['on'][j]+=a;t['off'][j]+=b;t['gaps'][j]+=b-a
        if 'feather'in t:t['feather']['applied']=t['gaps'].copy()

def offer(p,i,events):
    from r122 import speak122
    import grips04
    state=speak122._request.get()
    if (not state or i in state['fixed']or p.env.organ or p.without_time or i in p.level
        or i in p.omit or i in p.meter_mask or i in p.hide_rhythm or p.clock=='off' or p.kb.memory.feel=='straight' or not p.log
        or (state['keep']is not None and p.env.sl[i].event>=state['keep'])
        or getattr(p.env,'targets169',None)or getattr(p.env,'targets170',None)):return events
    expected=getattr(p.env,'shake_specs',None)
    if expected is not None:
        if i not in expected:return events
        old,trial,info=expected[i]
        if old!=tuple(events)or not grips04.feasible(p,i,trial):return events
        annotate(p.log[-1],info,p.kb)
        return list(trial)
    getattr(p,'shake_offers',{}).pop(i,None)
    pair=build(p,i,events)
    if pair:
        if not hasattr(p,'shake_offers'):p.shake_offers={}
        plan,info=pair
        p.shake_offers[i]=(p.log[-1],(tuple(events),tuple(plan),info))
    return events

def targets(hand):
    # Earlier changes can retime a later hand even with clock33.
    offers=getattr(hand,'shake_offers',{})
    for i in sorted(offers,reverse=True):
        row,spec=offers[i]
        if i<len(hand.log)and hand.log[i]is row:return {i:spec}

def install(env,spec):
    env.shake_specs=spec

def preserves(old,new,spec,solved,check):
    if (old.right.env.path!=new.right.env.path or old.right.deny15!=new.right.deny15 or
            old.right.early15!=new.right.early15):return False
    # Only the specified inner attacks and lifts may change, including
    # under substitution or an extension granted by the following chord.
    edits={}
    for i,(prior,trial,info)in spec.items():
        if new.right.log[i].get('shake_shape')!=info:return False
        for a,b in zip(prior,trial):
            if a==b:continue
            if a[2:]!=b[2:]or a[3]!='R':return False
            edits[a[:3]]=b[:3]
    if not edits:return False
    def transformed(proof,patch):
        seen=set();out=[]
        for n in proof['assignments']:
            k=(n['tick'],n['end'],n['pitch'])
            if k in patch:seen.add(k)
            out.append((*patch.get(k,k),n['track'],n['finger']))
        return sorted(out)if seen==set(patch)else None
    return transformed(solved,edits)==transformed(check,{})
