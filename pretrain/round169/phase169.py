"""Off-line E extension. Match the existing keys and rhythm displaced by one whole beat."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import inspect
import bar169

def improves(old,edits,w,previous,before,now):
    if not old or len(old)!=len(edits):return False
    d=edits[0][3]-old[0][3]
    if abs(d)!=w:return False
    if any((m,a,u+d,t+d,b)!=tuple(z)for (m,a,u,t,b),z in zip(old,edits,strict=True)):return False
    def active(q):
        return sum(int(x==y)for a,b in zip(previous,q,strict=True)if a[1]for x,y in zip(a,b,strict=True))
    return active(now)>active(before)

def alternative():
    source=inspect.getsource(bar169.propose)
    orig="""        if net<=margin:continue
        proposals.append((net,trial,edits,family,heard,gain,bonus))
    for net,trial,edits,family,heard,gain,bonus in sorted(proposals,key=lambda x:-x[0]):"""
    new="""        extra=net-margin
        if extra>0:
            proposals.append((1,extra,trial,edits,family,heard,gain,bonus))
        elif improves(pressed,edits,w,prior,after,heard):
            difference=gain-selected[-1]
            if difference<=0 and difference+bonus>0:
                proposals.append((0,.83*(difference+bonus),trial,edits,family,heard,gain,bonus))
    for main,extra,trial,edits,family,heard,gain,bonus in sorted(proposals,key=lambda x:(-x[0],-x[1])):
        net=margin+extra"""
    assert source.count(orig)==1
    src=source.replace(orig,new).replace('        if wanted is not None and entry',"""        if not main:entry['phaseChoice']=True
        if wanted is not None and entry""")
    base=inspect.getsource(bar169.targets)
    base=base.replace("key=lambda i:out[i]['margin']","key=lambda i:('phaseChoice'not in out[i],out[i]['margin'])")
    env=dict(bar169.__dict__,improves=improves)
    exec(src+'\n'+base,env)
    return env
