"""Read committed events independently. Count physical matches at a common current seed."""
from collections import Counter
from math import log2
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run import HERE,DATA,ROOT,REFERENCE,FREEZE,check,panel,fp,sha,keys

BASE=DATA/'player-724c04d7e33e.json'
BASE_PIN='1fc27b0ac24aefd4c47e2ebbf18d05a411ef975d7bcb42dfce0f71685a683333'


def source():
    doc=json.loads(check(BASE,BASE_PIN))
    assert doc['method']==sha((HERE/'run.py').read_bytes()) and doc['frozen']==FREEZE
    assert doc['archive']==REFERENCE and len(doc['results'])==96
    return panel(),doc['results']


def start(piece,j):
    return round(960*piece['structure'][j]['t'])


def pitch_set(piece,j):
    return set(piece['structure'][j]['voicing'])


def time_at(piece,k):
    total=0
    clock=piece['clock']
    for i,(t,rate) in enumerate(clock):
        if t>=k:break
        stop=min(k,clock[i+1][0]) if i+1<len(clock) else k
        total+=(stop-t)*rate
    return total


def sequence(piece,j):
    a,b=start(piece,j),start(piece,j+1)
    return [(x,y,m) for x,y,m,h in keys(piece['contacts']) if h==2 and a<=x<b]


def prefix(piece,j):
    at=start(piece,j)
    return ([r for r in piece['contacts'] if r['tick']<at],[(a,b) for a,b in piece['clock'] if a<at])


def moment(piece,j):
    start_tick=start(piece,j)
    stop_tick=start_tick+round(960*piece['structure'][j]['d'])
    rows=[r for r in piece['contacts'] if r['tick']<stop_tick and r['end']>start_tick]
    return rows


def active(piece,j):
    t=start(piece,j)
    u=t+round(960*piece['structure'][j]['d'])
    probe=t+(u-t)//5
    return {r['pitch'] for r in piece['contacts'] if r['track']==2 and r['tick']<=probe<r['end']}


def observations(piece,count,meter):
    """Rebuild activity and duration from played, clipped keys. Include no preview."""
    unit=4/int(meter.split('/')[1])
    rows=[]
    for j,s in enumerate(piece['structure'][:count]):
        a=start(piece,j)
        b=a+round(960*s['d'])
        t=time_at(piece,a)
        duration=(time_at(piece,b)-t)/960000
        assert s['event']==j and not s['part']
        assert any(r['track']==0 and r['tick']==a and r['pitch']==s['b'] for r in piece['contacts'])
        flag=any(r['track']==2 and r['pitch']>=max(48,s['b']+4) and a<=r['tick']<b
                 and max(145,duration/5)<=(time_at(piece,r['tick'])-t)/960000<.8*duration
                 for r in piece['contacts'])
        features=[int(flag)-.5,log2(s['d']),int(s['beat']==0),int(s['beat']%unit==0),
                  log2(duration/(1000*s['d']))]
        written=[meter,s['local'],s['b'],s['bass'],s['text'],s['sig'],s['d'],s['beat'],s['role'],s['pcs'],s['must']]
        rows.append(dict(x=features,written=written))
    return rows


def inspect(job,row):
    width=job['width']
    counts=Counter()
    previous=None
    history=[]
    for i,p in enumerate(row['stages']):
        counts['requested']+=1
        if 'declined' in p:
            counts['declined']+=1
            continue
        assert p['closed']==bool(i) and p['seed']==job['jobs'][i]['seed']
        assert p['prior']==(previous['digest'] if previous else None)
        assert not p['unprepared'] and not p['parallels']
        assert not p['physical']['missing'] and not p['physical']['unresolved_exact']
        assert p['fingers']==fp(p['contacts']) and p['emitted']==fp(keys(p['contacts']))
        assert p['resolved']==(previous['owed'] if previous else [])
        for rank,note in p['resolved']:
            assert p['structure'][0]['voicing'][rank]==note
            assert any(t==0 and m==note and h==2 for t,u,m,h in keys(p['contacts']))
        assert all(not r['faults'] for r in p['movements'])
        counts.update(delivered=1,contacts=len(p['contacts']),resolved=len(p['resolved']),
                      refusals=len(p['refusals']),retained=len(p['required']))
        for k in p['required']:
            a,b=p['structure'][k:k+2]
            assert set(a['degrees'])=={'3','6','7'} and set(b['degrees'])=={'8','5','3'}
            root=b['b']%12
            third=(b['degrees']['3']-root)%12
            step={0:0,5:third-5,10:-3}
            assert [m+step[(m-root)%12] for m in a['voicing']]==b['voicing']
            fixed,=[m for m in a['voicing'] if m%12==root]
            join=start(p,k+1)
            assert any(t<join<u and m==fixed and h==2 for t,u,m,h in keys(p['contacts']))
            heard={(m-root)%12 for m in active(p,k+1)}
            assert third in heard and 7-third not in heard
        if i:
            finish=p['structure'][width]
            assert finish['b']%12==p['structure'][0]['b']%12
            assert pitch_set(p,width)<=active(p,width)
            assert not p['owed']
            final,=[c for c in p['cadences'] if c['kind']=='authentic' and c['arrival']==width]
            counts['complete']+=1
            mark=start(p,width)
            for role,rank,m,n in final['motions']:
                assert any(t<mark==u and pitch==m and h==2 for t,u,pitch,h in keys(p['contacts']))
                assert any(t==mark and pitch==n and h==2 for t,u,pitch,h in keys(p['contacts']))
                counts['final_motions']+=1
        events=observations(p,width+i,job['jobs'][i]['meter'])
        history.extend(events)
        for ref,actual in zip(p['history'],history[-16:],strict=True):
            assert ref['written']==actual['written']
            assert all(abs(float(a)-b)<1e-12 for a,b in zip(ref['x'],actual['x'],strict=True))
        previous=p
    if counts['complete']:
        assert all(history[j]['written']==history[j+width]['written'] for j in range(width))
        counts['recurring_positions']=width
    return counts,history


def contrasts(jobs,records,histories):
    """Count pre-specified pairs with the same second request and different old activity."""
    matched=[]
    for k in range(0,len(records),2):
        a,b=records[k:k+2]
        assert jobs[k]['jobs'][1]==jobs[k+1]['jobs'][1]
        n=jobs[k]['width']
        if min(len(histories[k]),len(histories[k+1]))<2*n:continue
        first,second=a['stages'][1],b['stages'][1]
        for j in range(1,n-2):
            u,v=histories[k],histories[k+1]
            left=[r['x'] for r in u[n+j-4:n+j]]
            right=[r['x'] for r in v[n+j-4:n+j]]
            if u[j]['x'][0]==v[j]['x'][0]:continue
            if left!=right:continue
            full=j>=4 and prefix(first,j)==prefix(second,j)
            matched.append(dict(indices=[k,k+1],width=n,event=j,source=[u[j]['x'][0],v[j]['x'][0]],
                            prefix=full,changed=sequence(first,j)!=sequence(second,j)))
    return matched


def audit(jobs,records):
    totals=Counter()
    histories=[]
    by={8:Counter(),16:Counter()}
    for k,(j,r) in enumerate(zip(jobs,records,strict=True)):
        assert k==r['index'] and 'error' not in r
        c,h=inspect(j,r)
        totals.update(c)
        by[j['width']].update(c)
        histories.append(h)
    matches=contrasts(jobs,records,histories)
    for width,counts in by.items():
        selected=[r for r in matches if r['width']==width]
        counts.update(equal_recent=len(selected),same_prefix=sum(r['prefix'] for r in selected))
    return dict(total=totals,by_width=by),matches,histories


if __name__=='__main__':
    summary,matches,_=audit(*source())
    print(summary)
    (DATA/'reference_matches.json').write_text(json.dumps(matches,indent=1)+'\n')
