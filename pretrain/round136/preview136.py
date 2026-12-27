"""A failed forecast can be reconsidered without changing a played grip."""
from unittest.mock import patch
import voice11,keyaudit
from r129 import entrance129

def options(env,j,protect):
    layers,edges,_=env.graph
    old=env.path
    def next_grips(i,prefix,indices,cost):
        if i==j+3:
            if i<len(old)and edges[i-1][indices[-1],layers[i].index(old[i])]<=0:return
            yield cost,prefix
            return
        for k,grip in enumerate(layers[i]):
            if edges[i-1][indices[-1],k]<=0:continue
            move=sum(abs(a-b)for a,b in zip(grip,old[i],strict=True))
            yield from next_grips(i+1,prefix+[grip],indices+[k],cost+move)
    source=layers[j-1].index(old[j-1])
    for cost,part in sorted(next_grips(j,[],[source],0)):
        path=old[:j]+part+old[j+3:]
        enter,leave,carry,cp=protect(env.sl,path)
        if cp['parallels']or cp['unprepared']or any(r[-1]is None for r in cp['required_motion']):continue
        if any(k not in path[0] for k in env.enter[0]):continue
        enter[0].update(env.enter[0])
        if any(enter[a]!=env.enter[a]or carry[a]!=env.carry[a]or leave[a]!=env.leave[a]for a in range(j)):continue
        if not env.enter[j].issubset(enter[j]):continue
        yield path,enter,leave,carry,cp

def retry(failure,keep,read,args,kw):
    if (type(keep)is not int or keep<1 or len(failure.args)<2 or not isinstance(failure.args[1],list)
        or not any(isinstance(r,dict)and r.get('stage')=='harmony, preparation and cadence'
                   for r in failure.args[1])):raise failure
    native=voice11.Player.prepare
    tried=[]
    def prepare(player,i,protect):
        native(player,i,protect)
        if i:return
        e=player.env
        missing=e.cp['unprepared']
        if not missing or e.cp['parallels'] or any(r[-1]is None for r in e.cp['required_motion']):return
        j=next((k for k,s in enumerate(e.sl) if s.event==keep),None)
        if not j or j+2>=len(e.sl) or any(k!=j+1 for k,_ in missing):return
        if not entrance129.motion(e.sl[j+1],e.sl[j+2]):return
        old=e.path
        for trial in options(e,j,protect):
            e.path,e.enter,e.leave,e.carry,e.cp=trial
            tried.append(dict(first=j,was=[list(u)for u in old[j:j+3]],now=[list(u)for u in e.path[j:j+3]]))
            return
    with patch.object(voice11.Player,'prepare',prepare):
        try:value=read(*args,**kw)
        except (ValueError,AssertionError):raise failure from None
    if not tried:raise failure
    return value,tried[-1]

def heard(piece,proposal,result):
    import reader
    j=proposal['first']
    ns,_,_=keyaudit.decode(reader.verified29(piece))
    sl=piece['structure']
    proof=[]
    cut,start,end=[round(960*s['t'])for s in sl[j:j+3]]
    for a,b,u,v,rank in piece['counterpoint']['required_motion']:
        if (a,b)!=(j+1,j+2):continue
        x,y=sl[a]['voicing'][rank],sl[b]['voicing'][rank]
        if (x-y in (1,2) and x%12==u and y%12==v and
            any(t<start and stop>=end and m==x and h==2 for t,stop,m,h in ns)and
            any(t==end and m==y and h==2 for t,stop,m,h in ns)):
            proof.append([start,end,rank,x,y])
        else:raise ValueError('Incomplete previewed motion')
    hand=result['after']['body']
    limit=hand['starts'][-1]+cut
    if (not proof or hand['physical']['cut']!=limit or
        any(n['tick']>=limit or n['end']>limit for n in hand['physical']['rows'])):
        raise ValueError('Invalid boundary of previewed hand')
    return dict(proposal,preview=proof)
