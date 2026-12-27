"""Rehearse the preceding 763 grip from a real V–i handoff, through the ordinary graph."""
from contextvars import ContextVar
from contextlib import contextmanager

_active=ContextVar('closing44',default=None)


def motions(p):
    return {(c['approach'],c['arrival'],*r) for c in p['cadential']['cadences'] for r in c['motions']}


def physical(p,motion):
    i,j,role,rank,m,n=motion
    target=round(960*p['structure'][j]['t'])
    rows=p['fingering']['assignments']
    return (any(r['track']==2 and r['pitch']==m and r['end']==target for r in rows) and
            any(r['track']==2 and r['pitch']==n and r['tick']==target for r in rows))


def promises(first,required):
    return {x for x in motions(first) if x[0]-1 in required and x[0]+1==x[1] and physical(first,x)}


def lost(p,wanted):
    marks=motions(p)
    return sorted(x for x in wanted if x not in marks or not physical(p,x))


@contextmanager
def preserve(first,missing):
    slots={m[0]-1 for m in missing}
    targets={i:tuple(tuple(s['voicing']) for s in first['structure'][i+1:i+3]) for i in slots}
    reasons=[]
    token=_active.set((targets,reasons))
    try:yield reasons
    finally:_active.reset(token)


def plan(e,i,row,protect):
    ctx=_active.get()
    if not ctx or i not in ctx[0]:return
    # Work backwards from the old degree, rank and register. Each voice
    # has one legal source interval, always relative to the new bass.
    y,z=ctx[0][i]
    root=row['local_pc']
    third=4 if row['degree']=='V' else 3
    steps={0:0,third:5-third,7:3}
    if {(m-root)%12 for m in y}!=set(steps):
        raise ValueError('Incomplete dominant grip')
    x=tuple(m+steps[(m-root)%12] for m in y)
    path=e.path[:i]+[x,y,z]+e.path[i+3:]
    layers,edges,_=e.graph
    def fail(why):
        ctx[1].append((i,why))
        raise ValueError(why)
    for j in range(i,i+3):
        if path[j] not in layers[j]:fail('outside grip graph')
    for j in range(max(i-1,0),min(i+3,len(path)-1)):
        if edges[j][layers[j].index(path[j]),layers[j+1].index(path[j+1])]<=0:fail('unreachable edge')
    enter,leave,carry,cp=protect(e.sl,path)
    if cp['unprepared'] or cp['parallels'] or any(r[-1] is None for r in cp['required_motion']):
        fail('counterpoint')
    if carry[i]!=e.carry[i] or not enter[i]<=e.enter[i] or i and leave[i-1]!=e.leave[i-1]:
        fail('preceding resolution')
    enter[i].update(e.enter[i])
    e.path,e.cp=path,cp
    for j in range(i,min(i+4,len(path))):
        e.enter[j],e.leave[j],e.carry[j]=enter[j],leave[j],carry[j]
