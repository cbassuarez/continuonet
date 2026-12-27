"""Secondary context check. Never use its results to select or tune the laws."""
from collections import defaultdict
import json
import data
from data import ROOT,measure
from measure import us

def samples():
    intervals=defaultdict(dict)
    for r in map(json.loads,(ROOT/'local/rhythm/micro-05/performance/cells.jsonl').read_bytes().splitlines()):
        intervals[r['work'],r['player'],r['take']][r['position']]=r
    for take in json.loads((ROOT/'local/work/aligned.json').read_bytes()):
        tag=take['piece'],take['player'],take['take']
        present=intervals[tag]
        anchors={v for r in present.values() for v in r['anchors']}
        raw=sorted({tuple(x) for g in take['groups'] for x in g['notes']},key=lambda n:(n[1],n[0]))
        yield tag,(present,[(p,us(t),us(t+d)) for j,(p,t,d) in enumerate(raw) if j not in anchors])

def classify(notes,p,t,u,prev):
    # Exclude any distinct pitch between the clusters. This is a screen, not a voice label.
    clear=not any(t+32000<=a<=u-32000 for q,a,b in notes if q!=p)
    solo=clear and not any(t-31999<=a<=u+31999 for q,a,b in notes if q!=p)
    host=max(((a,b) for q,a,b in notes if q==p and prev<=a<t),default=None)
    matched=host is not None and host[1]-host[0]>=240000 and t-host[1]>=48000
    return dict(clear=clear,solo=solo,third=host is not None,matched=matched,clear_host=clear and matched)

def enrich(rows):
    raw=dict(samples())
    allrows,_=measure.read()
    rank={(r['tag'],r['site']):r['groups']['exposed']['order'][2] for r in allrows if 'exposed' in r['groups']}
    out=[]
    for r in rows:
        present,notes=raw[r['tag']]
        h=present[r['site'][1]-1]
        high=max(48,h['bass']+3+max(0,h['bass_motion']))
        keys=[v for v in notes if v[0]>=high]
        P,D,G=[round(v*1000) for v in r['x']]
        p=rank[r['tag'],r['site']]
        bar=us(h['end'])
        t,u=bar-P,bar+D
        assert (p,t,u-G) in keys and any(a==u and q==p for q,a,b in keys)
        v=classify(keys,p,t,u,us(h['on']))
        out.append(dict(r,**v,context=v['clear_host'] and r['support'] and r['written']))
    return out

def count(rows):
    return {k:sum(r[k] for r in rows) for k in ('clear','solo','third','matched','clear_host','context')}

def audit(rows):
    extra=enrich(rows)
    return {name:{str(w):count([r for r in extra if r['w'] in group and fn(r)])
        for w,group in [('train',(1,2,3)),(4,(4,)),(5,(5,))]} for name,fn in (
            ('all',lambda r:True),('current',data.eligible),('wide',lambda r:data.eligible(r,True)))}
