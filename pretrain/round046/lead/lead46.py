"""Look ahead to an unplayed retained seventh during an ordinary full rehearsal."""
from contextlib import contextmanager
from contextvars import ContextVar


_retry=ContextVar('lead46',default=False)


@contextmanager
def retry():
    from r043 import rehearse43
    token=_retry.set(rehearse43.fresh())
    try:yield
    finally:_retry.reset(token)


def trials(jobs,rehearse,pivots,first,required):
    """An accepted ordinary solution ends the loop before any new planning."""
    for mode,pinned in jobs:yield mode,pinned,False
    if not rehearse:return
    short_slot=any(first['structure'][i+1]['d']==.5 for i in required)
    for mode,pinned in jobs:
        if mode!='ordinary' and (pivots or (pinned and short_slot)):
            yield mode,pinned,True


def _lead(e,j,protect,targets):
    """If the sole conflict is an incoming parallel, try one earlier inversion."""
    i=j+1
    if j<=0 or i not in targets:return
    import cadence9
    y,z=targets[i]
    arrival=e.sl[i+1]
    root=arrival.b%12
    third=(arrival.degrees[3]-root)%12
    if third not in (3,4):return
    steps={0:0,third:5-third,7:3}
    if {(m-root)%12 for m in y}!=set(steps):return
    x=tuple(m+steps[(m-root)%12] for m in y)
    path=e.path[:i]+[x,y,z]+e.path[i+3:]
    proof=protect(e.sl,path)[3]
    if not proof['parallels'] or any(t[:2]!=[j,i] for t in proof['parallels']):return
    if proof['unprepared'] or any(r[-1] is None for r in proof['required_motion']):return
    layers,edges,_=e.graph
    old=e.path[j]
    def pc(q):return sorted(m%12 for m in q)
    def key(q):return (-len(set(q)&set(old)),sum(abs(m-n) for m,n in zip(q,old)),q)
    def marks(p):
        return {(k,*r) for k in (j-1,j)
                for r in cadence9.motions(e.sl[k],e.sl[k+1],p[k],p[k+1])}
    if any(path[k] not in layers[k] for k in range(i,i+3)):return
    for q in sorted(layers[j],key=key):
        if q==old or pc(q)!=pc(old):continue
        path[j]=q
        if any(edges[k][layers[k].index(path[k]),layers[k+1].index(path[k+1])]<=0
               for k in range(j-1,min(j+4,len(path)-1))):continue
        enter,leave,carry,cp=protect(e.sl,path)
        if cp['parallels'] or cp['unprepared'] or cp['required_motion']!=proof['required_motion']:
            continue
        if (e.enter[j]!=enter[j] or e.carry[j]!=carry[j] or e.leave[j-1]!=leave[j-1]
                or not marks(e.path)<=marks(path)):continue
        e.path,e.cp=path,cp
        for k in range(j,min(j+5,len(path))):
            e.enter[k],e.leave[k],e.carry[k]=enter[k],leave[k],carry[k]
        return


def prepare(player,k,protect):
    """Expose the next grip before a gesture can promise an arrival rank."""
    if not _retry.get():return
    from r044 import back44
    ctx=back44._active.get()
    if not ctx:return
    from r043 import rehearse43
    if not rehearse43.fresh():return
    e=player.env
    # Before the previous gesture chooses its bind, then after native adaptation.
    for j in (k,k+1):_lead(e,j,protect,ctx[0])
    if k+1 in ctx[0]:
        arrival=e.sl[k+2]
        root=arrival.b%12
        quality=(arrival.degrees[3]-root)%12
        if quality not in (3,4):raise ValueError('Unsupported third')
        back44.plan(e,k+1,dict(local_pc=root,degree='V' if quality==4 else 'v'),protect)


def short(base,e,i,row):
    """Reserve a fresh third on a pinned eighth-note arrival before playing."""
    if not _retry.get():return
    if 'round024' not in base or row.get('family')!='retained-seventh':return
    from r043 import rehearse43
    if not rehearse43.fresh():return
    j=i+1
    s=e.sl[j]
    if s.d!=.5 or s.b%12!=row['local_pc']:return
    if not any(m%12==s.b%12 and m in e.leave[i] for m in e.carry[j]):return
    third,=[m for m in e.path[j] if m%12==s.degrees[3]]
    if third not in e.carry[j]:e.enter[j].add(third)


def check(first,p):
    """Check each played direction and each new gesture's promised destination."""
    from r044 import back44
    wanted={x for x in back44.motions(first) if back44.physical(first,x)}
    if back44.lost(p,wanted):raise ValueError('Lost played direction')
    slots=p['structure']
    for i,j,role,rank,m,n in wanted:
        if (slots[i]['voicing'][rank],slots[j]['voicing'][rank])!=(m,n):
            raise ValueError('Changed direction rank')
    hits={(n['tick'],n['pitch']) for n in p['fingering']['assignments'] if n['track']==2}
    for i,line in enumerate(p['voicelines']):
        if not line.get('prior'):continue
        rank,m=line['prior']
        grip=slots[i]['voicing']
        if not 0<=rank<len(grip) or grip[rank]!=m or (round(960*slots[i]['t']),m) not in hits:
            raise ValueError('Changed gesture destination')
