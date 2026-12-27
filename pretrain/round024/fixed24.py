"""Choose a compatible future fingering without rewriting a performed prefix."""
from copy import deepcopy

import fingers15 as fingers
import keyaudit
import substitution15


def constrain(base, offer, decoded, cut):
    """Return an independent witness, or None. All assignment edits are to future attacks.

    Keep an existing substitution as two pinned segments, including any planned
    change on a sustained note. Never invent a transfer to get past a bad grip.
    """
    notes, tempo, ppq = decoded
    key = lambda n:(n['tick'],n['pitch'],n['track'])
    prior={key(n):n for n in base['fingering']['assignments'] if n['tick']<cut or n['hand']=='L'}
    witness=deepcopy(offer['fingering'])
    rows=witness['assignments']
    segments=[]
    for i,n in enumerate(rows):
        a,b,p,h=n['tick'],n['end'],n['pitch'],n['track']
        locked=a<cut or h!=2
        if locked:
            old=prior.pop(key(n),None)
            if not old:
                return None
            n['finger']=old['finger']
            n.pop('transfer',None)
            if 'transfer' in old:
                n['transfer']=deepcopy(old['transfer'])
        if h!=2:
            continue
        t=n.get('transfer')
        if t:
            if not a<t['start']<t['end']<b:
                return None
            x,y=t['fingers']
            segments.extend([((a,t['end'],p,h),i,(x,)),((t['start'],b,p,h),i,(y,))])
        else:
            segments.append(((a,b,p,h),i,(n['finger'],) if locked else fingers.FINGERS))
    if prior:
        return None
    if substitution15.verify(notes,tempo,ppq,rows):
        return witness
    segments.sort()
    edges,last=fingers._graph([s[0] for s in segments],keyaudit.clock(tempo),1000*ppq,1)
    live=[]
    states={(): (0,None)}
    for j,((_,_,pitch,_),row,options) in enumerate(segments):
        keep=[k for k,i in enumerate(live) if last[i]>j]
        links=[(live.index(i),matrix) for i,matrix in edges[j] if segments[i][1]!=row]
        future={}
        for prefix,(cost,history) in states.items():
            active=tuple(prefix[k] for k in keep)
            for f in options:
                local=cost+int(f!=rows[row]['finger'])
                for k,matrix in links:
                    score=matrix[prefix[k]][f]
                    if score<0:
                        break
                    local+=score
                else:
                    state=active+(f,) if last[j]>j else active
                    if state not in future or local<future[state][0]:
                        future[state]=(local,(history,f))
        if not future:
            return None
        live=[live[k] for k in keep]
        if last[j]>j:
            live.append(j)
        states=future
    _,path=states[()]
    for _,row,opts in reversed(segments):
        path,f=path
        if len(opts)>1:
            rows[row]['finger']=f
    return witness if substitution15.verify(notes,tempo,ppq,rows) else None


def examine(base, source, offer, event):
    import legacy06
    from .physical.physical24 import analyze, guard
    decoded=keyaudit.decode(legacy06.encode(offer))
    def assess(candidate):
        return guard(source,analyze(candidate,decoded,clauses=(event,)),event,strict=True)
    check=assess(offer)
    if not check['passed'] and check['refingered']:
        # Only changes to fingers can be addressed here. A lift or hold
        # violation must be settled at proposal time, never by the witness.
        loose=guard(source,analyze(offer,decoded,clauses=(event,)),event)
        if loose['passed']:
            witness=constrain(base,offer,decoded,source['joins'][event-1]['tick'])
            if witness:
                revised=dict(offer,fingering=witness)
                new=assess(revised)
                if new['passed']:
                    new['restored']=check['refingered']
                    return revised,new
            check['fixed_search']='unavailable'
    return offer,check
