"""Check the ringing keys during a proposed inflection, before committing any grip."""
from r029.join29 import require

def obligations(piece):
    ends={(r['tick'],r['pitch']):r['end']for r in piece['fingering']['assignments']if r['track']==2}
    out={}
    for j,v in enumerate(piece['voicelines']):
        f=v.get('flow54')
        if not f:continue
        times=f['times']
        keep=set(times[:4]+times[-4:])|{t for t,m in f['extra62']}
        rows=list(zip(times,f['pitches'],strict=True))+list(map(tuple,f['extra62']))
        out[j]=(f,sorted((t,ends[t,m],m)for t,m in rows if t in keep))
    return out

def same(f,must,notes,stop):
    # A prepared neighbor is extended in the next slot. It has to reach
    # this boundary now, then pass the full join proof after the extension.
    keep={a for a,u,m in must}
    return (sorted((a,b,m)for a,b,m,*_ in notes if a in keep)==
        [(a,min(b,stop),m)for a,b,m in must])

def safe(held,p,i,bass,keys,times,line,seq,notes,contacts,path):
    from r066 import hold66
    if i not in held:return False
    f,must=held[i]
    if f['times']!=times or f['guide64']!=line or f['parts64']!=path:return False
    if any(f[k]!=contacts[k]for k in ('extra62','draws62','entry65')):return False
    played,_=hold66.play(p,i,bass,keys,times,seq,notes,contacts,f,f['incoming'],path)
    return same(f,must,played,p.b)

def prove(f):
    # Reconstruct the complete approach. The auxiliary crossing itself
    # is heard and checked again against the real bass and next onset.
    from r054 import flow54
    from r059 import free59
    pattern=f['cycle']
    require(pattern and len(pattern)in (3,4,6),'no base figure')
    keys=sorted(set(pattern))[:3]
    require(len(keys)==3 and any(tuple(pattern)==o[j:]+o[:j]for o in flow54.candidates(keys,f['mode'])
            for j in range(len(o))),'incorrect base figure')
    guide=[pattern[j%len(pattern)]for j in range(len(f['pitches']))]
    link=f['outgoing']
    if link:
        n=2 if link['kind']=='neighbor'else 1
        m=link['m']
        require(m in keys and link['kind']in ('neighbor','repeat')and
                free59.approach(guide,keys,m,n),'unprepared moving approach')
        guide[-n:]=[m,link['leftPitch']]if n==2 else [m]
    require(guide==f['guide64'],'lost moving guide')
    require(f['ranks']==''.join(str(keys.index(m))if m in keys else '-'for m in f['pitches']),
            'incorrect trace of movement')
