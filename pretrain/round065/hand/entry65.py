"""An attack of the lower voice can invite several fingers to speak at once."""
from itertools import combinations
import numpy as np
from r062 import law62
from . import size65
US=960000
def choice(groups,u):
    recent=groups[-8:]
    history=''.join(str(len(g))for g in recent)
    bits=''.join(str(int(n!='1'))for n in history)
    moved=max(recent[-1])!=max(recent[-2])
    ongoing=law62.forecast(bits,moved)
    rest=size65.forecast(history,False)
    entry=size65.forecast(history,True)
    # Only the change of odds is transferred to this moving passage.
    ratio=(1/entry[0]-1)/(1/rest[0]-1)
    join=ongoing*ratio/(1-ongoing+ongoing*ratio)
    three=join*entry[2]/(1-entry[0])
    return dict(sizes=history,moved=int(moved),prior=ongoing,join=join,three=three,draw=u,
                want=3 if u<three else 2 if u<join else 1)

def positions(keys,bass,left,m,right,want):
    # Preserve the announced lead. Replace a note with its octave only if
    # the new grip can close over the keyboard and still leave the next key free.
    pcs={v%12 for v in keys}
    low=max(48,bass+3,keys[0]-7,m-12)
    high=min(84,keys[-1]+12,m+12)
    candidates=[v for v in range(low,high+1)if v not in left and v!=right
          and v%12 in pcs and v%12!=m%12]
    for count in range(want,1,-1):
        grips=[]
        for others in combinations(candidates,count-1):
            notes=sorted([m,*others])
            if len({v%12 for v in notes})!=count:continue
            if any(a+3>b for a,b in zip(notes,notes[1:])):continue
            distance=notes[-1]-notes[0]
            if distance>(8 if count==2 else 12):continue
            # First seek the original octave. Prefer a close position,
            # then the one nearest the incoming and outgoing hands.
            weight=(sum(v not in keys for v in others),distance,
                    sum(abs(q-x)for q in others for x in [left[-1],right]))
            grips.append((weight,others))
        for _,notes in sorted(grips):yield notes

def eligible(before,landing,bass,gap,delay):
    return len(before)>=3 and not landing and bass and 77<=gap<=236 and 0<=delay<=120

def first(p,i,keys,bass,times,pitches,part,previous,history,u):
    from r062 import motion62
    from r063.motor63 import clear_bass
    import grips04
    if not previous:return part,[],None
    kb=p.kb
    t=times[0];m=pitches[0];b=p.env.sl[i].b
    gap=(kb.abs(t)-previous['carry59'][2][-1])/US
    delay=(kb.abs(t)-kb.abs(p.a))/US
    struck=any(a==p.a and v==b and kind=='bass' for a,_,v,_,kind,_ in bass)
    if not eligible(history,previous.get('outgoing'),struck,gap,delay):return part,[],None
    from r054 import flow54
    flow,_=flow54.intent.get()
    cap=dict(flow.get('limit65',[])).get(p.env.sl[i].event,3)
    item=choice(history,float(u))
    item['tries']=0
    for notes in positions(keys,b,history[-1],m,pitches[1],min(item['want'],cap)):
        trial=part
        item['tries']+=1
        for v in notes:
            trial=motion62.add(kb,trial,t,v,m)
            if not trial:break
        if trial and clear_bass(p,i,trial) and grips04.feasible(p,i,bass+trial):
            return trial,list(notes),item
    return part,[],item

def check(seed,j,f,ns,s,earlier,measured,ms):
    from r029.join29 import require
    start=round(960*s['t'])
    t=f['times'][0]
    struck=any(at==start and m==s['b']and h==0 for at,u,m,h in ns)
    ok=bool(earlier and eligible(measured,f.get('incoming'),struck,ms(earlier[-1][0],t),ms(start,t)))
    item=f['entry65']
    require(ok==(item is not None),'wrong grouping opportunity')
    if not ok:return
    u=float(np.random.default_rng([seed,j,62236]).random())
    expect=choice(measured,u)
    require({k:v for k,v in item.items()if k!='tries'}==expect,'unheard block decision')
    m=f['pitches'][0]
    partners=tuple(x for a,x in f['extra62']if a==t)
    cap=dict(f.get('limit65',[])).get(j,3)
    require(cap in (1,2,3),'incorrect hand limit')
    grips=list(positions(s['voicing'],s['b'],measured[-1],m,f['pitches'][1],min(expect['want'],cap)))
    k=item['tries']
    require((0<k<=len(grips)and grips[k-1]==partners)if partners else k==len(grips),'unsupported entry grip')
    if partners:
        rows=[(at,u,x)for at,u,x,h in ns if at==t and h==2]
        require(len(rows)==len(partners)+1 and min(ms(t,u)for _,u,x in rows)>=32,'short right hand block')

def reduce_grip(played,flow):
    """Free one of the latest added fingers when a later obligation fails."""
    if not flow or played is None:return
    limits=dict(flow.get('limit65',[]))
    for s,v in reversed(list(zip(played['structure'],played['voicelines'],strict=True))):
        f=v.get('flow54')
        if not f or not f.get('entry65'):continue
        j=s['event']
        extra=sum(1 for t,_ in f['extra62']if t==f['times'][0])
        if extra and extra<limits.get(j,3):
            limits[j]=extra
            return dict(flow,limit65=sorted(limits.items()))
