"""Let an ascending spread gather into a grip, without moving an onset."""
import json,math
from functools import lru_cache
from pathlib import Path
import numpy as np
from . import ring66

@lru_cache(1)
def reserve():
    return json.loads(Path(__file__).with_name('duration66.json').read_bytes())['ceilingMs']

def windows(seed,event,mpb,times,pitches,extra,incoming):
    """Plan using only the known attack sequence and the available exit."""
    gaps=[(u-t)*mpb/960000 for t,u in zip(times,times[1:])]
    groups={t:[m]for t,m in zip(times,pitches,strict=True)}
    for t,m in extra:groups[t].append(m)
    draws=np.random.default_rng([seed,event,66017]).random(len(times))
    for j in range(2,len(times)-3):
        if incoming and j==2:continue
        a,b,c=times[j-2:j+1]
        x,y,z=pitches[j-2:j+1]
        u,v=y-x,z-y
        if not(3<=u<=9 and 3<=v<=9 and z-x<12):continue
        d,e=gaps[j-2:j]
        if not(min(d,e)>=63 and d+e<=240):continue
        if any(len(groups[t])!=1 for t in [a,b,c]):continue
        p=ring66.forecast(u,v,d,e,int(j==2),int(j>2))
        # The pretraining windows require a 32 ms overlap. Leave time
        # to reset for the first of the three fingers to be needed again.
        barrier=times[-3]
        for tick in times[j+1:-3]:
            group=groups[tick]
            if (set(group)&{x,y,z} or max(z,max(group))-min(x,min(group))>12):
                barrier=tick
                break
        yield j,p,float(draws[j]),barrier

def prolong(times,pitches,unit,rule,ceiling):
    j,p,u,barrier=rule
    if u>=p:return
    stop=min(barrier-math.ceil(56*960000/unit),times[j]+round(ceiling*960000/unit))
    if (stop-times[j])*unit<32*960000:return
    return stop

def expand(notes,times,pitches,j,bound):
    changes=[];out=[]
    for row in notes:
        a,b,m,h,kind,must=row
        if a in times[j-2:j+1] and b<bound:
            changes.append((a,m,b,bound))
            row=(a,bound,m,h,kind,must)
        out.append(row)
    return out,changes

def occupies_anchor(edits,start,stop):
    """Keep the heard inventory at both history samples and the exposed voice sample."""
    width=stop-start
    ticks=[start+int(q*width)for q in (.18,.82,.84)]
    return any(a<=tick<b for t,m,a,b in edits for tick in ticks)

def play(p,i,bass,keys,times,pitches,part,contacts,request,incoming,original):
    """Check the changed grip on this very hand, including the unseen exit of the sweep."""
    from r064 import guide64
    from r063.motor63 import clear_bass
    import grips04
    seed,event=p.env.seed,p.env.sl[i].event
    kb=p.kb
    proof=[]
    if event>=request.get('dry66',event+1):return part,proof
    for candidate in windows(seed,event,kb.mpb,times,pitches,contacts['extra62'],incoming):
        j,prob,draw,barrier=candidate
        row=dict(index=j,score=prob,draw=draw,trials=[])
        proof.append(row)
        if draw>=prob:continue
        previous=None
        for index,ceiling in enumerate([reserve(),93.,34.]):
            end=prolong(times,pitches,kb.mpb,candidate,ceiling)
            if end is None:
                row['trials'].append('reset')
                break
            if end==previous:continue
            previous=end
            more,changes=expand(part,times,pitches,j,end)
            if not changes:
                row['trials'].append('held')
                break
            if occupies_anchor(changes,p.a,p.b):
                row['trials'].append('anchor')
                continue
            if guide64.voices(more,keys,p.a,p.b)!=original:
                row['trials'].append('parts')
                continue
            if not clear_bass(p,i,more)or not grips04.feasible(p,i,bass+more):
                row['trials'].append('reach')
                continue
            row.update(level=index,edits=changes)
            part=more
            break
    return part,proof

def verify(seed,event,f,ns,mpb,start,stop):
    from r029.join29 import require
    proof=f['ring66']
    seq=f['pitches'];times=f['times']
    if event>=f.get('dry66',event+1):
        require(not proof,'ungrounded release')
        return
    options=list(windows(seed,event,mpb,times,seq,f['extra62'],f['incoming']))
    require(len(proof)==len(options),'missing release decision')
    ends={(t,m):u for t,u,m,h in ns if h==2}
    for record,option in reversed(list(zip(proof,options,strict=True))):
        j,p,u,barrier=option
        require((record['index'],record['score'],record['draw'])==(j,p,u),'wrong hand forecast')
        if 'edits'not in record:continue
        require(record['edits']and not occupies_anchor(record['edits'],start,stop),'altered voice sample')
        level=record['level']
        require(level in (0,1,2)and u<p,'unsupported three-key hold')
        bound=prolong(times,seq,mpb,option,[reserve(),93.,34.][level])
        group=[(times[q],seq[q])for q in range(j-2,j+1)]
        require(bound is not None and min(ends.get(v,-1)for v in group)>=bound,'short spread')
        for t,m,a,b in record['edits']:
            require((t,m)in group and t<a<b==bound==ends[t,m],'wrong release')
            ends[t,m]=a

def shorten(played,flow):
    if not flow or played is None:return
    altered=[s['event']for s,v in zip(played['structure'],played['voicelines'],strict=True)
             if any('edits'in x for x in (v.get('flow54')or{}).get('ring66',[]))]
    if not altered:return
    limit=max(altered)if 'dry66'not in flow else flow['event']
    if limit<flow.get('dry66',flow['event']+flow['count']):
        return dict(flow,dry66=limit)
