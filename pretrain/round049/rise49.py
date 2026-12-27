"""Time three fresh keys. Independent of placement and of earlier score draws."""
from functools import lru_cache
from pathlib import Path
import json
import numpy as np
import substitution15
from r025.opening import execute25,touch25

MODES=('rise','even')


@lru_cache(1)
def fitted():
    data=json.loads(Path(__file__).with_name('gaps49.json').read_bytes())
    if data['n']!=283 or len(data['atoms'])!=12 or abs(sum(r[0] for r in data['atoms'])-1)>1e-9:
        raise ValueError('Unknown spread distribution')
    return tuple(map(tuple,data['atoms']))


def choose(mode,seed,event):
    if mode=='even':
        return dict(width=touch25.fitted()['width'],ratio=.5,cell=None)
    if mode!='rise':
        raise ValueError('Unknown rise')
    u=float(np.random.default_rng([seed,event,49051]).random())
    remaining=u
    for i,(mass,width,ratio) in enumerate(fitted()):
        remaining-=mass
        if remaining<0 or i==len(fitted())-1:
            return dict(width=width,ratio=ratio,cell=i,draw=u)


def plan(p,s,fresh,mode,clock,need):
    need(p['instrument']=='harpsichord','fresh harpsichord only')
    start=round(s['t']*960)
    def seconds(q):
        return (clock(round(q*960))-clock(start))/960000000
    duration=seconds(s['t']+s['d'])
    rows=[(n['m'],seconds(n['on']),seconds(n['end'])) for n in fresh]
    actual=execute25.observed(s['b'],duration,rows)
    need(duration>=.45 and actual and actual[0] in ('compact','up'),'unsupported opening')
    a=rows[0][1]
    need(min(t for m,t,u in rows)==a,'first key is not lowest')
    sample=choose(mode,p['seed'],s['event'])
    width=sample['width']
    need(a+width<=.240,'late third attack')
    offsets=(0.,width*sample['ratio'],width)
    return [(m,(a+x)*1000,None,'principal') for (m,t,u),x in zip(rows,offsets,strict=True)]


def move(q,decoded,change,need):
    """Move only the existing fingers on the three attacks. Never re-solve."""
    rows=q['fingering']['assignments']
    keys={(r['pitch'],r['tick'],r['end']):r for r in rows if r['track']==2}
    new={a['m']:round(960*a['on']) for a in q['actions']
         if a['hand']=='R' and a['i']==change['slot']}
    for n in change['before']:
        r=keys.get((n['m'],round(n['on']*960),round(n['end']*960)))
        need(r is not None and n['m'] in new,'missing original finger')
        r['tick']=new[n['m']]
    rows.sort(key=lambda n:n['tick'])
    need(substitution15.verify(*decoded,rows),'rise cannot keep fingers')
    return 0


def measured(p,mode,change,on,off,shifts,need):
    law=choose(mode,p['seed'],change['event'])
    w=1000*law['width']
    actual=[t-on[0] for t in on]
    need(len(on)==3 and shifts[0]==0 and on[2]<=240 and min(off)-on[2]>=32,
         'lost common attack or overlap')
    need(abs(actual[1]-w*law['ratio'])<=1 and abs(actual[2]-w)<=1,'lost requested timing')
    return dict(law=law,gaps_ms=[round(b-a,3) for a,b in zip(on,on[1:])])
