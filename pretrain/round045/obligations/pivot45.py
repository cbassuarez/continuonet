"""One unplayed preparation inversion and a protected third for a short written arrival."""
from contextlib import contextmanager
from unittest.mock import patch
from collections import Counter


def lead_in(e,j,protect,report):
    import cadence9
    from r044 import back44
    ctx=back44._active.get()
    i=j+1
    if j<=0 or not ctx or i not in ctx[0]:return
    y,z=ctx[0][i]
    root=e.sl[i+1].b%12
    third=(e.sl[i+1].degrees[3]-root)%12
    if third not in (3,4):return
    step={0:0,third:5-third,7:3}
    if {(m-root)%12 for m in y}!=set(step):return
    x=tuple(m+step[(m-root)%12] for m in y)
    path=e.path[:i]+[x,y,z]+e.path[i+3:]
    _,_,_,proof=protect(e.sl,path)
    if not proof['parallels'] or any(t[:2]!=[j,i] for t in proof['parallels']):return
    if proof['unprepared'] or any(t[-1] is None for t in proof['required_motion']):return
    layers,edges,_=e.graph
    old=e.path[j]
    log=dict(slot=j,from_grip=old,target=x,parallels=proof['parallels'],skip=Counter())
    report.append(log)
    def pc(q):return {m%12 for m in q}
    def key(q):return (-len(set(q)&set(old)),sum(abs(m-n) for m,n in zip(q,old)),q)
    def marks(p):
        return {(k,*r) for k in (j-1,j) for r in cadence9.motions(e.sl[k],e.sl[k+1],p[k],p[k+1])}
    for q in sorted(layers[j],key=key):
        if q==old or pc(q)!=pc(old):
            log['skip']['pc or same']+=1
            continue
        path[j]=q
        if any(path[k] not in layers[k] for k in range(j,j+4)) or any(
             edges[k][layers[k].index(path[k]),layers[k+1].index(path[k+1])]<=0
             for k in range(j-1,min(j+4,len(path)-1))):
            log['skip']['edge']+=1
            continue
        enter,leave,carry,cp=protect(e.sl,path)
        if cp['parallels'] or cp['unprepared'] or any(t[-1] is None for t in cp['required_motion']):
            log['skip']['counterpoint']+=1
            continue
        if (e.enter[j]!=enter[j] or e.carry[j]!=carry[j] or e.leave[j-1]!=leave[j-1]
                or not marks(e.path)<=marks(path)
                or cp['required_motion']!=proof['required_motion']):
            log['skip']['obligation']+=1
            continue
        log['selected']=q
        e.path,e.cp=path,cp
        for k in range(j,min(j+5,len(path))):
            e.enter[k],e.leave[k],e.carry[k]=enter[k],leave[k],carry[k]
        return


@contextmanager
def earlier(report):
    import voice15
    native=voice15.Player.prepare
    def prepare(p,i,protect):
        native(p,i,protect)
        lead_in(p.env,i,protect,report)
    with patch.object(voice15.Player,'prepare',prepare):yield


@contextmanager
def short_arrival(report):
    from r028 import ground28
    native=ground28.schedule
    hold=ground28.reserve
    def reserve(e,i,row,protect):
        held=hold(e,i,row,protect)
        s=e.sl[i+1]
        if s.d<=.5:
            third,=[m for m in e.path[i+1] if m%12==s.degrees[3]]
            if third not in e.carry[i+1] and third not in e.enter[i+1]:
                e.enter[i+1].add(third)
                report.append(dict(slot=i+1,third=third))
        return held
    @contextmanager
    def schedule(base,required):
        if 'round024' in base:
            with patch.object(ground28,'reserve',reserve),native(base,required):yield
        else:
            with native(base,required):yield
    with patch.object(ground28,'schedule',schedule):yield
