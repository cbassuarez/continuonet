"""Exchange an interior passage of plucked supports for a two-sided ornament.

Call before committing speak122.renew's proposed group, after a successful
ordinary trial. Keep the prior first sounding keys and the unaltered next grip.
"""
from random import Random

def sites(sizes):
    """Smallest complete block worth at least four contacts ending at a given group."""
    j=0
    for k,n in enumerate(sizes):
        end=j+n;start=j
        for h in range(k-1,-1,-1):
            start-=sizes[h]
            if end-start>=4:
                yield start,end,h,k
                break
        j=end

def tones(s,grip,home):
    import cadence9,poly10
    if home<57 or home-s.b<10:return
    spell=poly10.scale(s,home,1)
    if 0 not in spell:return {}
    banned=set(s.pcs)|cadence9.excluded(s)
    # Avoid projecting a sixth over a fifth or the converse, even briefly.
    degree=5 if s.role in ('6','63') else 6
    if degree==6:banned.update(((s.b+8)%12,(s.b+9)%12))
    else:banned.add((s.b+7)%12)
    return {k:m for k,m in spell.items()if not k or (m%12 not in banned and 54<=m<=85
        and max(*grip,m)-min(*grip,m)<=12 and all(abs(m-n)>=2 for n in grip if n!=home))}

def dry(p,i,plan):
    """Estimated gaps until each chord role returns, including the lifted hand."""
    from r117 import renew117
    from keybed import MS
    kb=p.kb;s=p.env.sl[i];life=renew117.levels()
    notes=sorted([(kb.abs(t),kb.abs(u),m)for t,u,m,h,*_ in plan if h=='R']+
        [(n['onset'],n['off'],n['m'])for n in p.held if n['u']>p.a])
    out={}
    for pc in (None,*s.pcs):
        edge=kb.abs(p.a);lost=0
        for t,u,m in notes:
            if pc is not None and m%12!=pc:continue
            lost+=max(0,t-edge)
            edge=max(edge,min(u,t+life.get(m,0)*MS))
        out[pc]=(lost+max(0,kb.abs(p.b)-edge))/MS
    return out

def remains(p,i,prior,plan):
    heard=dry(p,i,plan)
    if heard[None]>prior[None]+1:return False
    return all(heard[pc]<=value+180 for pc,value in prior.items())

def substitute(p,i,trial,before,after,home,spell,sign,rng):
    # Undo complete interior groups. A held key initiated in the preceding
    # bass event is untouchable unless already renewed here.
    kept=trial[:before];later=trial[after:]
    idx={m:j for j,(_,_,m,h,_,_)in enumerate(kept)if h=='R'}
    for _,b,m,*_ in trial[before:after]:
        if m not in idx:return
        j=idx[m]
        kept[j]=(kept[j][0],b,*kept[j][2:])
    j=idx[home];a,b=kept[j][:2];kb=p.kb
    stop=next(t for t,_,m,*_ in trial[before:after][::-1]if m==home)
    # Fast outer bites surround a principal allowed to breathe.
    from r092 import room92
    lead,back,cap=room92.reference()
    air=rng.uniform(.90,1.09)
    upper=lead*air*rng.uniform(.65,.80)
    lower=back*air*rng.uniform(.57,.75)
    rest=min(cap,lead*rng.uniform(1.05,2.07))
    gaps=[upper,rest,lower]
    ons=[stop]
    for gap in gaps[::-1]:ons.insert(0,ons[0]-kb.ticks(gap))
    at=ons[0];up=at-kb.ticks(rng.uniform(.013,.024))
    if (kb.sec(up-a)<.29 or kb.sec(b-stop)<.22 or
        kb.sec(at-p.a)<.43 or kb.sec(p.b-stop)<.38 or
        any(n<stop and kb.sec(at-n)<.22 for n,_,m,h,*_ in kept if h=='R')):return
    if any(kb.sec(n-stop)<.22 for n,*_ in later):return
    # Both supporting partners must be present throughout the motion.
    for m in p.env.path[i]:
        if m==home:continue
        if m in idx:
            t,u=kept[idx[m]][:2]
            if t>up or u<stop+kb.ticks(.04):return
        elif not any(n['m']==m and n['u']>=stop+kb.ticks(.04)for n in p.held):return
    kept[j]=(a,up,*kept[j][2:])
    pitches=[spell[k]for k in (sign,0,-sign,0)]
    releases=[x-kb.ticks(rng.uniform(.007,.019))for x in ons[1:]]+[b]
    gesture=[(t,u,m,'R','practice',True)for t,u,m in zip(ons,releases,pitches,strict=True)]
    return kept+gesture+later,gesture

def attach(p,i,trial,before,after,home,neighbor,rng):
    """A lower or upper bite resolving into the existing spread or dyad.

    One pitch of a repeated pair yields to its partner. Keep the exact home
    attack in the following group. Do not disturb an incoming tied finger.
    """
    kb=p.kb
    idx=[j for j,(t,u,m,h,*_)in enumerate(trial[:before])if h=='R'and m==home]
    if not idx:return
    j=idx[-1]
    if any(m==home for _,_,m,*_ in trial[before+1:after]):return
    stop,end=trial[after][:2]
    from r092 import room92
    _,back,_=room92.reference()
    t=stop-kb.ticks(back*rng.uniform(.60,.83))
    up=t-kb.ticks(rng.uniform(.012,.023))
    if (kb.sec(up-trial[j][0])<.32 or kb.sec(p.b-stop)<.29 or kb.sec(end-stop)<.22
        or kb.sec(t-trial[before][0])<.12):return
    supports={m for a,b,m,h,*_ in trial if h=='R'and a<up and b>stop and m!=home}
    supports.update(n['m'] for n in p.held if n['u']>stop and n['m']!=home)
    if not supports:return
    if any(abs(kb.sec(a-t))<.078 for a,b,m,h,*_ in trial if h=='R' and m!=home):return
    line=trial.copy()
    line[j]=(line[j][0],up,*line[j][2:])
    lead=(t,stop-kb.ticks(rng.uniform(.007,.018)),neighbor,'R','practice',True)
    landed=(stop,end,home,'R','practice',True)
    line[after]=landed
    del line[before]
    return line+[lead],[lead,landed]

def reserve(p,i,trial,candidate,gesture,removed,groups,sign,speaking):
    # A named return can answer an earlier statement. Do not repeat the
    # identical figure in the identical place on consecutive statements.
    from r121 import phrase121
    previous=phrase121.earlier(p,i)
    if previous and all(any(m==key and abs(a-p.a-on)<=p.kb.ticks(.085)
                           for on,key in previous[1])for a,_,m,*_ in gesture):return trial
    if not hasattr(p,'proposed170'):p.proposed170={}
    payload=dict(notes=[(t,u,q)for t,u,q,*_ in gesture],replaced=removed,groups=groups,direction=sign)
    p.proposed170[i]=(p.log[-1],(p.a,p.b,tuple(trial),tuple(candidate),payload,speaking))
    return trial

def record(p,i,z,trial,candidate,gesture,dropped,sign):
    kept=[j for j in range(len(z['contacts'])) if j not in dropped]
    here=[];sizes=[];start=0
    for n in z['groups']:
        retained=sum(j in kept for j in range(start,start+n))
        if retained<n:here.append(n)
        if retained:sizes.append(retained)
        start+=n
    gone=[z['contacts'][j]for j in sorted(dropped)]
    z=z.copy()
    # The old votes describe regular returns. Do not credit them to a new line.
    z.update(contacts=[z['contacts'][j]for j in kept],lifts=[z['lifts'][j]for j in kept],
        groups=sizes,timing=[v for v in z['timing']if v['start']+v['width']<=gone[0][0]],
        answers=[a for a in z['answers']if (a[0],a[2])not in gone])
    return reserve(p,i,trial,candidate,gesture,gone,here,sign,z)

def offer(p,i,events,trial,amount):
    if amount!=1 or getattr(p,'window122',None)!=1 or trial is None:return trial
    row=p.log[-1];z=row.get('speaking');e=p.env;kb=p.kb;s=e.sl[i]
    if (not z or row.get('action')!='base' or row.get('prior') or row.get('simplified')
        or z.get('after147') or z.get('approach146')
        or e.organ or i in p.level or i in p.omit or i in p.deny15
        or p.without_time or p.clock=='off' or kb.memory.feel=='straight'
        or row.get('quiet83') or getattr(e,'retained143',None) or getattr(e,'entrance152',None)
        or i+1>=len(e.sl) or i in kb.cad.land or i in kb.cad.starts or e.score[s.event]['multi']
        or getattr(s,'approach',None) or getattr(s,'arrival',None) or s.part or getattr(s,'terminal',False)
        or e.carry[i] or e.enter[i] or e.leave[i] or s.role not in ('_','53','63','6')
        or i and e.sl[i-1].b==s.b or e.sl[i+1].b==s.b
        or any('couple170'in r for r in p.log[-4:-1])):return trial
    grip=e.path[i];sizes=z['groups'];returns=z['contacts'];base=len(events)
    if (len(grip)!=3 or not sizes or len(set(grip))!=3
        or len(returns)!=len(trial)-base or any((t,m)!=tuple(a)for (t,_,m,*_),a in zip(trial[base:],returns))
        or any(t.get('offset')for t in z['timing'])):return trial
    import grips04
    rng=Random(f'ornament/{e.seed}/{i}')
    if sum(sizes)<3 or max(sizes)<2:return trial
    baseline=dry(p,i,trial)
    choices=[]
    for lo,hi,h,k in sites(sizes):
        if max(sizes[h:k+1])<2:continue
        for t,m in returns[hi-sizes[k]:hi]:
            spell=tones(s,grip,m)
            if not spell or len(spell)<3:continue
            # Prefer an interior concentration, leaving room to ring on either side.
            closeness=abs((t-p.a)/(p.b-p.a)-.61)
            cost=closeness-.16*sizes[h:k+1].count(2)+.10*(hi-lo-4)+rng.uniform(0,.15)
            choices.append((cost,lo,hi,h,k,m,spell))
    for _,lo,hi,h,k,m,spell in sorted(choices,key=lambda x:x[0]):
        sign=1 if rng.random()<(.78 if p.school=='couperin'else .52)else -1
        q=substitute(p,i,trial,lo+base,hi+base,m,spell,sign,rng)
        if q is None:continue
        candidate,gesture=q
        if not remains(p,i,baseline,candidate)or not grips04.feasible(p,i,candidate):continue
        return record(p,i,z,trial,candidate,gesture,set(range(lo,hi)),sign)
    # The same expressive priority can cost two contacts in a thin texture.
    pairs=[];start=0
    for j,n in enumerate(sizes):
        if n>1:
            for lo in range(start,start+n):
                t,m=returns[lo];spell=tones(s,grip,m)
                if not spell or len(spell)<2:continue
                hi=next((k for k in range(start+n,len(returns)) if returns[k][1]==m),None)
                if hi is None or kb.sec(returns[hi][0]-t)>1.39:continue
                near=abs((returns[hi][0]-p.a)/(p.b-p.a)-.62)
                pairs.append((near+rng.uniform(0,.15),lo,hi,spell))
        start+=n
    for _,lo,hi,spell in sorted(pairs,key=lambda x:x[0]):
        upper=1 if rng.random()<(.69 if p.school=='couperin'else .43)else -1
        for sign in (upper,-upper):
            if sign not in spell:continue
            q=attach(p,i,trial,base+lo,base+hi,spell[0],spell[sign],rng)
            if q is None:continue
            candidate,gesture=q
            if not remains(p,i,baseline,candidate) or not grips04.feasible(p,i,candidate):continue
            return record(p,i,z,trial,candidate,gesture,{lo,hi},sign)
    return trial

def targets(hand):
    """One expressive decision per statement, chosen among dry, playable offers."""
    supported=[]
    for i,(row,spec)in getattr(hand,'proposed170',{}).items():
        if i>=len(hand.log) or hand.log[i]is not row:continue
        gesture=spec[4]
        # Prefer the combination, then a dyad answered by another dyad.
        priority=(len(gesture['notes'])==4,gesture['groups'].count(2)>=2,
                  Random(f'priority/{hand.env.seed}/{i}').random())
        supported.append((priority,i,spec))
    if supported:
        _,i,spec=max(supported)
        return {i:spec}

def install(env,spec):
    env.targets170=spec

def realize(p,i,original,spec):
    import grips04
    if i not in spec:return original
    a,b,trial,candidate,gesture,z=spec[i]
    if p.a!=a or p.b!=b or tuple(original)!=trial:return original
    plan=list(candidate)
    if not grips04.feasible(p,i,plan):return original
    row=p.log[-1]
    row['couple170']=gesture.copy()
    if z is not None:row['speaking']=z.copy()
    return plan

def propose(p,i,events,chosen):
    """Call after the ordinary speaking proposal, before the actual keybed."""
    from r122 import speak122
    e=p.env
    if hasattr(e,'targets170'):return realize(p,i,chosen,e.targets170)
    state=speak122._request.get()
    if (not state or state['level']!=1 or getattr(e,'targets169',None)
        or getattr(e,'space127',None) or i in state['fixed']):return chosen
    # A retried slot can no longer spend an earlier invitation.
    getattr(p,'proposed170',{}).pop(i,None)
    amount=getattr(p,'window122',None)
    return offer(p,i,events,chosen,amount)if amount==1 else chosen

def preserves(old,new,edits,solved,check):
    if not edits or new.right.tempo15!=old.right.tempo15 or new.events128!=old.events128:return False
    if (new.right.env.path!=old.right.env.path or old.right.deny15!=new.right.deny15 or
        old.right.early15!=new.right.early15):return False
    def fixed(kb):
        return [(n['a'],n['u'],n['m'],n['hand'],n['kind'],n['i'])for n in kb.notes
                if n['hand']!='R'or n['i']not in edits]
    if fixed(old)!=fixed(new):return False
    def prior(proof):
        def outside(x):
            return x['hand']!='R' or not any(a<=x['tick']<b for a,b,*_ in edits.values())
        return [(x['tick'],x['end'],x['pitch'],x['track'],x['finger'])for x in proof['assignments']if outside(x)]
    if prior(solved)!=prior(check):return False
    for i,(a,b,first,second,gesture,z)in edits.items():
        if new.right.log[i].get('couple170')!=gesture:return False
        exits=[]
        for kb,plan,witness in ((old,first,solved),(new,second,check)):
            seen=sorted((n['a'],min(b,n['u']),n['m'])for n in kb.notes if n['hand']=='R'and n['i']==i)
            if seen!=sorted((t,u,m)for t,u,m,h,*_ in plan if h=='R'):return False
            exits.append(sorted((n['pitch'],n['end'],n['finger'])for n in witness['assignments']
                         if n['hand']=='R'and a<=n['tick']<b and n['end']>=b))
        if exits[0]!=exits[1]:return False
    return True
