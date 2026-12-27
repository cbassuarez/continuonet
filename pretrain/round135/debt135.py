"""Use one following harmony to connect a promised key to the old register."""
from r129 import entrance129

def trials(ordinary,state,first,keep):
    yield from entrance129.trials(ordinary,state,first,keep)
    if not state or not state['owed']:return
    slots=first['structure']
    if len(slots)<5 or (keep is not None and slots[3]['event']>=keep):return
    from types import SimpleNamespace
    if not entrance129.motion(SimpleNamespace(**slots[1]),SimpleNamespace(**slots[2])):return
    for mode in ('near','thin'):
        yield mode,False,False,4

def connect(player,prior,protect,layout):
    env=player.env
    path=env.path
    layers,edges,_=env.graph
    if not prior['owed'] or len(path)<5:raise ValueError('Expected a promised note and a fixed return')
    fifth=layers[4].index(path[4])
    choices=[]
    for j,grip in enumerate(layers[3]):
        if path[3]==grip or edges[3][j,fifth]<=0:continue
        cost=sum(abs(a-b) for a,b in zip(grip,path[3],strict=True))
        choices.append((cost,grip))
    for _,grip in sorted(choices):
        env.path=path[:3]+[grip]+path[4:]
        try:
            # With the new fourth grip, the old third may itself be usable.
            try:
                if edges[2][layers[2].index(path[2]),layers[3].index(grip)]>0:
                    layout(player,prior,protect)
                    return
            except ValueError as exc:
                if str(exc)!='No compatible entrance grip':raise
            entrance129.through(player,prior,protect,layout)
            return
        except ValueError as exc:
            env.path=path
            if str(exc)!='No compatible entrance through the resolution':raise
        except BaseException:
            env.path=path
            raise
    raise ValueError('No route from the promised note to the fifth grip')

def confirm(value,state,result):
    data=result['after']['body']
    origin=data['starts'][-1]
    rows=data['physical']['rows']
    proof=[]
    for rank,key in state['owed']:
        if key!=value['structure'][0]['voicing'][rank]:raise ValueError('Lost incoming voice')
        if not any(n['tick']==origin and n['track']==2 and n['pitch']==key for n in rows):
            raise ValueError('Lost incoming note')
        proof.append([rank,key])
    if not proof:raise ValueError('No debt to carry')
    return proof
