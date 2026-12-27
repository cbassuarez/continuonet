"""Audit issued fingers at each section opening, inside its runs and on the way out."""
from collections import Counter
from pathlib import Path
from statistics import median
import gzip,sys,json
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path[:0]=[str(D),str(P/'round139')]
from exercises153 import samples
from listen139 import run,digest,verify

def longest(items):
    # Consecutive identical blocks with an arbitrary, possibly shifted start.
    n,period,at=0,0,-1
    for length in (3,4,6):
        start=0
        for i in range(length,len(items)):
            if items[i]!=items[i-length]:
                start=i-length+1
                continue
            size=i+1-start
            if size>=max(12,length*3) and size>n:
                n,period,at=size,length,start
    return n,period,at

def groups(notes,clock,window=60):
    stack=[]
    for t,u,m,h in notes:
        if not stack or clock(t)-clock(stack[-1][0])>window*960000:
            stack.append((t,[]))
        stack[-1][1].append(m)
    return [(t,tuple(sorted(p)))for t,p in stack]

def capture(c):
    import reader,keyaudit
    try:p=reader.chains(**c)
    except ValueError as e:return dict(failed=str(e)[:120])
    checked=verify(p,c)
    assert p['seed']==c['seed']
    ns,tempo,_=keyaudit.decode(reader.verified24(p))
    clk=keyaudit.clock(tempo)
    ms=lambda t,u:round((clk(u)-clk(t))/960000,3)
    hands=p['fingering']['assignments']
    fingers={(r['tick'],r['pitch']):r['finger']for r in hands if r['track']==2}
    stamp=p['round024'].get('performance54',{})
    roll=stamp.get('roll')or{}
    offered=stamp.get('wanted_roll')or{}
    voices=p['voicelines']
    windows=[]
    covered=set()
    for i,(s,row)in enumerate(zip(p['structure'],voices,strict=True)):
        part=row.get('flow54')
        if not part:continue
        t,u=[round(960*z)for z in (s['t'],s['t']+s['d'])]
        lead=list(zip(part['times'],part['pitches'],strict=True))
        keys=[r for r in ns if t<=r[0]<u and r[3]==2]
        observed={(a,m)for a,b,m,_ in keys}
        assert all(k in observed for k in lead) and set(s['voicing'])<=set(part['pitches'])
        assert all(k in fingers for k in observed)
        covered.update(keys)
        packet=groups(keys,clk)
        runs=[]
        for line in (lead,packet):
            count,d,x=longest([m for a,m in line])
            runs.append([count,d,ms(line[x][0],line[x+count-1][0])if count else 0])
        gs=[ms(a,b)for (a,m),(b,n)in zip(lead,lead[1:])]
        windows.append(dict(i=i,event=s['event'],mode=part['mode'],grip=s['voicing'],lo=t,hi=u,
            ms=ms(t,u),lead=len(lead),actual=len(keys),groups=len(packet),blocks=sum(len(h)>1 for a,h in packet),
            fingers=len(set(fingers[k]for k in observed)),spread=bool(part.get('brush69')),
            runs=runs,gap=[min(gs),median(gs),max(gs)],time=digest([z for z,k in lead]),
            chords=digest([(a,b)for a,b,m,h in keys]),hand=digest([(k,fingers[k])for k in sorted(observed)]),
            entry=lead[:3],exit=lead[-3:],line=part['pitches'],slots=part['times'],
            moves=part.get('move155'),pch=s['pcs'],keys=digest(keys)))
    if roll.get('mode')in ('wave','circle','fan','arc'):
        assert windows and all(w['mode']==roll['mode']for w in windows)
    else:assert not windows
    return dict(midi=checked['midi'],total=len(ns),lower=digest([n for n in ns if n[3]!=2]),
        clock=digest(tempo),written=checked['signature'],outside=digest([n for n in ns if n not in covered]),
        positions=digest([s['voicing']for s in p['structure']]),
        ending=(stamp.get('ending')or{}).get('mode'),seam=roll.get('seam'),
        attempts=len(stamp.get('attempts',())),requested=offered.get('mode'),mode=roll.get('mode'),
        shape=roll.get('runs106'),windows=windows)

def record(v,group):
    data=list(samples(group))
    assert len({n for n,c,m in data})==len(data)
    assert all(not 841000<=c['seed']<860000 for n,c,m in data)
    spec=run.init(v)
    rows={}
    for n,c,m in data:
        try:rows[n]=capture(c)
        except Exception:
            print(n,c,flush=True)
            raise
        if len(rows)%12==0:print(v,group,len(rows),Counter(y.get('mode','failed')for y in rows.values()),flush=True)
    L.mkdir(exist_ok=True,parents=True)
    run.write(L/f'{v}-{group}.json.gz',dict(source=spec['after_sha256'],requests=digest(data),rows=rows))

def read(v,group):
    doc=json.loads(gzip.decompress((L/f'{v}-{group}.json.gz').read_bytes()))
    assert doc['source']==json.loads((P/f'round{v}'/'candidate.json').read_bytes())['after_sha256']
    assert doc['requests']==digest(list(samples(group)))
    return doc['rows']

if __name__=='__main__':record(*sys.argv[1:])
