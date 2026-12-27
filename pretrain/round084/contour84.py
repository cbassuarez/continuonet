"""Prefer an existing figure when its other fingers have to move."""
def distance(request,kind,rank,keys,bind,steps):
    """Only consider an intact diatonic figure generated in this new grip."""
    if request['kind']!=kind or request['bind']!=bool(bind):return None
    if tuple(steps)!=request['steps'] or len(keys)!=len(request['keys']):return None
    old=request['keys']
    if bind and (rank!=request['rank']or keys[-1]!=old[-1]):return None
    if any(abs(p-q)>12 for p,q in zip(old,keys,strict=True)):return None
    return (tuple(keys)!=old,rank!=request['rank'],sum(abs(p-q)for p,q in zip(old,keys)),abs(rank-request['rank']))

def division(q,candidates,gate):
    if not q or q['kind']=='quiet':return gate,None
    if q['kind']!='diminution':return 0,None
    options=[]
    for j,c in enumerate(candidates):
        rank=distance(q,'diminution',c['rank'],c['keys'],c['bind'],c['source']['steps'])
        if rank is not None:
            options.append((rank,tuple(c['attack'])!=q['nominal'],j))
    return (1,min(options)[2]) if options else (gate,None)

def ornament(q,pool):
    if not q or q['kind']in ('quiet','diminution'):return
    options=[]
    for j,(rank,shape,keys,bind,_,_,kind)in enumerate(pool):
        cost=distance(q,kind,rank,keys,bind,shape['steps'])
        if cost is not None:options.append((cost,j))
    if options:return pool[min(options)[1]]
