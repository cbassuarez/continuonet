"""Withdrawal and support inside the exposed R153 figures. No adjustment to the player."""
from collections import Counter
from pathlib import Path
import json,sys,gzip
from unittest.mock import patch
from contextlib import nullcontext
from time import perf_counter
import numpy as np
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path[:0]=[str(D),str(P/'round155'),str(P/'round153'),str(P/'round116')]
from audit153 import run,read,samples,verify,digest
from compare155 import pairs
from decay116 import measure
from listen139 import balance

def roles(s):
    pcs=set(s['pcs'])
    for root in pcs:
        for i in (3,4):
            for j in (7,6):
                if {root,(root+i)%12,(root+j)%12}==pcs:return root,(root+i)%12,(root+j)%12

def opening(p,ns,clock,env):
    def sec(t):return clock(t)/960000000
    functions=Counter()
    groups=[]
    fingers={(r['tick'],r['pitch']):r['finger']for r in p['fingering']['assignments']if r['track']==2}
    for i,(s,v)in enumerate(zip(p['structure'],p['voicelines'],strict=True)):
        f=v.get('flow54')
        if not f:continue
        times=f['times']
        if len(times)<25:continue
        a,b=round(960*s['t']),round(960*(s['t']+s['d']))
        right=[z for z in ns if z[3]==2 and a<=z[0]<b]
        keys=list(zip(times,f['pitches'],strict=True))
        positions=sorted([(t,k)for t,k in keys]+list(map(tuple,f['extra62'])))
        assert positions==sorted((z[0],z[2])for z in right)
        fixed=set(times[:4]+times[-4:])|{t for t,k in f['extra62']}
        edge=digest([z for z in right if z[0]in fixed])
        broad=[]
        for (x,r),(y,q)in zip(keys,keys[1:]):
            if abs(q-r)==12:
                d=round((clock(y)-clock(x))/960000,2)
                broad.append((d,fingers[x,r],fingers[y,q]))
        observed=roles(s)
        balance_ms=None
        max_gap={}
        if observed:
            keys_all=[z for z in ns if z[0]<b and z[1]>a]
            balance_ms=balance(keys_all,sec,a,b,observed,env)
            for name,pc in zip(('root','third','fifth'),observed):
                attacks=sorted(z[0]for z in right if z[2]%12==pc)
                if attacks:
                    gaps=[sec(y)-sec(x)for x,y in zip([a]+attacks,attacks+[b])]
                    max_gap[name]=round(1000*max(gaps),2)
                    functions[name]+=len(attacks)
        groups.append(dict(i=i,mode=f['mode'],onsets=digest(times),lead=digest(keys),
            roles=observed,attacks=len(positions),edge=edge,wide=broad,slot=round((sec(b)-sec(a))*1000,2),
            gap=max_gap,support=balance_ms,strokes=len(positions)-len(times),
            ring=sum('edits'in z for z in f['ring66']),accepted=f.get('move155')))
    return groups,functions

def record(v,how):
    names=[n for n,c,m in samples('first')if m!='wave']
    expected=read(v,'first')
    assert how=='full'or v=='158'
    spec=run.init(v)
    import reader,keyaudit
    patching=nullcontext()
    if how!='full':
        from r155 import move155 as mv
        from r064 import law64
        real=mv.propose
        def adjust(*args):
            def forecast(x):
                if how=='neutral':return (1/3,1/3,1/3)
                if how=='recent':return law64.forecast(x[-2:])
                raise ValueError(how)
            return real(*args,forecast=forecast)
        patching=patch.object(mv,'propose',adjust)
    env=measure()
    assert env[0]==json.loads((P/'round116/decay.json').read_bytes())|{'keys':{
        int(k):v for k,v in json.loads((P/'round116/decay.json').read_bytes())['keys'].items()}}
    elapsed=[]
    rows={}
    with patching:
        for n,c,m in samples('first'):
            if n not in names:continue
            begin=perf_counter()
            p=reader.chains(**c)
            elapsed.append(perf_counter()-begin)
            evidence=verify(p,c)
            a=expected[n]
            if how=='full':assert evidence['midi']==a['midi']
            ns,tempo,_=keyaudit.decode(reader.verified24(p))
            assert digest(tempo)==a['clock'] and len(ns)==a['total']
            assert digest([z for z in ns if z[-1]!=2])==a['lower']
            windows,functions=opening(p,ns,keyaudit.clock(tempo),env)
            rows[n]=dict(midi=evidence['midi'],windows=windows,counts=functions,
                         declined=[q for q in p['round024'].get('performance54',{}).get('attempts',[])
                                   if q.startswith('moving answer')])
            if len(rows)%12==0:print(v,how,len(rows),flush=True)
    print('milliseconds for entire reading',len(elapsed),np.quantile(elapsed,[.5,.9,.95,1.])*1000)
    run.write(L/f'inside-{v}-{how}.json.gz',dict(v=v,how=how,archive=spec['after_sha256'],
                inputs=digest(list(samples('first'))),rows=rows))

def unpack(v,how='full'):
    payload=json.loads(gzip.decompress((L/f'inside-{v}-{how}.json.gz').read_bytes()))
    assert payload['archive']==json.loads((P/('round'+v)/'candidate.json').read_bytes())['after_sha256']
    assert payload['inputs']==digest(list(samples('first'))) and payload['how']==how
    return payload['rows']

def stats(rows):
    counts=Counter()
    windows=[]
    for v in rows.values():
        counts.update(v['counts'])
        windows.extend(v['windows'])
    assignments=Counter((f,g)for v in windows for ms,f,g in v['wide'])
    gaps=[ms for v in windows for ms,f,g in v['wide']]
    intervals={}
    for role in ('root','third','fifth'):
        values=[v['gap'][role]for v in windows if role in v['gap']]
        intervals[role]=dict(n=len(values),max=max(values),p95=round(float(np.quantile(values,.95)),2))
    top=Counter()
    for v in windows:
        if v['support']:top.update(v['support'])
    return dict(eligible=len(windows),resolved=sum(bool(v['roles'])for v in windows),
                strikes=sum(v['attacks']for v in windows),sizes=sum(v['strokes']for v in windows),
                ringing=sum(v['ring']for v in windows),changed=sum(bool(v['accepted'])for v in windows),
                functions=counts,support=top,longestGaps=intervals,octaves=len(gaps),
                closestOctave=min(gaps),fingers={str(k):n for k,n in assignments.items()})

def compare():
    first=unpack('152')
    active=unpack('158')
    table={}
    for key,rows in [('earlier',first),('neutral',unpack('158','neutral')),
                     ('recent',unpack('158','recent')),('actual',active)]:
        assert rows.keys()==active.keys()
        counts=Counter()
        for n,a in active.items():
            b=rows[n]
            counts.update(readings=1,changedReadings=int(a['midi']!=b['midi']))
            for x,y in zip(a['windows'],b['windows'],strict=True):
                assert all(x[k]==y[k]for k in ['i','mode','onsets','roles','attacks','edge','strokes'])
                counts.update(changedLeads=int(x['lead']!=y['lead']),
                   bothChanged=int(bool(x['accepted']and y['accepted'])and x['lead']!=y['lead']))
        table[key]=dict(**stats(rows),difference=counts)
        print(key,counts,table[key]['support'],table[key]['longestGaps'])
    return table

if __name__=='__main__':
    if sys.argv[1]=='compare':
        z=compare()
        (D/'inside.json').write_text(json.dumps(z,indent=1,sort_keys=True)+'\n')
    else:record(*sys.argv[1:])
