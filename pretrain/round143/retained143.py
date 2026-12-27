"""Read the actual release events at both ends of the seventh. No ranking inputs."""
from collections import Counter
from pathlib import Path
import sys,gzip,json
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path[:0]=[str(D),str(P/'round139')]
from listen139 import run,samples,digest,verify

def jobs(tag):
    if tag=='unseen':
        sys.path.insert(0,str(P/'round152'))
        from unseen152 import tests
        yield from tests()
    elif tag=='transfer':
        for x in samples(tag):
            if x[0].startswith('retained-'):yield x
    elif tag=='further':
        sys.path.insert(0,str(P/'round148'))
        from further148 import exercises
        yield from exercises()
    else:
        from check143 import exercises
        yield from exercises(tag)

def assess(c,w):
    import reader,keyaudit
    from r022.cadence import policy
    from r029 import join29
    from r044 import back44
    from r117 import renew117
    try:p=reader.chains(**c)
    except ValueError as e:return dict(failed=str(e)[:160])
    assert p['seed']==c['seed']
    evidence=verify(p,c)
    ns,tempo,_=keyaudit.decode(reader.verified24(p))
    slots=p['structure']
    i=next(i for i,s in enumerate(slots)if s['event']==w[0])
    a,b=slots[i-1:i+1]
    dt=p['round024']
    log=dt.get('interior143',{})
    summary=dict(midi=evidence['midi'],keys=digest(ns),clock=digest(tempo),
                 lower=digest([n for n in ns if n[3]!=2]),written=evidence['signature'],
                 directed=sorted(t for t in back44.motions(p)if back44.physical(p,t)),
                 grips=[s['voicing']for s in slots],total=len(ns),log=log)
    target=policy.target(p['key'],a,b,True)
    if target is None or target['family']!='retained-seventh':return summary
    row,=[z for z in policy.inspect(p,{b['event']:target['degree']})if z['slot']==i-1]
    try:join29.complete(p,{i-1:row},p['fingering']['assignments'])
    except ValueError as e:why=str(e)
    else:why=None
    lo,x,y=[round(v*960)for v in (a['t'],b['t'],b['t']+b['d'])]
    upper=[n for n in ns if n[3]==2 and n[0]<y and n[1]>lo]
    root=b['b']%12
    common=[n for n in upper if n[2]%12==root and n[0]<x<n[1]]
    quality=(b['degrees'][3]-root)%12
    opposite=(root+7-quality)%12
    steps={0:0,5:quality-5,10:-3}
    held=any(n[0]<x<n[1] and n[2]%12==root for n in upper)
    lines=[(m,n)for m,n in zip(a['voicing'],b['voicing'])if n-m==steps.get((m-root)%12)]
    hits=[(r,s)for r,s in lines if r!=s and
        any(u==x and k==r for t,u,k,_ in upper) and any(t==x and k==s for t,u,k,_ in upper)]
    starts=[(t,m)for t,u,m,_ in upper if t>=x]
    level=renew117.levels()
    clk=keyaudit.clock(tempo)
    def ms(t):return clk(t)/960000
    last=ms(x);gaps=[]
    for t,u,m,_ in sorted(upper):
        if u<=x:continue
        gaps.append(max(0.,ms(t)-last))
        last=max(last,min(ms(u),ms(t)+level[m]))
    gaps.append(max(0.,ms(y)-last))
    window=[v for v in upper if v[1]>x]
    wrong=sum(m%12==opposite for t,u,m,h in window)
    third=any(m%12==b['degrees'][3] and t<=x+(y-x)//5<u for t,u,m,h in window)
    actual=held and len(lines)==3 and third and why is None and not wrong
    retakes=p['voicelines'][i].get('speaking',{}).get('contacts',[])
    edges=[]
    for m,n in lines:
        if m==n:continue
        old=max((min(x,u)for t,u,k,h in upper if k==m and t<x),default=lo)
        new=min((max(t,x)for t,u,k,h in upper if k==n and u>x),default=y)
        tail=max((min(ms(u),ms(t)+level[m])for t,u,k,h in upper if k==m and t<x),default=ms(lo))
        edges.append([m,n,round(ms(x)-ms(old),2),round(ms(new)-ms(x),2),round(ms(x)-tail,2)])
    front=p['voicelines'][i-1].get('speaking',{}).get('contacts',[])
    renewed=p['voicelines'][i].get('speaking',{}).get('after147')
    if log.get('selected'):
        assert actual and len(common)==1
        if renewed:
            k,a,u,t=renewed
            assert [k,a,u]==[common[0][2],common[0][0],common[0][1]]
            assert t==min(on for on,n in retakes if n==k)
            assert any(at==t and m==k for at,stop,m,h in upper)
            assert a<x and x+(y-x)//5<u<t<y and ms(u)-ms(a)>=level[k]-2
            assert ms(u)-ms(x)>950
            if a<lo:
                earlier=log['continued149']
                assert (earlier['tick'],earlier['pitch'],earlier['end'])==(a,k,u)
                assert lo+(x-lo)//5<earlier['original']<=x
            rank=p['voicelines'][i].get('prior')
            if rank:
                assert all(n!=rank[1]for _,n in retakes)
                assert any(t==x and n==rank[1] and b>x+(y-x)//5 for t,b,n,_ in upper)
        else:assert all(m!=common[0][2]for t,m in retakes)
        if front:
            assert all(m!=common[0][2]and lo<=t<x and any(t==a and k==m for a,b,k,h in upper)for t,m in front)
    depart=p['voicelines'][i+1].get('entrance152')if i+1<len(slots)else None
    if depart:assert all(any(a==t and k==m and h==2 for a,b,k,h in ns)for m,t in depart)
    return dict(summary,front=front,renewed=renewed,depart=depart,quality=quality,common=common,degree=target['degree'],actual=actual,
                why=why,faults=row['faults'],atJoin=hits,lines=lines,wrong=wrong,third=third,
                duration=round(ms(y)-ms(x),2),weak=round(sum(gaps),2),max=round(max(gaps),2),
                attacks=len(starts),retakes=len(retakes),window=window,edges=edges,
                prefix=digest([n for n in ns if n[0]<lo]),
                gestures=[v.get('action')for v in p['voicelines'][i-1:i+1]])

def capture(v,tag):
    spec=run.init(v)
    L.mkdir(exist_ok=True,parents=True)
    inputs=list(jobs(tag));results={}
    assert inputs
    for name,c,w in inputs:
        assert name not in results and not 841000<=c['seed']<850000
        try:results[name]=assess(c,w)
        except Exception:
            print(name,c,flush=True)
            raise
        if len(results)%12==0:print(v,tag,len(results),name,flush=True)
    run.write(L/f'{v}-{tag}.json.gz',dict(source=spec['after_sha256'],requests=digest(inputs),rows=results))
    print(Counter((r.get('degree'),r.get('actual'))for r in results.values()),flush=True)

def read(v,tag):
    packet=json.loads(gzip.decompress((L/f'{v}-{tag}.json.gz').read_bytes()))
    assert packet['source']==json.loads((P/f'round{v}'/'candidate.json').read_bytes())['after_sha256']
    assert packet['requests']==digest(list(jobs(tag)))
    return packet['rows']

if __name__=='__main__':capture(*sys.argv[1:])
