"""Finite, process-local R165 test insertion. No writes to the sealed reader."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from collections import Counter
from contextlib import contextmanager,nullcontext
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'round170'))
from unittest.mock import patch
import inspect
import bar169
stats=Counter()
@contextmanager
def rehearsal(mode='proof'):
    from r119 import dance119
    import voice15,substitution15
    trigger='    for net,trial,edits,family,after,gain in sorted(best,'
    src=inspect.getsource(dance119.play)
    assert src.count(trigger)==1
    hook='    best=bar169.propose(p,i,options,count,hist,j,w,sig,stay,f,before,best)\n'
    ns=dict(dance119.__dict__,bar169=bar169)
    exec(src.replace(trigger,hook+trigger),ns)
    native=inspect.getsource(voice15.conduct)
    marker='            if replay is not None:'
    assert native.count(marker)==1
    update="""            if replay is None and kb.right is p:
                revised=rehearse(run,args,config,result,check)
                if revised is not None:result,check=revised
"""
    scope=dict(voice15.__dict__,rehearse=rehearse)
    exec(native.replace(marker,update+marker),scope)
    earlier=bar169.earlier
    def previous(p,j,w,n,start=None):
        row=earlier(p,j,w,n,start)
        if not row or not mode.endswith('-rotate'):return row
        a=(p.a if start is None else start)-3*w-j*w
        complete=bar169.heard(p.kb,p.tempo15,a,w,3)
        return [complete[(j+k+1)%3]for k in range(n)]
    no=lambda *args:0.
    option=nullcontext()
    if mode.startswith('proof-phase'):
        import phase169
        # Compile against the live controls in the test only.
        env=phase169.alternative()
        env['earlier']=previous
        if mode.endswith('-withdraw'):env['adjustment']=no
        option=patch.multiple(bar169,propose=env['propose'],targets=env['targets'])
    with option,patch.object(dance119,'play',ns['play']),patch.object(voice15,'conduct',scope['conduct']),patch.object(bar169,'earlier',previous),patch.object(bar169,'adjustment',no if mode.endswith('-withdraw')else bar169.adjustment):
        yield
    print('solver',stats,flush=True)

def rehearse(run,args,config,result,solved):
    import voice15,substitution15
    import dispatch170
    stats['evaluated']+=1
    if bar169.targets(result[0].right):stats['tried']+=1
    revised=dispatch170.retry(run,args,config,result,solved,(bar169,))
    if revised:stats['passed']+=1
    return revised
