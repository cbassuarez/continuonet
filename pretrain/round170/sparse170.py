"""Unadmitted sparse ablations. None of these additions enter the shared policy."""
from random import Random
from couple170 import record,reserve,tones,dry,remains
def answer(p,i,z,trial,base,rng,grip):
    """A lone supported retake can be preceded by a short upper or lower bite.

    Keep the original returning key, tick, release and lift if room remains.
    This is the only extra contact. There is no displaced pair to pay for it.
    """
    import grips04
    from r092 import room92
    kb=p.kb;s=p.env.sl[i]
    baseline=dry(p,i,trial)
    _,back,_=room92.reference()
    choices=[]
    for j,(tick,m)in enumerate(z['contacts']):
        if kb.sec(p.b-tick)<.37:continue
        idx=[k for k,(t,u,q,h,*_)in enumerate(trial[:base+j]) if h=='R'and q==m]
        if not idx:continue
        spell=tones(s,grip,m)
        if not spell or len(spell)<2:continue
        choices.append((j,idx[-1],spell))
    rng.shuffle(choices)
    for j,k,spell in choices:
        came,until,*_=trial[k]
        tick,end,m,*_=trial[base+j]
        t=tick-kb.ticks(back*rng.uniform(.61,.79))
        up=min(until,t-kb.ticks(.013))
        if kb.sec(up-came)<.36 or kb.sec(end-tick)<.25:continue
        if not any(h=='R'and q!=m and a<t and b>tick for a,b,q,h,*_ in trial):continue
        if any(h=='R'and q!=m and kb.sec(abs(a-t))<.076 for a,b,q,h,*_ in trial):continue
        upper=1 if rng.random()<.63 else -1
        for sign in (upper,-upper):
            if sign not in spell:continue
            lead=(t,tick-kb.ticks(.012),spell[sign],'R','practice',True)
            candidate=trial.copy()
            candidate[k]=(came,up,*trial[k][2:])
            landed=(tick,end,m,'R','practice',True)
            candidate[base+j]=landed
            candidate.append(lead)
            if not remains(p,i,baseline,candidate)or not grips04.feasible(p,i,candidate):continue
            return record(p,i,z,trial,candidate,[lead,landed],{j},sign)
    return trial

def light(p,i,trial):
    """A short reply after an otherwise bare opening. Never reopen a masked voice."""
    from r122 import speak122
    from r092 import room92
    from r034 import commit34
    import grips04
    state=speak122._request.get()
    row=p.log[-1];e=p.env;s=e.sl[i];kb=p.kb
    if (not state or state['level']!=1 or i in state['fixed'] or not e.guarded or e.organ
        or getattr(p,'window122',None)is not None or not 1.02<kb.sec(p.b-p.a)<2.10
        or i+2>=len(e.sl) or s.part or e.score[s.event]['multi'] or e.leave[i] or e.enter[i] or e.carry[i]
        or s.role not in ('_','53','63','6') or i in kb.cad.starts or i in kb.cad.land
        or getattr(s,'hemi',0) or getattr(s,'approach',None) or getattr(s,'arrival',None)
        or getattr(s,'sixth19',None) or getattr(s,'terminal',False) or getattr(s,'to_end',False)
        or getattr(e,'retained143',None) or getattr(e,'entrance152',None)
        or i in p.omit or i in p.deny15 or i in p.level or i in p.forced or i in p.hide_rhythm
        or i in p.meter_mask or p.without_time or p.clock=='off' or kb.memory.feel=='straight'
        or i and e.sl[i-1].b==s.b or e.sl[i+1].b==s.b or any('couple170'in r for r in p.log[-4:-1])
        or row.get('action')!='base' or row.get('entry14')!='free' or row.get('prior') or row.get('simplified')
        or set(row)&{'speaking','flow54','dance119','passage113','grip04','mr04','handoff','fork','renew117','quiet83'}):return trial
    if state['keep']is not None and s.event>=state['keep']:return trial
    grip=e.path[i]
    coming=[(j,n)for j,n in enumerate(trial)if n[3]=='R']
    if not 2<=len(coming)<=3 or len(set(grip))!=3 or any(
        m not in grip or k not in ('place','spread','division') or kb.sec(t-p.a)>.26 or kb.sec(u-t)<.79
        for _,(t,u,m,_,k,_)in coming):return trial
    if any(h=='L'and k!='bass' for _,_,_,h,k,_ in trial):return trial
    held={n['m']:n['u'] for n in p.held if n['u']>p.a}
    limits=commit34.promises(p.log)
    until={**held,**{n[2]:n[1]for _,n in coming}}
    if any(m not in until for m in grip):return trial
    start=max(n[0]for _,n in coming)
    budget=kb.sec(min(until.values())-start)
    if budget<.85:return trial
    ref,back,cap=room92.reference()
    rng=Random(f'light/{e.seed}/{i}')
    # Leave the entrance and its spread intact. The cell occupies just a
    # short pocket and the prevailing harmony closes the rest of the span.
    priority=sorted(coming,key=lambda pair:rng.random()+.3*(pair[1][2]==min(grip)))
    for pair in (True,False):
        if pair and budget<1.15:continue
        for j,(a,b,m,h,k,_)in priority:
            if limits.get((a,m),0)>p.a:continue
            scale=tones(s,grip,m)
            if not scale or len(scale)<2+pair:continue
            sign=1 if rng.random()<(.70 if p.school=='couperin'else .48)else -1
            if sign not in scale:sign=-sign
            on=start+kb.ticks(budget*rng.uniform(.31,.46))
            if pair:
                durations=[ref*rng.uniform(.63,.76),back*rng.uniform(1.04,1.53),back*rng.uniform(.56,.70)]
                degrees=(sign,0,-sign,0)
            else:
                durations=[back*rng.uniform(.60,.80)]
                degrees=(sign,0)
            ons=[on]
            for d in durations:ons.append(ons[-1]+kb.ticks(d))
            if kb.sec(min(until.values())-ons[-1])<.26:continue
            stops=[t-kb.ticks(rng.uniform(.007,.015))for t in ons[1:]]+[b]
            gift=[(t,u,scale[k],'R','practice',True)for t,u,k in zip(ons,stops,degrees,strict=True)]
            new=trial.copy()
            new[j]=(a,on-kb.ticks(.012),*trial[j][2:])
            new+=gift
            if not grips04.feasible(p,i,new):continue
            return reserve(p,i,trial,new,gift,[],[],sign,None)
    return trial
