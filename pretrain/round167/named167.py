"""Remember relative attacks of the named statement, separate from the hand at the last cut."""
from r029.join29 import require

def validate(state):
    """Check the optional recall extension on the ordinary, digest-checked continuation."""
    if 'strains'not in state:return
    packet=state['strains']
    require(type(packet)is dict,'Invalid strains')
    if not ({'recall','focus'}&packet.keys()):return  # legacy summaries carry no attack record
    from r106 import form106
    heard=packet.get('heard')
    recall=packet.get('recall')
    label=packet.get('focus')
    require(type(heard)is dict and type(recall)is dict and bool(heard)
        and heard.keys()==recall.keys() and type(label)is str and bool(label),'Incomplete named history')
    previous=form106.validate(state)
    require(bool(previous)==(label in heard),'Wrong named return')
    for name,record in recall.items():
        require(type(name)is str and bool(name)and type(record)is dict and set(record)=={'ticks','keys'},
                'Invalid named performance')
        summary=form106.validate(dict(form106=heard[name]))
        # A terminal close can change only the adapter's effective score identity.
        if name==label:require(previous['past']==summary['past'],'Wrong earlier statement')
        size=record['ticks'];rows=record['keys']
        require(type(size)is int and size>0 and type(rows)is list,'Invalid named span')
        total=0;last=None
        for pair in rows:
            require(type(pair)is list and len(pair)==2 and all(type(x)is int for x in pair)
                    and 0<=pair[0]<size and 0<=pair[1]<128 and (last is None or last<pair),
                    'Invalid named key')
            total+=pair[1];last=pair
        require((round(total/len(rows))if rows else 0)==summary['past'][-1][3],
                'Named attacks and previous register disagree')

def contacts(body,duration,offset,width):
    """Never supply the last episode as a stand-in for the requested return."""
    if 'strains'in body:
        packet=body['strains']
        record=packet.get('recall',{}).get(packet.get('focus'))
        if not record or record['ticks']!=duration:return []
        return [(t-offset,m)for t,m in record['keys']if offset<=t<offset+width]
    hand=body['physical']
    start=body['starts'][-1]
    if hand['cut']-start!=duration:return []
    left=start+offset
    return [(q['tick']-left,q['pitch'])for q in hand['rows']
            if q['track']==2 and left<=q['tick']<left+width]
