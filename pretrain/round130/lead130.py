"""A lead from the bass as the last entrance choice. All times remain proposals."""
from types import SimpleNamespace
from r129 import entrance129
from r029.contact import contact29

def trials(native,pending):
    for option in native:
        yield *option,None
    # Replay the smallest displacement first. Retain the earlier order on ties.
    for move,option,base,plan,need in sorted(pending,key=lambda r:r[0]):
        yield *option,(base,plan,need)

def offer(session,state,value,keep,option,portion,postponement):
    import reader
    if not state or state['owed'] or option[0] not in ('ordinary','near','thin'):return
    slots=value['structure']
    if len(slots)<3 or (keep is not None and slots[2]['event']>=keep):return
    if not entrance129.motion(SimpleNamespace(**slots[1]),SimpleNamespace(**slots[2])):return
    # The cross-boundary solver has already rejected every pause through 80 ms.
    # Query the two lower bounds separately. No schedule from this query is accepted.
    prior=state['physical']
    inc=portion(value,reader.verified29(value),keep,None)[0]
    right=contact29._hand(prior,inc,'R',159,shortest=True)
    if not right or not 80<right[0]<=159:return
    if not contact29._hand(prior,inc,'L',80,shortest=True):return
    move=right[0]-80
    plan=postponement(value,move,())
    start=[n for n in value['actions']if n['i']==0 and n['hand']=='R']
    # Only the first grip can settle. Do not drag a gesture or close a later gap.
    if not plan or not any(n['on']==0 for n in start):return
    fixed=[]
    for n in start:
        tick=round(n['on']*960)
        if n['kind'] in ('place','spread') and n['m'] in plan:
            if plan[n['m']]<=tick:return
        else:fixed.append(tick)
    if fixed and min(fixed)<=max(plan.values()):return
    ident=tuple(sorted(plan.items())),value['round024']['sha256']
    if any((tuple(sorted(r[3].items())),r[2]['round024']['sha256'])==ident for r in session):return
    session.append((move,option,value,plan,right[0]))

def confirm(request,value,outcome,only_support):
    base,plan,need=request
    only_support(base,value,plan)
    outcome['entry129']=entrance129.heard(value,outcome)
    outcome['lead130']=dict(required=need,placed=sorted(plan.items()),
                            source=base['round024']['sha256'])
