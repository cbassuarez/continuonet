"""Physical supports for the local reader. No classifier for suspensions.

When a prepared fourth has no ordinary path, search two sounding keys
with the fifth on either side. Keep both contacts through their own duties.
Repeated guide coordinates are never additional keystrokes.
"""
from dataclasses import asdict
from itertools import combinations
import numpy as np
import decisions as dc,voices,texture as tx
import chains23 as model

def dyad(v,b):
    x=next((k for k in v if k%12==b.degrees.get(4)),None)
    y=next((k for k in v if k%12==b.degrees.get(5)),None)
    if x is None or y is None or len(set(v))!=2 or v.count(x)!=2:return None
    return x,y
def release(b,c,v,w):
    pair=dyad(v,b)
    if not pair:return False
    x,y=pair
    return (y in w and x not in w and dc.constraint(b,c,v,w,None)<80 and
            any(m==x and m-n in (1,2)and n%12==c.degrees.get(3) for m,n in zip(v,w)))
def permit(board,p,i,required):
    j=i+1
    if (not i or j in board.pairs23 or j not in board.falls or
        p.promised21 or p.env.enter[i] or p.env.carry[i]):return False
    a,b,c=board.sl[i:i+3];x=b.degrees.get(4);y=b.degrees.get(5)
    if (b.role!='4' or y is None or x not in a.pcs or x not in board.prepared[j]
        or b.event!=c.event or b.b!=c.b or c.degrees.get(5)!=y or
        (x,c.degrees.get(3)) not in voices.targets(b,c) or not required(b)<={x,y}):return False
    low=max(49,b.b+1+12*int(b.event in board.octaves))
    allowed=set();new={}
    for u in board.positions[i]:
        if p.due and u[p.due[0]]!=p.due[1]:continue
        for fourth in sorted(set(u)):
            if fourth<low or fourth%12!=x:continue
            for fifth in (fourth+(y-x)%12,fourth-(x-y)%12):
                if not low<=fifth<=84 or abs(fourth-fifth)>12:continue
                v=tuple(sorted((fourth,fourth,fifth)))
                if dc.constraint(a,b,u,v,None)>=80:continue
                if not any(release(b,c,v,w)and w not in board.excluded.get(j+1,()) for w in board.positions[j+1]):continue
                allowed.add((u,v))
                if v not in board.positions[j]:new[v]=board.releases(j,v)
    if not allowed:return False
    if j not in board.reduced:board.reduced[j]=board.positions[j],board.falls[j]
    board.pairs23[j]=allowed
    board.positions[j]=tuple(board.positions[j])+tuple(sorted(new))
    board.falls[j]={**board.falls[j],**new}
    board.links.pop(i,None);board.links.pop(j,None)
    return True

def prove(env,p,notes):
    """Audit the actually sustained notes, including the resolving attack."""
    verified={}
    for j,legal in env.board.pairs23.items():
        a,b,c=env.sl[j-1:j+2]
        u,v,w=env.path[j-1:j+2]
        if (u,v)not in legal:continue
        x,y=dyad(v,b)
        if not (x in u and x in env.carry[j]and y in env.carry[j+1] and release(b,c,v,w)):
            raise ValueError('Unfulfilled two-key preparation')
        t0,t1,t2=[round(960*s.t)for s in (a,b,c)]
        def spans(m):
            return [(n['a'],n['u'])for n in notes if n['hand']=='R' and n['m']==m]
        due=p.log[j-1].get('prior')
        if due and (u[due[0]]!=due[1] or sum(a0==t0 for a0,_ in spans(due[1]))!=1):
            raise ValueError('Lost bound part')
        k,z=next((r,n) for r,(m,n)in enumerate(zip(v,w)) if m==x and x-n in (1,2)and n%12==c.degrees[3])
        ax,bx=next(((s,e)for s,e in spans(x)if s<t1 and e==t2),(None,None))
        ay,by=next(((s,e)for s,e in spans(y)if s<t2<e),(None,None))
        if ax is None or ay is None or sum(s==t2 for s,e in spans(z))!=1:
            raise ValueError('Missing fourth, fifth or third')
        if any(t1<=s<t2 for s,e in spans(x)):raise ValueError('Rearticulated preparation')
        verified[j]=dict(slot=j,pitch=x,start=ax,cut=t1,release=t2,resolution_rank=k,
                        third=z,fifth=y,fifth_start=ay,fifth_end=by,prior=due,
                        supports=[sorted(set(u)),sorted(set(v)),sorted(set(w))])
    return verified


def slot(p,i):
    return tx.Written.slot(p.env.sl[i])
def candidate(p,i,u,v,required,parallels):
    """Choose from physically protected subsets of this specific guide.

    No extra candidates are added to the search. A common percentile for
    all variants prevents extra ornaments becoming extra chances to thin.
    """
    e=p.env;s=e.sl[i];a=slot(p,i);raw=tuple(sorted(set(u)))
    rec=dict(support=raw,plan=-1)
    if (p.chain23=='flex' or len(raw)!=3 or v is None or not i or
            getattr(s,'terminal',False)or getattr(s,'open_fifth',False)or
            len(e.parts[s.event])!=1 or model.identify(a,raw)!=0 or len(model.menu(a))<2):
        return None,None,rec
    prev=p.history23[-1] if p.history23 else None
    prior=p.log[-1].get('prior')
    fixed=e.carry[i]|e.enter[i]|e.leave[i]
    if prior:fixed=fixed|{prior[1]}
    if getattr(s,'approach',None) and getattr(s,'to_end',False):return None,None,rec
    retained=required(s)
    menu={0:[raw]}
    for notes in combinations(raw,2):
        label=model.identify(a,notes)
        if label<=0 or not fixed<=set(notes) or not retained<={m%12 for m in notes}:continue
        # A dropped upper part cannot take away an explicit attack, a
        # promised departure or a stable route to the next written bass.
        down=tuple(m for m in notes if p.kb.down(m,p.a))
        if prev and prev.keys and parallels(prev.b,prev.keys,s.b,notes,down):continue
        if parallels(s.b,notes,e.sl[i+1].b,tuple(sorted(set(v))),e.carry[i+1]):continue
        menu.setdefault(label,[]).append(notes)
    if len(menu)==1:return None,None,rec
    dest=slot(p,i+1)
    probs=model.distribution(a,dest,p.history23,p.chain23,menu)
    uniform=float(np.random.default_rng([p.seed,i,23109]).random())
    label=min(int(np.searchsorted(probs.cumsum(),uniform,side='right')),2)
    if label not in menu:label=max(menu)
    desired=prior[1]if prior else prev.path[-1]if prev and prev.path else None
    def continuity(keys):
        touch=sum(p.kb.down(m,p.a) for m in keys)
        proximity=min((abs(m-desired)for m in keys),default=0) if desired else 0
        return (-touch,proximity,keys[-1]-keys[0],keys)
    choices=menu[label];selected=min(choices,key=continuity)
    rec.update(support=selected,plan=label,menu=sorted(menu),p=probs.tolist(),
               percentile=uniform,protected=sorted(fixed))
    if not label:return None,None,rec
    # Keep a known moving line when it can carry on, otherwise leave the
    # main gesture generator free to use either of the selected parts.
    lead=min(selected,key=lambda m:(abs(desired-m),-m)) if desired is not None else selected[-1]
    return selected,lead,rec

def commit(p,i,duration,actual,record):
    """Accept corrected, clipped contacts only. No shadow is ever shared."""
    e=p.env;s=e.sl[i]
    state=model.hear(slot(p,i),duration,actual)
    record.update(heard=asdict(state),prior=[v.label for v in p.history23])
    if len(e.parts[s.event])!=1:
        p.history23=()
    else:
        p.history23=(p.history23+(state,))[-model.WINDOW:]
    p.log[-1]['support23']=record
