"""Assign a free figure to a section. A written obligation can divide its motion."""
from . import form106 as form
from r042 import memory42

def runs(allowed):
    start=None
    for j in sorted(allowed):
        if start is None:start=j
        elif j!=last+1:
            yield start,last+1
            start=j
        last=j
    if start is not None:yield start,last+1

def windows(p,a,b,blocked):
    rows=zip(p['structure'],p['voicelines'],strict=True)
    clear=set()
    for s,v in rows:
        j=s['event']
        if (not a<=j<b or j in blocked or v['slot']in p['round024']['omit']or s['part']
                or s['role']not in ('_','53','6')or s['d']!=p['bass'][j][2]
                or s['d']*p['trajectory'][j]['mpb']<660000):continue
        # A bind from the previous unrolled line is conditional on playing it.
        # A wave can remove the bind. The native guard checks each new grip again.
        if v.get('open106') or (j-1 in clear and v.get('prior')):clear.add(j)
    return list(runs(clear))

def option(p,a,b,openings):
    bar=form.ticks(p['meter'])
    length=form.at(p,b)-form.at(p,a)
    if length<2*bar:return
    segments=[]
    for i,j in openings:
        lo,hi=max(i,a),min(j,b)
        if lo>=hi or (hi-lo<2 and lo!=a):continue
        if form.at(p,hi)-form.at(p,lo)<bar:continue
        segments.append([lo,hi])
    if not segments or max(y-x for x,y in segments)<2:return
    # A one-chord opening is a head only when the figure returns promptly.
    if segments[0][1]-segments[0][0]==1 and form.at(p,segments[1][0])-form.at(p,segments[0][1])>2*bar:
        segments.pop(0)
    moved=sum(form.at(p,y)-form.at(p,x)for x,y in segments)
    n=sum(y-x for x,y in segments)
    min_events=2 if length<=4*bar else 3
    if n<min_events or moved*5<length*2 or moved<min(2*bar,length*.7):return
    if len({p['bass'][j][0] for lo,hi in segments for j in range(lo,hi)})<2:return
    seconds=sum(p['bass'][j][2]*p['trajectory'][j]['mpb']/1e6 for lo,hi in segments for j in range(lo,hi))
    if seconds<2.7:return
    return dict(event=segments[0][0],count=segments[-1][1]-segments[0][0],runs106=segments,
        section106=[a,b],written106=moved,clock='free',bridge=None)

def pool(p,a,b,seq,blocked):
    ready=windows(p,a,b,blocked)
    edges=form.bounds(p,a,b,seq)
    whole=option(p,a,b,ready)
    parts=[]
    if len(edges)>2:
        for left,right in zip(edges,edges[1:]):
            d=option(p,left,right,ready)
            if d and (not whole or whole['runs106']!=d['runs106']):parts.append(d)
    return whole,parts

def choose(p,request,u,v,w,kind):
    """The probability belongs to a statement, never to individual bass notes."""
    seq=form.words(p)
    trace=p['round024']
    if trace['florid']<.5:return
    prior=form.past(request)
    keep=(request or {}).get('keep')
    blocked=memory42.protected(p)
    for n,(a,b)in enumerate(form.statements(p,keep)):
        if b-a<3:continue
        if n:
            import numpy as np
            u,v,w=np.random.default_rng([p['seed'],10603,n]).random(3)
        key=form.identity(p,a,b,seq)
        past=prior['past'] if prior.get('score')==key else []
        # A true repeat is less likely to be given two consecutive waves.
        chance=.18 if not past and not n else .29
        if past and not n:
            if past[-1][0]:chance=.025
            elif any(z[0]for z in past[-3:]):chance=.12
            elif len(past)>=4:chance=.39
        if u>=chance*trace['florid']:continue
        whole,parts=pool(p,a,b,seq,blocked)
        if not (whole or parts):continue
        if whole and (not parts or w<.66):d=whole
        else:d=parts[min(len(parts)-1,int(v*len(parts)))]
        # Each run may have its own entrance. Try just one actual crossing.
        if u<.069:
            slots={s['event']:s for s in p['structure']if not s['part']}
            for x,y in d['runs106']:
                if y-x<2:continue
                first,second=slots[x],slots[x+1]
                if (not second['beat'] and first['b']!=second['b'] and
                        set(first['voicing'])&set(second['voicing'])):
                    d.update(bridge='neighbor'if u<.035 else 'repeat',bridgeAt106=x)
                    break
        return dict(d,mode=kind,probability106=round(chance*trace['florid'],6),history106=len(past))
    return None

def portions(flow):
    if 'runs106'not in flow:return [flow]
    return [dict(flow,event=a,count=b-a,bridge=flow['bridge']if a==flow.get('bridgeAt106')else None)
            for a,b in flow['runs106']]

def locate(flow,j):
    if not flow or 'runs106'not in flow:return flow
    return next((q for q in portions(flow)if q['event']<=j<q['event']+q['count']),None)

def aggregate(flow,played):
    if len(played)==1:return played[0]
    return dict(flow,seam=next((x['seam']for x in played if x['seam']),None),span=sum(x['span']for x in played),
        gaps=[min(x['gaps'][0]for x in played),max(x['gaps'][1]for x in played)],
        **{key:sum(x[key]for x in played)for key in ('attacks','groups','joined')})
