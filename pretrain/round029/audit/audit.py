"""Audit all clocks, promised voices and actual events without a call to the join planner."""
from pathlib import Path
import sys,gzip,json
from collections import Counter
from itertools import combinations
from hashlib import sha256
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import capture as c
PLAYER,PATH=c.load()
import keyaudit,substitution15
Q=960
MS=Q*1000


def identity(r):
    return (r['tick'],r['end'],r['pitch'],r['track'])


def translate(r,offset):
    n=dict(r,tick=r['tick']+offset,end=r['end']+offset)
    if 'transfer' in r:
        tr=r['transfer']
        n['transfer']=dict(tr,start=tr['start']+offset,end=tr['end']+offset)
    return n


def local(p,keep,linked):
    time=keyaudit.clock(p['tempo'])
    cut=round(Q*(p['bass'][keep][1] if keep else p['length']))
    tempo=[v for v in p['tempo'] if v[0]<cut]
    frozen=[(a,min(b,cut),m,h) for a,b,m,h in p['notes'] if not keep or time(cut)-time(a)>10*MS]
    before=sorted([dict(x,end=min(cut,x['end'])) for x in p['raw_assignments']
                   if not keep or time(cut)-time(x['tick'])>10*MS],key=identity)
    assert sorted(frozen)==list(map(identity,before))
    if not linked:
        return before,tempo,cut
    info=p['join']
    assert info['keep']==keep and info['source']==p['midi']
    token=info['after']
    state=token['body']
    assert c.digest(state)==token['digest'] and state['closed']==(keep is None)
    body=state['physical']
    origin=body['cut']-cut
    assert origin in state['starts'] and origin>=0
    clock=keyaudit.clock(body['tempo'])
    assert [[t-origin,u] for t,u in body['tempo'] if t>=origin]==tempo
    emitted=sorted([translate(x,-origin) for x in body['rows'] if x['tick']>=origin],key=identity)
    assert len(emitted)==info['notes'] and list(map(identity,emitted))==sorted(frozen)
    assert sum(r!=s for r,s in zip(before,emitted,strict=True))==info['edits']
    assert all(clock(t+origin)-clock(origin)==time(t) for a,b,_,_ in frozen for t in (a,b))
    assert keyaudit.scan(sorted(frozen),tempo,Q)['passed']
    assert substitution15.verify(sorted(frozen),tempo,Q,emitted)
    return emitted,tempo,cut


def timeline(left,right,wait):
    # Express the pause on an independent clock at two ticks per millisecond.
    a,t,cut=left
    b,v,length=right
    start=cut+2*wait
    tempos=t+([[cut,480000]] if wait else [])+[[k+start,u] for k,u in v]
    joined=a+[translate(r,start) for r in b]
    clock=keyaudit.clock(tempos)
    t0=keyaudit.clock(t)
    assert clock(start)-t0(cut)==wait*MS
    for rows,time,offset,origin,merged in [
            (a,t0,0,0,joined[:len(a)]),(b,keyaudit.clock(v),start,t0(cut)+wait*MS,joined[len(a):])]:
        for n,r in zip(rows,merged,strict=True):
            assert translate(r,-offset)==n
            points=[n['tick'],n['end']]
            if 'transfer' in n:
                points.extend((n['transfer']['start'],n['transfer']['end']))
            assert all(clock(k+offset)==origin+time(k) for k in points)
    notes=sorted(map(identity,joined))
    scan=keyaudit.scan(notes,tempos,Q)
    valid=substitution15.verify(notes,tempos,Q,joined)
    return dict(keys=scan['passed'],fingers=valid,violations=len(scan['violations']),pause_ms=wait,
                contacts=len(joined),previous=len(a),transfers=sum('transfer'in r for r in joined),
                duration_ms=clock(start+length)/MS,hash=c.digest([joined,tempos]))


def promises(p,j):
    slots=p['structure']
    out=[]
    for a,b,pc,dest,r in p['counterpoint']['required_motion']:
        if b==j:
            out.append(('resolution',r,slots[a]['voicing'][r],slots[b]['voicing'][r]))
    for cad in p['cadences']:
        if cad['arrival']==j:
            out.extend(tuple(v) for v in cad['motions'])
    if j<len(slots):
        line=p['voices'][j-1]
        if line['action']=='bind':
            out.append(('bind',line['rank'],line['keys'][-2],line['keys'][-1]))
    return out


def parallel(x,y):
    a=[x['b']]+x['voicing']
    b=[y['b']]+y['voicing']
    return [[i,j] for i,j in combinations(range(4),2) if (a[j]-a[i])%12 in (0,7) and
            (a[j]-a[i])%12==(b[j]-b[i])%12 and (b[i]-a[i])*(b[j]-a[j])>0]


def boundary(p,q,left,right,keep,linked):
    j=next(i for i,s in enumerate(p['structure']) if s['event']==keep)
    x,y=p['structure'][j-1],q['structure'][0]
    a,t,cut=left
    b,v,end=right
    entered={n['pitch'] for n in b if n['track']==2 and n['tick']==0}
    released={n['pitch'] for n in a if n['track']==2 and n['end']==cut}
    due=promises(p,j)
    owed=sorted([list(t) for t in {(r,n) for _,r,m,n in due}])
    if linked:
        prev=p['join']['after']
        assert prev['body']['last']['grip']==x['voicing'] and prev['body']['owed']==owed
        assert q['join']['resolved']==owed and q['join']['before']==prev['digest']
    paid=[]
    for kind,r,m,n in due:
        old=p['voices'][j-1]['voices']
        new=q['voices'][0]['voices']
        tail=old[r][-1] if old and old[r] else None
        release=tail[-1] if kind=='bind' and tail and tail[0]==m else cut
        source=[ranks for start,stop,k,h,ranks,_ in p['proof'] if h==2 and k==m and start<release<=stop]
        target=[ranks for start,stop,k,h,ranks,_ in q['proof'] if h==2 and k==n and start==0]
        rank='v'+str(r)
        paid.append(dict(role=kind,rank=r,src=m,dst=n,release=m in released,attack=n in entered,
                   source_guide=x['voicing'][r]==m,guide=y['voicing'][r]==n,
                   source_rank=any(rank in who for who in source),target_rank=any(rank in who for who in target),
                   source_projection=bool(old and any(k==m and a<release<=u for k,a,u in old[r])),
                   source_key=any(z['track']==2 and z['pitch']==m and z['end']==release for z in a),
                   early_release_ticks=cut-release,
                   clearance_ms=(keyaudit.clock(t)(cut)-keyaudit.clock(t)(release))/MS+
                                (q['join']['pause_ms'] if linked else 0),
                   target_projection=bool(new and any(k==n and a==0 for k,a,u in new[r])),
                   ambiguous=any(len(who)>1 for who in source+target)))
    return dict(parallel=parallel(x,y),owed=owed,motions=paid,source=x['voicing'],entrance=y['voicing'],
                total_motion=sum(abs(k-h) for k,h in zip(x['voicing'],y['voicing'])),
                upper_absent_at_cut=[k for k in x['voicing'] if k not in released])


def sevenths(p,section):
    rows,_,cut=section
    keys=[identity(n) for n in rows]
    slots=p['structure']
    result=[]
    for i,(a,b) in enumerate(zip(slots,slots[1:])):
        start,join,end=round(Q*a['t']),round(Q*b['t']),round(Q*(b['t']+b['d']))
        if join>=cut or set(a['degrees'])!={'7','6','3'} or set(b['degrees'])!={'8','5','3'}:
            continue
        assert end<=cut
        root=b['b']%12
        third=b['degrees']['3']
        held=[k for t,u,k,h in keys if h==2 and k%12==root and t<join<u]
        faults=[]
        if not held:
            faults.append('held seventh')
        if not any(t==join and k==b['b'] and h==0 for t,u,k,h in keys):
            faults.append('root in bass')
        heard={k%12 for t,u,k,h in keys if h==2 and t<=join+(end-join)//5<u}
        if third not in heard or (root+7-third+root)%12 in heard:
            faults.append('arrival third')
        def covered(m,t,u):
            return sum(max(0,min(z,u)-max(s,t)) for s,z,k,h in keys if h==2 and k==m)*5>=u-t
        for name,pc,to in [('third line',a['degrees']['3'],third),('sixth line',a['degrees']['6'],b['degrees']['5'])]:
            if not any(m%12==pc and n%12==to and m-n in (1,2,3) and
                       covered(m,start,join) and covered(n,join,end) for m,n in zip(a['voicing'],b['voicing'])):
                faults.append(name)
        reported=next(x['faults'] for x in p['approaches'] if x['slot']==i)
        same=[rank for rank,(m,n) in enumerate(zip(a['voicing'],b['voicing'])) if m==n and m in held]
        result.append(dict(slot=i,event=b['event'],held=held,same_rank=same,
                           faults=faults,agrees=sorted(faults)==sorted(reported)))
    return result


def changes(x,y,before,after):
    assert all(x[k]==y[k] for k in ('seed','instrument','key','meter','bass'))
    a,t,_=before
    b,v,_=after
    old=keyaudit.clock(t)
    new=keyaudit.clock(v)
    out=dict(midi=x['midi']!=y['midi'],tempo=t!=v,registration=x['registration']!=y['registration'],
             grip=[i for i,(s,u) in enumerate(zip(x['structure'],y['structure'],strict=True))
                   if s['voicing']!=u['voicing']],unresolved=y['summary']['unresolved_exact'],
             unprepared=y['counterpoint']['unprepared'],parallels=y['counterpoint']['parallels'])
    for name,h in [('bass',0),('extra',1),('right',2)]:
        first=[n for n in a if n['track']==h]
        last=[n for n in b if n['track']==h]
        def field(rows,k):
            return [n[k] for n in rows]
        delta={k:field(first,k)!=field(last,k) for k in ('pitch','tick','end','finger')}
        delta['total']=[len(first),len(last)]
        delta['absolute']=[[old(n['tick']),old(n['end'])] for n in first]!=[[new(n['tick']),new(n['end'])] for n in last]
        if not delta['pitch'] and first:
            delta['max_ms']=max(abs(old(i[k])-new(j[k])) for i,j in zip(first,last) for k in ('tick','end'))/MS
            delta['max_tick']=max(abs(i[k]-j[k]) for i,j in zip(first,last) for k in ('tick','end'))
        out[name]=delta
    return out


def examine(item):
    x,y,p,q=(item[k] for k in ('first','reference','base','candidate'))
    keep=item['keep']
    out=dict(name=item['name'],index=item['index'])
    if any(z is None or 'failure' in z for z in (x,y,p,q)):
        return dict(out,failures=[z['failure'] for z in (x,y,p,q) if z and 'failure'in z])
    out.update(seed=x['seed'],incoming=y['seed'],instrument=x['instrument'],mode=q['join']['mode'])
    assert x['midi']==p['join']['original'] and y['midi']==q['join']['original']
    assert p['join']['pause_ms']==0 and 0<=q['join']['pause_ms']<=80
    old=local(x,keep,False),local(y,None,False)
    merged=local(p,keep,True),local(q,None,True)
    for tag,first,next_,parts,linked,wait in [('reference',x,y,old,False,0),('joined',p,q,merged,True,q['join']['pause_ms'])]:
        report=timeline(*parts,wait)
        out[tag]=dict(report,boundary=boundary(first,next_,*parts,keep,linked),
                      sevenths=sevenths(first,parts[0])+sevenths(next_,parts[1]))
    out['first_edits']=p['join']['edits']
    out['second_edits']=q['join']['edits']
    out['first_changed']=changes(x,p,old[0],merged[0])
    out['changed']=changes(y,q,old[1],merged[1])
    return out


def main():
    body=json.loads(gzip.decompress(PATH.read_bytes()))
    assert body['player']==PLAYER and body['source']==c.LOCK and body['live']==c.LIVE
    rows=[examine(item) for item in body['rows']]
    print(Counter(r.get('mode','declined') for r in rows))
    out=dict(player=PLAYER,source=sha256(PATH.read_bytes()).hexdigest(),rows=rows)
    (c.OUT/(PLAYER[:12]+'-audit.json')).write_text(json.dumps(out,indent=1,allow_nan=False)+'\n')


if __name__=='__main__':
    main()
