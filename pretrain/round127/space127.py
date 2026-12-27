"""A single optional full-hand trial on a previously solved, reduced chord."""
from copy import deepcopy
import substitution15

def allowed(p,i):
    return i in getattr(p.env,'space127',())

def targets(p,state,problems):
    if not state or p.env.organ or not p.closing15:return ()
    # The simplification reached back to this slot. A direct conflict here
    # (or across its boundary) must not be reopened by this rule.
    bad={i for i,f in problems if isinstance(i,int)}
    candidates=[]
    for j in sorted(p.closing15):
        i=j-3
        if (i<0 or i not in p.deny15 or i in state['fixed']or i in bad or i+1 in bad
            or j not in bad or j==len(p.env.sl)-1):continue
        s=p.env.sl[i];row=p.log[i]
        if (s.d<max(4,p.env.meter)or s.part or s.role not in ('_','53','6','63')
            or p.env.score[s.event]['multi']or p.env.carry[i]or p.env.leave[i]or p.env.enter[i]
            or row.get('speaking')or row.get('action')!='base'or not row.get('simplified')
            or row.get('flow54')or row.get('passage113')or row.get('rejection')):continue
        candidates.append(i)
    return tuple(candidates)

def preserves(old,new,which):
    """Closing only the trial's small key lifts must give the original hands."""
    if (old.right.tempo15!=new.right.tempo15 or old.right.env.path!=new.right.env.path
        or old.right.deny15!=new.right.deny15 or old.right.early15!=new.right.early15):return False
    def schedule(kb):
        return {(n['a'],n['m'],n['hand']):(n['u'],n['kind'],n['i'])for n in kb.notes}
    before,trial=schedule(old),schedule(new)
    if len(before)!=len(old.notes)or len(trial)!=len(new.notes):return False
    active=False
    for i in which:
        row=new.right.log[i]
        if not row.get('speaking'):continue
        if not row.get('simplified'):return False
        s=row['speaking']
        for (t,m),(u,n)in reversed(list(zip(s['contacts'],s['lifts'],strict=True))):
            key=(t,m,'R')
            if key not in trial or n!=m or not u<t:return False
            b,kind,slot=trial.pop(key)
            if slot!=i or kind!='place':return False
            holds=[k for k,v in trial.items()if k[1:]==(m,'R')and v[0]==u]
            if len(holds)!=1:return False
            held=holds[0]
            trial[held]=(b,*trial[held][1:])
            active=True
        s['recovered']=True
    return active and before==trial

def retry(run,args,config,result,problems):
    from voice15 import parts,Blocked
    from r122 import speak122
    current=result[0]
    which=targets(current.right,speak122._request.get(),problems)
    if not which:return
    # Use the first solution without modification if even one other finger,
    # attack, release, or tempo would have to move. Do not mutate the caller's
    # environment or its diagnostic/replay buffers on the extra trial.
    if (len(args)!=3 or config.get('trace')is not None or config.get('memory_trace')is not None
        or any(k.startswith('trace')for k in config['rh_options'])):return
    env=deepcopy(args[0])
    env.space127=frozenset(which)
    try:candidate=run(env,*args[1:],**config)
    except (ValueError,Blocked):return
    new=candidate[0]
    if not preserves(current,new,which):return
    check=substitution15.solve(parts(new.notes),new.right.tempo15,960)
    if check['passed']:return candidate,check
