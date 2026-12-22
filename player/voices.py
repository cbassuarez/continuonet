"""Feasible grip vocabulary, pitch obligations and post-generation checks."""
from functools import lru_cache
from itertools import combinations
def targets(a,b):
    # Linear obligations, including the same harmony in a new bass octave.
    same=(b.b-a.b)%12==0
    wanted=[]
    for p,q in [(4,3),(7,6),(9,8),(6,5)]:
        if same and p in a.degrees and q in b.degrees and p not in b.degrees:
            x=a.degrees[p];y=b.degrees[q]
            if (x-y)%12 in (1,2):wanted.append((x,y))
    if a.role=='7' and (b.b-a.b)%12==5 and 3 in b.degrees and a.degrees.get(7) is not None:
        x=a.degrees[7];y=b.degrees[3]
        if (x-y)%12 in (1,2):wanted.append((x,y))
    return wanted

def parallel(a,b,u,v):
    old=(a.b,)+u;new=(b.b,)+v
    return [(i,j) for i,j in combinations(range(4),2)
        if (new[i]-old[i])*(new[j]-old[j])>0 and
        (old[j]-old[i])%12==(new[j]-new[i])%12 and (new[j]-new[i])%12 in (0,7)]

@lru_cache(None)
def layouts(b,basic,must,role,allow6):
    out=[];base=set(basic)
    for u in combinations([p for p in range(max(49,b+1),85) if p%12 in base or (allow6 is not None and p%12==allow6)],3):
        if u[-1]-u[0]>12 or max(u[1]-u[0],u[2]-u[1])>9:continue
        pc=set(n%12 for n in u)
        if not pc.issuperset(must):continue
        if pc==base:penalty=0
        elif role=='7' and allow6 is not None and pc==base-{(b+7)%12}|{b%12}:penalty=.8
        elif role=='6' and base-{b%12}==pc:penalty=.21
        elif role in ('53','_') and len(pc)==2 and b%12 in pc and any((p-b)%12 in (3,4) for p in pc):penalty=2.8
        elif role=='7' and len(pc)==2 and any((p-b)%12 in (10,11) for p in pc) and any((p-b)%12 in (3,4) for p in pc):penalty=3.2
        elif role=='_' and allow6 in pc and b%12 in pc and len(pc)==3 and any((p-b)%12 in (3,4) for p in pc):penalty=1.68
        else:continue
        out.append((u,penalty+.018*max(0,57-u[0])**2+.07*max(0,u[-1]-u[0]-10)**2))
    if not out:raise ValueError(f'No 3-key grip found over MIDI {b} with pitch classes {must}')
    return out

def prepared_key(before,now,rank,pitch):
    """A unison in a three-slot guide is only one key on the keyboard.

    If two slots converge there, the preparing slot can differ from the
    resolving slot. The hand must still keep that exact key depressed.
    """
    return now[rank]==pitch and any(x==pitch==y for x,y in zip(before,now))

def audit(slots,path,held=None):
    stats=dict(parallels=[],moves=[],required_motion=[],unprepared=[],cross_cycle=[])
    for i in range(1,len(slots)):
        a,b=slots[i-1:i+1];u,v=path[i-1:i+1]
        for pair in parallel(a,b,u,v):stats['parallels'].append([i-1,i,*pair])
        stats['moves'].extend(abs(y-x) for x,y in zip(u,v))
        if b.cycle!=a.cycle:stats['cross_cycle'].append([i,abs(v[-1]-u[-1])])
        for p,q in targets(a,b):
            good=next((j for j,(x,y) in enumerate(zip(u,v)) if x%12==p and y%12==q and x-y in (1,2)),None)
            stats['required_motion'].append([i-1,i,p,q,good])
            if good is not None and (a.b-b.b)%12==0 and i>=2 and p in slots[i-2].pcs and not prepared_key(path[i-2],u,good,u[good]):
                proof=(held or {}).get(i-1)
                if not (proof and proof['slot']==i-1 and proof['pitch']==u[good]
                        and proof['third']==v[good]and proof['resolution_rank']==good):
                    stats['unprepared'].append([i-1,good])
    if held:stats['retained']=list(held.values())
    stats['mean_motion']=sum(stats['moves'])/max(1,len(stats['moves']))
    return stats
