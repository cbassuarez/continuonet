"""Try a free finger only after the existing planner has exhausted its alternatives."""
from contextlib import nullcontext
import legacy06
from r024 import arrival24
from r043 import rehearse43
from r077 import landing77

def plan(base,packet,respond):
    if not rehearse43.fresh():return base
    t=base['round022']
    prior=t.get('arrival24',{})
    if (t.get('mode')!='cadence' or not prior.get('declined') or prior.get('source')!=t.get('sha256')
        or t.keys() & {'anticipate25','binds26','ground28'}):return base
    tried=[r for r in prior.get('refusals',())
           if not r['suppressed'] and r['reason']=='Earlier fingers required']
    if not tried:return base
    row=next((v for v in t['details']['approaches'] if v['event']==prior['event']
              and v['slot']+2==len(base['structure']) and v['family']=='retained-seventh'
              and v['faults']),None)
    if not row:return base
    retry=tried[0]['reach']
    try:
        with arrival24.retained(base,row), (arrival24.reach(base,row) if retry else nullcontext()):
            q=arrival24.handle(packet,respond)
        # Every test up to the frozen-fingers condition must still hold.
        try:arrival24.verify(base,q,row)
        except ValueError as exc:
            if str(exc)!='Earlier fingers required':return base
        else:return base
        if q['counterpoint']['required_motion']!=base['counterpoint']['required_motion']:return base
        move=landing77.prepare(base,q,row)
        if not move:return base
        from r024.physical.physical24 import analyze
        import keyaudit
        if analyze(q,keyaudit.decode(legacy06.encode(q)))['summary']['unresolved_exact']:return base
    except (ValueError,AssertionError,legacy06.Rejected):
        return base
    now=q['round022']
    now['changed']=True
    now['arrival24']=dict({k:v for k,v in prior.items() if k!='declined'},
         selected=q['structure'][-1]['voicing'],suppressed=[],reach=retry,preparation77=move)
    if 'coverage24' in t:now['coverage24']=t['coverage24']
    return q
