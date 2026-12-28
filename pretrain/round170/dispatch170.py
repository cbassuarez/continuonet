"""One optional solve, at the existing seed and clock, after the ordinary retry."""
from copy import deepcopy

def retry(run,args,config,result,solved,policies):
    """Use the first proposal only. Both policies supply targets/install/preserves.

    The caller has already applied the ordinary replay and space guards and
    has a fully solved result in reserve. The issued pulse and action sequence
    apply to the proposed reading. The new hand is still observed normally.
    """
    from voice15 import Blocked,parts
    import substitution15
    if (len(args)!=3 or config.get('trace')is not None or config.get('memory_trace')is not None
        or any(k.startswith('trace')for k in config['rh_options'])):return
    old=result[0];hand=old.right
    if len(hand.tempo15)!=len(args[0].score)or len(old.events128)!=len(args[0].score):return
    for policy in policies:
        spec=policy.targets(hand)
        if not spec:continue
        env=deepcopy(args[0])
        env.clock33=[mpb for tick,mpb in hand.tempo15]
        env.events128=old.events128
        policy.install(env,spec)
        try:
            candidate=run(env,*args[1:],**config)
        except (ValueError,Blocked):return
        new=candidate[0]
        if new.right.tempo15!=hand.tempo15 or new.events128!=old.events128:return
        check=substitution15.solve(parts(new.notes),new.right.tempo15,960)
        if not check['passed']:return
        if solved is None:solved=substitution15.solve(parts(old.notes),hand.tempo15,960)
        if solved['passed']and policy.preserves(old,new,spec,solved,check):return candidate,check
        return
