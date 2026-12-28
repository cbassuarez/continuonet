"""Compare two realized sweeps. Measure the time from one key to its own return."""
from pathlib import Path
from collections import Counter,defaultdict
from math import ceil
import sys,json,gzip
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path[:0]=[str(P/f'round{v}')for v in ('158','153','155','139','116')]
from inside158 import roles
from audit153 import verify,run,samples,read,digest

def source():
    return [(n,c)for n,c,m in samples('first')if m!='wave']

def packet(p,notes,tempo):
    import keyaudit
    clk=keyaudit.clock(tempo)
    fingers={(x['tick'],x['pitch']):x['finger'] for x in p['fingering']['assignments']if x['track']==2}
    data=[]
    for i,(s,v)in enumerate(zip(p['structure'],p['voicelines'],strict=True)):
        f=v.get('flow54')
        if not f or len(f['times'])<25:continue
        t,u=round(s['t']*960),round((s['t']+s['d'])*960)
        mpb=clk(t+1)-clk(t)
        assert clk(u)-clk(t)==mpb*(u-t)
        ns=[z for z in notes if z[0]<u and z[1]>t]
        rh=[(a,b,m,fingers[a,m])for a,b,m,h in ns if a>=t and h==2]
        triple=roles(s)
        assert triple and len(rh)==len(f['times'])+len(f['extra62'])
        data.append(dict(i=i,s=s['event'],a=t,b=u,bass=s['b'],roles=triple,mpb=mpb,
                   keys=rh,all=ns,grip=s['voicing'],flow=f))
    return data

def file(v):return L/f'capacity-{v}.json.gz'
def collect(v):
    wanted=read(v,'first')
    spec=run.init(v)
    import reader,keyaudit
    rows={}
    for name,c in source():
        p=reader.chains(**c)
        m=verify(p,c)['midi']
        assert m==wanted[name]['midi']
        notes,tempo,_=keyaudit.decode(reader.verified24(p))
        rows[name]=dict(midi=m,slots=packet(p,notes,tempo))
        if len(rows)%20==0:print(v,len(rows),flush=True)
    run.write(file(v),dict(archive=spec['after_sha256'],inputs=digest(source()),rows=rows))

def recorded(v):
    doc=json.loads(gzip.decompress(file(v).read_bytes()))
    assert doc['archive']==json.loads((P/f'round{v}/candidate.json').read_bytes())['after_sha256']
    assert doc['inputs']==digest(source())
    return doc['rows']
def screen(row,size):
    f=row['flow']; t=f['times']; p=f['pitches']
    extra={a for a,m in f['extra62']}
    locked={a for ch in f['ring66']for a,*_ in ch.get('edits',[])}
    state={(a,m):(u,k)for a,u,m,k in row['keys']}
    for j in range(size-1,len(t)):
        where=range(j-size+1,j+1)
        if any(t[i]in extra for i in where):continue
        keys=[p[i]for i in where]
        if len(set(keys))!=size or max(keys)-min(keys)>12:continue
        if any(m%12 not in row['roles']for m in keys):continue
        up=[x<y for x,y in zip(keys,keys[1:])]
        shape='rise'if all(up)else 'fall'if not any(up)else 'turn'
        complete={m%12 for m in keys}==set(row['roles'])
        step=row['mpb']
        need=t[j]+ceil(32*960000/step)
        lift=ceil(56*960000/step)
        first=t[j-size+1]
        current=min(state[t[i],p[i]][0]for i in where)
        why='held'
        if current<need:
            why='free'
            edits=[(t[i],p[i],*state[t[i],p[i]])for i in where if state[t[i],p[i]][0]<need]
            def hit(z):
                at=row['a']+int(z*(row['b']-row['a']))
                return any(u<=at<need for a,m,u,k in edits)
            if any(ti>t[j]and ti<need+lift and m in keys for ti,end,m,h in row['keys']):why='reset'
            elif first<t[4]or t[j]>=t[-4]or need>=t[-4]:why='edge'
            elif any(a in locked for a,m,u,k in edits):why='spoken'
            elif any(hit(z)for z in (.18,.82,.84)):why='anchor'
            elif any(ti>t[j]and ti<need+lift and any(k==h for a,m,u,k in edits)
                     for ti,end,n,h in row['keys']):why='finger'
        yield j,shape,complete,why

def compare():
    a=recorded('152');b=recorded('158')
    stats=defaultdict(Counter);gain=Counter();categories=Counter()
    for name,z in b.items():
        for old,new in zip(a[name]['slots'],z['slots'],strict=True):
            assert old['i']==new['i']and old['roles']==new['roles']
            if not new['flow'].get('move155'):continue
            categories['changed']+=1
            categories['full'if {m%12 for m in new['grip']}==set(new['roles'])else 'double']+=1
            for size in (2,3):
                before={};after={}
                for row,result,tag in ((old,before,'prior'),(new,after,'now')):
                    for j,shape,full,why in screen(row,size):
                        for k in ('all',shape,'complete'if full else 'partial'):
                            stats[f'{size}-{tag}-{k}'][why]+=1
                        result[j]=why
                for j in sorted(before.keys()|after.keys()):
                    if before.get(j)=='held'and after.get(j)!='held':
                        gain[f'{size}-lost-'+after.get(j,'shape')]+=1
                    if before.get(j)!='held'and after.get(j)=='held':
                        gain[f'{size}-new']+=1
    report=dict(stats=dict(stats),coverage=categories,differences=gain,
        hashes={v:digest(recorded(v))for v in ('152','158')})
    print(categories,gain)
    for key,z in sorted(stats.items()):
        print(key,sum(z.values()),' '.join(str(z[k])for k in ('held','free','reset','finger','edge','anchor','spoken')))
    path=D/'capacity.json'
    if path.exists():assert json.loads(path.read_bytes())==report
    else:path.write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')

if __name__=='__main__':
    if sys.argv[1]=='compare':compare()
    else:collect(sys.argv[1])
