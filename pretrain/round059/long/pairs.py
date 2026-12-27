"""Describe actual matched timing, including lost components of multi-gesture takes."""
from collections import Counter
from pathlib import Path
from statistics import median
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit import p,read,clock,stats,start,D
def rows_for(name):
    info=json.loads((D/(name+'.json')).read_bytes())
    bank,sha=read(name)
    assert info['raw']==sha
    return list(zip(info['rows'],bank['rows'],strict=True))
def losses(a,b):
    hits={(t,m) for t,u,m,h in p.keys(b['rows']) if h==2}
    roll=b['trace'].get('roll') or {}
    covered=[start(s) for s in b['slots'] if roll and roll['event']<=s['event']<=roll['event']+roll['count']]
    return Counter('adjoining' if t in covered else 'elsewhere' for t,m in a['prior'] if (t,m) not in hits)
def compare(name):
    left=rows_for(p.BASE)
    right=rows_for(name)
    ups,downs=[],[]
    rolls=[];shakes=[];lost=Counter();old=Counter();ordinary={}
    for (o,a),(q,b) in zip(left,right,strict=True):
        assert (o['i'],o['arm'])==(q['i'],q['arm'])
        for field in ('flow','end'):
            x=o.get(field,{}).get('mode');y=q.get(field,{}).get('mode')
            if x!=y:
                if x:downs.append((o['i'],o['arm'],field,x))
                if y:ups.append((o['i'],o['arm'],field,y))
            elif x and field=='flow':
                rolls.append((o['flow']['gaps'][1],q['flow']['gaps'][1],o['flow']['n'],q['flow']['n']))
            elif x and field=='end' and o['end']['shake']:
                shakes.append((o['end']['shake'][1],q['end']['shake'][1]))
        if q['arm']=='ordinary' and ('flow' in o or 'flow' in q):
            ordinary[q['i']]=[dict(flow=r.get('flow'),end=r.get('end')) for r in (o,q)]
        plain=right[10*q['i']][1]
        lost+=losses(plain,b)
        old+=losses(a,b)
    return dict(gains=ups,losses=downs,prior_paired=lost,prior_old=old,matched_rolls=len(rolls),
        matched_faster=sum(t<s for s,t,u,v in rolls),matched_more=sum(v>u for s,t,u,v in rolls),
        medians_ms=[stats([z[i] for z in rolls]) for i in (0,1)],
        matched_shakes=len(shakes),shake_faster=sum(t<s for s,t in shakes),
        ordinary=ordinary)
def takes(name):
    source=p.L/'round059'/('takes-'+name)
    meta=json.loads((source/'source.json').read_bytes())
    assert meta['checkpoint'].startswith(name[7:])
    data={}
    for ix,gesture in ((8,'circle'),(22,'wave')):
        row=rows_for(name)[10*ix+1][1]
        ms=clock(row)
        k='source-r059-'+gesture
        clip=meta['takes'][k]['take']
        assert p.sha((source/(k+'.mid')).read_bytes())==row['raw']
        literal=sorted((m,ms(0,a)*1e-3,ms(0,b)*1e-3) for a,b,m,h in p.keys(row['rows']))
        saved=sorted((m,a,b) for m,a,b,rank in clip['notes'])
        differences=[]
        for (m,t,u),(n,a,b) in zip(literal,saved,strict=True):
            assert m==n
            differences.extend((abs(t-a),abs(u-b)))
        assert max(differences)<1e-9
        data[gesture]=dict(index=ix,matched=len(literal),midi=row['raw'],max_error_seconds=max(differences))
    return data
if __name__=='__main__':
    name=sys.argv[1]
    data=compare(name)
    if '--takes' in sys.argv:data['codec']=takes(name)
    print(json.dumps(data,indent=2))
