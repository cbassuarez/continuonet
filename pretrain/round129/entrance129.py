"""Try the resolution grip only after the existing entrance choices fail."""
from types import SimpleNamespace
import voices

def motion(a,b):
    return voices.targets(a,b) if a.event==b.event else []

def trials(ordinary,state,first,keep):
    for mode,pinned,extended in ordinary:
        yield mode,pinned,extended,False
    if not state:return
    s=first['structure']
    if len(s)<3 or (keep is not None and s[2]['event']>=keep):return
    if not motion(SimpleNamespace(**s[1]),SimpleNamespace(**s[2])):return
    for mode in ('near','thin'):yield mode,False,False,True

def through(player,prior,protect,layout):
    e=player.env
    if len(e.sl)<3 or not motion(e.sl[1],e.sl[2]):
        raise ValueError('Expected a resolution in the same bass event')
    # Keep all but the first three grips fixed. Each proposal must still
    # traverse the native graph and pass the full, unchanged entrance proof.
    layers,edges,_=e.graph
    path=e.path
    fixed=layers[3].index(path[3])if len(path)>3 else None
    options=[]
    for n,target in enumerate(layers[2]):
        if target==path[2]:continue
        if fixed is not None and edges[2][n,fixed]<=0:continue
        cost=sum(abs(a-b)for a,b in zip(path[2],target,strict=True))
        options.append((cost,target))
    for cost,target in sorted(options):
        e.path=path[:2]+[target]+path[3:]
        try:layout(player,prior,protect)
        except ValueError as err:
            e.path=path
            if str(err)!='No compatible entrance grip':raise
        except BaseException:
            e.path=path
            raise
        else:return
    e.path=path
    raise ValueError('No compatible entrance through the resolution')

def heard(value,result):
    """Keep an exact physical predecessor, held dissonance and same-rank step."""
    s=value['structure']
    required=motion(SimpleNamespace(**s[1]),SimpleNamespace(**s[2]))
    physical=result['after']['body']
    origin=physical['starts'][-1]
    rows=physical['physical']['rows']
    notes=[(n['tick']-origin,n['end']-origin,n['pitch'])for n in rows if n['track']==2]
    start,cut=[round(960*s[i]['t'])for i in (1,2)]
    proof=[]
    for source,destination in required:
        for a,b,u,v,j in value['counterpoint']['required_motion']:
            if (a,b,u,v)!=(1,2,source,destination)or j is None:continue
            x,y=s[1]['voicing'][j],s[2]['voicing'][j]
            if x-y not in (1,2)or x%12!=u or y%12!=v:continue
            if not any(t<start and end>=cut and m==x for t,end,m in notes):continue
            if not any(t==cut and end>cut and m==y for t,end,m in notes):continue
            proof.append([start,cut,j,x,y])
            break
        else:raise ValueError('Unheard suspension or resolution on entry')
    if not proof:raise ValueError('Missing written entrance motion')
    return proof
