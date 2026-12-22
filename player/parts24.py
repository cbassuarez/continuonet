"""Optional local placement of one free contact after a two-key grip.

The learner sees completed contacts. A shadow keybed supplies the actual
placement of each physical proposal before one is sampled. No event is
altered once committed. A voice assignment is always an interpretation.
"""
from dataclasses import asdict
from itertools import combinations,permutations
from copy import copy
import numpy as np
import open24 as obs,return24 as pol,chains23 as ch,texture as tx
import substitution15
MODES=('trace','selected','distance','recent','history','reverse','nearest','nopart')
FREE=('spread','place','division')
def page(s,t):
    return dict(b=s.b,d=s.d,nextbass=t.b,fam=ch.role(s),accent=bool(s.beat==0),
                pcs=sorted(s.pcs),must=sorted(s.must),future=sorted(t.pcs),frole=ch.role(t))
def heard(b,notes,a,z):
    return obs.frame(b,[(m,(x-a)/(z-a),(y-a)/(z-a))for m,x,y in notes])
def view(h,method,edit,i):
    # Negative control. Keep availability and the last observed grip fixed.
    if method=='reverse':return tuple(reversed(h[:-1]))+h[-1:]
    if edit and int(edit['at'])==i:
        supplied=tuple(pol.restore(edit['observations']))
        if len(h)!=len(supplied)or supplied[-1]!=h[-1]:raise ValueError('Keep the immediate contacts fixed')
        return supplied
    return h
def preview(p,i,events):
    kb=p.kb;bed=copy(kb)
    bed.keys=kb.keys.copy();bed.notes=[]
    bed.groups=[(t,v.copy()) for t,v in kb.groups[-2:]]
    bed.count=kb.count.copy()
    try:bed.commit(events,i,p.b)
    except ValueError:return None
    observed=[(n['m'],n['a'],min(n['u'],p.b))for n in p.held+bed.notes if
             n['hand']=='R'and n['u']>p.a and n['a']<p.b]
    f=heard(p.env.sl[i].b,observed,p.a,p.b)
    return f,bed.notes
def static(notes,excepted):
    return sorted((v['m'],v['a'],v['u'],v['hand'],v['kind'])for v in notes if v['m']not in excepted or v['hand']!='R')
def state(f,m):
    phase,t=obs.arrival(m,f.notes)
    keys=obs.onset_group(f.notes,t)if t else ()
    return phase,keys,t
def tails(previous):
    """Follow each of the two contacts through the end of this bass.
    Assign a later step only if its time and distance single out a source.
    """
    mark=.5*(previous.since+previous.until)
    tracks=[[next(n for n in previous.notes if n[0]==x and n[1]<=mark<n[2])]for x in previous.keys]
    for n in sorted(previous.notes,key=lambda q:(q[1],q[0])):
        m,a,u=n
        if a<=mark:continue
        near=[]
        for j,path in enumerate(tracks):
            k,x,z=path[-1]
            if 0<abs(k-m)<=2 and -.052<=a-z<=.145:
                near.append((abs(a-z),abs(k-m),j))
        if len(near)==1 or len(near)==2 and abs(near[0][0]-near[1][0])>.053:
            tracks[min(near)[2]].append(n)
    return tuple(tuple(path)for path in tracks)
def plausible(previous,m,phase,group,prior,f,bound):
    """Timing distinguishes continuing, stopping and re-entering parts.
    Do not give the end of a booked moving part to a second destination.
    """
    if not phase:return [-1]
    tracks=tails(previous);pair=[q[-1][0]for q in tracks]
    constraints={}
    # A true tie into this bass or an already announced landing owns
    # a specific finger even when the underlying guide has changed rank.
    for j,k in enumerate(pair):
        if k in group and any(n==k and a<0 for n,a,z in f.notes):constraints[j]=k
    if bound is not None:
        rank=sorted((abs(k-bound),-tracks[j][-1][2],j)for j,k in enumerate(pair)if j not in constraints and tracks[j][-1][2]>.86)
        if rank and rank[0][0]<=2:
            j=rank[0][-1]
            constraints[j]=bound if bound in group else None
    rest=[k for k in group if k!=m]
    routes=set()
    # A third contact can be the arriving line, or a living line can
    # step to the queried pitch while a different part supplies the extra.
    for chosen in permutations(group,2):
        if any(chosen[j]!=v for j,v in constraints.items()):continue
        if any(abs(k-x)>5 for k,x in zip(chosen,pair)):continue
        if any(k in group and k!=x for k,x in zip(pair,chosen)):continue
        if chosen[0]>chosen[1] and not constraints:continue
        if m in chosen:
            j=chosen.index(m)
            if abs(pair[j]-m)>4:continue
            if phase==2 and len(rest)==2 and all(any(n==k and x<.18 and u>.25 for n,x,u in f.notes) for k in rest):continue
            routes.add(j)
        else:routes.add(2)
    # A re-entry at two contacts entails another voice leaving. Require
    # the earlier, now missing register and either a gap or no near link.
    if len(rest)==1 and prior and abs(prior[1]-m)<=2 and min(abs(k-rest[0])for k in pair)<=4:
        if m not in constraints.values() and len(constraints)<2 and (phase==2 or min(abs(x-m)for x in pair)>2):
            routes.add(2)
    return sorted(routes)
def distribution(h,row,m,options,mode):
    variant='selected'if mode in ('trace','nearest','reverse','nopart')else mode
    p=pol.evaluate(h,row,m,variant);probs=[];roles=[];detail=[]
    factors=[]
    for r in options:
        phase=r['phase'];group=tuple(r['group'])
        if phase:
            index=1+2*(phase-1)+int(len(group)==3)
            owners=pol.owners(h,row,m,phase,group,variant)
            use=tuple(r['allow'])
            if mode=='nearest':
                winner=obs.label_by_distance(h[-1].keys,group,m)
                owners=tuple(float(k==winner) for k in range(3))
            who=max(use,key=lambda k:owners[k])
            factor=1. if mode=='nopart'else sum(owners[k]for k in use)
        else:index=0;owners=();who=-1;factor=1.
        # One allocation per presence, timing and density class. A real
        # re-arrangement pays the same cost in every model comparison.
        probs.append(p[index]);factors.append(factor);roles.append(who);detail.append(owners)
    # The evidence about attack time comes from continuo players. The
    # written identity term redistributes only the realizable mass at
    # that time between competing ways of filling it. A forced assignment
    # cannot penalize a late attack when there is only one playable shape.
    for phase in (1,2):
        where=[k for k,r in enumerate(options) if r['phase']==phase]
        mass=sum(probs[k]for k in where)
        z=sum(probs[k]*factors[k]for k in where)
        if z>0:
            for k in where:probs[k]*=factors[k]*mass/z
    probs=[v*(1.5 if q['same']else 1.)for v,q in zip(probs,options)]
    if not sum(probs):probs=[float(r['same'])for r in options]
    return tuple(v/sum(probs)for v in probs),tuple(roles),tuple(detail),p
def choose(probs,u):
    return min(int(np.searchsorted(np.cumsum(probs),u,side='right')),len(probs)-1)
def attempts(p,i,s,targets,events,fixed,base):
    """A single guide, its complete and incomplete subsets, and the
    available time between attacks. No contact outside the guide is added.
    """
    a=p.a;end=p.b;d=end-a;kb=p.kb
    raw=tuple(sorted(set(p.env.path[i])))
    full=tx.Written.slot(s)
    right=[v for v in events if v[3]=='R']
    contacts={v[2]for v in right}|{n['m']for n in p.held if n['u']>a}
    free={x[2]:x for x in right if x[2] in raw and x[4]in FREE and x[2]not in fixed
          and sum(t[2]==x[2]for t in right)==1 and (x[1]-x[0])>=d*.20}
    active=tuple(k for k in raw if k in contacts)
    if ch.identify(full,active)<0:return
    seed=np.random.default_rng([p.seed,i,24002])
    quantile=int(seed.integers(len(pol.weights()['late'])))
    at=a+int(round(d*pol.weights()['late'][quantile]))
    def missing(m):
        if m in contacts or m in fixed or kb.down(m,a) or p.env.sl[i+1].b==m:return None
        fresh=[v[0] for v in right if v[0]<a+d*.20]
        start=max(fresh+[a])+min(kb.ticks(.036),round(.065*d))
        stop=end-min(kb.ticks(.058),round(.10*d))
        if start>=a+.225*d or stop-start<max(kb.ticks(.125),.25*d):return None
        return (start,stop,m,'R','rejoin24',True)
    def offer_one(m):
        # Fixed attacks have no editable onset. They can still carry a
        # line, and the presence of a different free finger can change.
        if m not in contacts and not missing(m):return
        if m in contacts and not any(t[2]==m for t in right):return
        for keys in [raw,*combinations(raw,2)]:
            add=set(keys)-set(active);cut=set(active)-set(keys)
            if not cut<=free.keys() or len(add)>1:continue
            if add and cut and m not in add|cut:continue
            other=[x for x in events if not(x[3]=='R' and x[2]in cut)]
            if add:
                extra=missing(next(iter(add)))
                if extra is None:continue
                other=other+[extra]
            yield other,keys
            if m not in keys or m in fixed:continue
            current=free.get(m)if m in contacts else missing(m)
            if not current:continue
            # Preserve measured attack spreads, never quantize a shake.
            if current[0]<a+.25*d and current[1]-at>=max(.21*d,kb.ticks(.13)):
                yield [x if x!=current else (at,x[1],m,'R','rejoin24',True) for x in other],keys
    for m in targets:
        yield m,active,offer_one(m),quantile

def offer(p,i,events,required,parallels):
    e=p.env;h=p.heard24;s=e.sl[i];log=p.log[-1]
    if not h or len(h[-1].keys)!=2 or i+1==len(e.sl)or len(e.parts[s.event])!=1:return events
    if s.role not in ('_','53','6','7') or getattr(s,'terminal',False) or getattr(s,'open_fifth',False):return events
    if getattr(s,'approach',None) and getattr(s,'to_end',False):return events
    if i in p.deny15 or i in p.early15 or p.delay15 or p.kb.sec(p.b-p.a)<.28:return events
    t=e.sl[i+1];prev=h[-1];fixed=set(e.enter[i]|e.leave[i]|e.carry[i])
    if log.get('prior'):fixed.add(log['prior'][1])
    if log.get('action')=='bind':fixed.update(log['keys'][-2:])
    if p.lead21 is not None and log.get('action')!='base':fixed.add(p.lead21)
    raw=tuple(sorted(set(e.path[i])))
    if len(raw)!=3 or raw[-1]-raw[0]>12:return events
    targets=tuple(x for x in obs.targets(prev,s.b,s.pcs)if x in raw)
    if not targets:return events
    base=preview(p,i,events)
    if base is None:return events
    original,played=base
    # Shadow and real branches make the same deterministic proposal.
    keep=required(s);hs=view(h,p.return24,p.intervene24,i)
    following=tuple(sorted(set(e.path[i+1])))
    page0=page(s,t);eligible=[]
    w=tx.Written.slot(s)
    for m,active,plans,quantile in attempts(p,i,s,targets,events,fixed,base):
        vacancy=obs.refill(h,m);alts={}
        for actions,keys in plans:
            if ch.identify(w,keys)<0 or not keep<={v%12 for v in keys}:continue
            if not (fixed&set(raw))<=set(keys):continue
            same=sorted(actions)==sorted(events)
            sampled=base if same else preview(p,i,actions)
            if sampled is None:continue
            f,ns=sampled
            phase,group,hit=state(f,m)
            if phase<0 or (m in keys)!=bool(phase)or phase and len(group)not in (2,3):continue
            allow=plausible(prev,m,phase,group,vacancy,f,log['prior'][1]if log.get('prior')else None)
            if not allow:continue
            if not same:
                removed=set(active)-set(keys);exceptions=(set(keys)^set(active))
                if m in keys and m in active and not any(g[2]==m and g in events for g in actions if g[3]=='R'):
                    if m in fixed:continue
                    exceptions.add(m)
                if static(ns,exceptions)!=static(played,exceptions):continue
                if any(k in removed for k,a,z in f.notes):continue
                if any(not any(k==m0 and u-max(0.,x)>=.12 for k,x,u in f.notes)for m0 in set(keys)-set(active)):continue
                if not keep<={k%12 for k,x,z in f.notes if z-max(x,0)>=.12}:continue
                # A short transient is not enough evidence to exchange
                # or withdraw a voice. Compare simultaneous onsets too.
                if len(f.keys)not in (2,3)or ch.identify(w,f.keys)<0:continue
                if phase and (hit[2]-hit[1]<.20 or m not in f.keys and phase==1):continue
                if phase==2:
                    # The entry must have something to answer before it.
                    opening=tuple(sorted(k for k,x,z in f.notes if x<=.215<z))
                    if not opening or any(k==m for k in opening):continue
                    if len(opening)==1 and not vacancy:continue
                held={k for k,x,z in f.notes if x<0}
                if any(parallels(prev.b,prev.keys,s.b,shape,held) or
                       parallels(s.b,shape,t.b,following,e.carry[i+1])
                       for shape in set([keys,f.keys]+([group] if group else []))):continue
                if any(x['m']==t.b and x['u']>p.b-p.kb.ticks(.059)for x in ns if x['hand']=='R'):continue
                if any(abs(x-y)>5 for x,y in obs.links(prev.keys,f.keys)):continue
                # Use the ordinary hand solver on the live prefix.
                # Only the reference can use the inherited release retries.
                old=[n for n in p.kb.notes if n['off']>=p.kb.abs(p.a)-380000*960]
                touches=[(n['a'],n['u'],n['m'],2 if n['hand']=='R'else 0 if n['bass']else 1)for n in old+ns]
                if not substitution15.solve(touches,p.tempo15,960)['passed']:continue
            q=dict(same=same,keys=keys,phase=phase,group=group,allow=allow,
                   start=None if not hit else hit[1],held=f.keys)
            # One way to play each timing and fullness class. Prefer the
            # old timing, then common contacts, then the smoothest motion.
            key=(phase,len(group))
            cost=(not same,-len(set(keys)&set(prev.keys)),sum(abs(x-y)for x,y in obs.links(prev.keys,keys)),keys)
            if key not in alts or cost<alts[key][0]:alts[key]=(cost,q,actions)
        if len(alts)<2 or not any(x[1]['same']for x in alts.values()):continue
        options=[alts[k][1] for k in sorted(alts)]
        sounds=[alts[k][2] for k in sorted(alts)]
        distance=abs(m-vacancy[1]) if vacancy else 100
        # Do not thin the previous player's harmony for the sake of
        # thinning. Require a plausible recently missing part or a two-
        # contact path in which a surviving voice can reach the target.
        if distance>2 and not any(len(q['group'])==2 and min(q['allow'])in (0,1) for q in options):continue
        # Locate a specific offer independent of any model probabilities.
        rank=(distance>2,distance,len({len(q['keys'])for q in options})==1,
              -len(options),min(abs(x-m)for x in prev.keys),m)
        eligible.append((rank,m,options,sounds,vacancy,quantile,active))
    if not eligible:return events
    rank,m,options,sounds,vacancy,quantile,active=min(eligible,key=lambda x:x[0])
    probs,roles,belief,presence=distribution(hs,page0,m,options,p.return24)
    u=float(np.random.default_rng([p.seed,i,24001]).random())
    choice=choose(probs,u)
    original_index=next(j for j,q in enumerate(options) if q['same'])
    actual=original_index if p.return24=='trace' else choice
    log['choice24']=dict(target=m,options=options,weights=probs,roles=roles,posterior=belief,
                possible=presence,withdrawal=vacancy,old=original_index,draw=u,suggested=choice,
                taken=actual,quantile=quantile,page=page0,fixed=sorted(fixed),original=active,paths=tails(prev))
    return events if actual==original_index else sounds[actual]
def commit(p,i,notes):
    e=p.env;s=e.sl[i];v=p.log[-1]
    f=heard(s.b,notes,p.a,p.b)
    v['observed24']=asdict(f)
    plan=v.get('choice24')
    if plan:
        # A real finger correction supersedes everything in the proposal.
        m=plan['target'];phase,keys,t=state(f,m);j=plan['taken']
        option=plan['options'][j]
        plan['accepted']=dict(phase=phase,keys=keys,at=t[1] if t else None,
                 matched=(keys==option['group']and phase==option['phase']and f.keys==option['held']))
    p.heard24=(p.heard24+(f,))[-obs.DEPTH:] if len(e.parts[s.event])==1 else ()

def mobile(p,i):
    """Optional emergency for a fully exhausted position search.

    An explicitly sounded moving line keeps its exact key and deadline.
    Its numerical order within the grip may change. Do not transpose the
    passage or replace a promised arrival. This rule has no fitted weights.
    """
    e=p.env
    if (not i or not p.due or p.promised21 or p.force21.get(i) or e.enter[i]or e.carry[i]
        or p.log[-1].get('moving_arrival') or i+1 not in e.board.falls):return None
    s,t=e.sl[i:i+2];line=p.log[-2];r,m=p.due
    if s.event==t.event or t.role!='4' or t.degrees[4]not in s.pcs:return None
    if (line['action']!='bind' or line.get('rank')!=r or len(line['keys'])<2 or
        line['keys'][-1]!=m or line['onsets'][-1]!=p.a or m%12 not in s.pcs):return None
    origin=line['grip'][r];last=line['keys'][-2];on=line['onsets'][-2]
    if abs(m-last)not in (1,2) or m==last:return None
    if not any(n['m']==last and n['hand']=='R' and n['a']==on and
               0<=p.a-n['u']<=55 for n in p.kb.notes):return None
    if p.kb.down(m,p.a):return None
    record=dict(pitch=m,previous_rank=r,origin=origin,previous=last,at=p.a,mechanical=True)
    p.log[-1]['moving_arrival']=record
    options=e.board.options(p,i)
    if not options[0].any():
        del p.log[-1]['moving_arrival']
        return None
    for j,c in enumerate(options[0]):
        if c:
            keys=e.board.positions[i][j]
            assert m in keys and keys[r]!=m
    return options
