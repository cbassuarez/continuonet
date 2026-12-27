"""Conditional, three-coordinate timing comparison. Standalone diagnostics only."""
from collections import Counter
from functools import lru_cache
from itertools import product
from math import ceil
from pathlib import Path
from statistics import mean
import json,sys

D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import data,context
import numpy as np

def weights(rows):
    counts=Counter(r['tag'] for r in rows)
    artists=Counter(t[:2] for t in counts)
    works=Counter(t[0] for t in artists)
    mass=np.array([1/(len(works)*works[w]*artists[w,m]*counts[w,m,t]) for w,m,t in (r['tag'] for r in rows)])
    assert abs(float(mass.sum())-1)<1e-10
    return mass,np.array([r['x'] for r in rows])

def quantile(x,w):
    i=np.argsort(x)
    cumulative=np.cumsum(w[i])
    at=np.searchsorted(cumulative.round(11),.5)
    return (x[i[at]]+x[i[at+1]])/2 if abs(cumulative[at]-.5)<1e-10 else x[i[at]]

def fit(rows):
    assert rows and all(r['w']<=3 for r in rows)
    w,x=weights(rows)
    total=x[:,0]+x[:,1]
    order=np.lexsort((x[:,2],x[:,1],x[:,0],total))
    edge=np.cumsum(w[order])
    law=[]
    sensitivity=[]
    for k in range(3):
        mass=np.maximum(0,np.minimum((k+1)/3,edge)-np.maximum(k/3,edge-w[order]))
        mass[mass<1e-12]=0
        assert abs(mass.sum()-1/3)<1e-10
        loc=mass*3
        law.append((loc@x[order]).round(1))
        group={}
        for field in ('site','m','w'):
            tally=Counter()
            for i,v in zip(order,loc):
                if v>0:tally[rows[i][field]]+=v
            group[field]=[len(tally),round(float(max(tally.values())),4)]
        sensitivity.append(group)
    cells=np.array(law)
    models=dict(joint=cells,editorial=np.array([[120.,62.,99.]]),mean=(w@x).round(1)[None,:],
        median=np.array([[quantile(col,w) for col in x.T]]).round(1),
        independent=np.array(list(product(*cells.T))))
    return models,sensitivity

def evaluate(rows,models):
    w,x=weights(rows)
    out={}
    for model,y in models.items():
        dist=np.linalg.norm(x[:,None]-y[None,:],axis=-1).mean(axis=1)
        self_distance=.5*np.linalg.norm(y[:,None]-y[None,:],axis=-1).mean()
        out[model]=dict(energy=float(w@dist-self_distance),
                  mae_ms=(w@abs(x-y.mean(axis=0))).tolist())
    return out

def clean(metrics):
    return {k:dict(energy=round(v['energy'],4),mae_ms=[round(y,4) for y in v['mae_ms']])
            for k,v in metrics.items()}

def held(train,rows,models):
    summary=data.inventory(rows)
    if not rows:return dict(inventory=summary,eligible=False)
    base=evaluate(rows,models)
    full=[]
    excluded=[]
    support=[]
    for m in sorted(set(r['m'] for r in rows)):
        test=[r for r in rows if r['m']==m]
        full.append(evaluate(test,models))
        subset=[r for r in train if r['m']!=m]
        if not subset:continue
        mod,_=fit(subset)
        support.append(len({r['m'] for r in subset}))
        excluded.append(evaluate(test,mod))
    assert all(abs(mean(v[k]['energy'] for v in full)-base[k]['energy'])<1e-8 for k in base)
    controls=('editorial','mean','median','independent')
    win=lambda v,k:v['joint']['energy']<v[k]['energy']
    def check(people):
        if not people:return {}
        return dict(n=len(people),energy={k:round(mean(v[k]['energy'] for v in people),4) for k in models},
            improvements={k:sum(win(v,k) for v in people) for k in controls},
            improvements_all=sum(all(win(v,k) for k in controls[:3]) for v in people),
            min_gain={k:round(min(v[k]['energy']-v['joint']['energy'] for v in people),4) for k in controls})
    a,b=check(full),check(excluded)
    good=(len(full)>=2 and len(full)==len(excluded) and a['improvements_all']>len(full)/2 and
          all(win(base,k) and b['energy']['joint']<b['energy'][k] for k in controls[:3]))
    return dict(inventory=summary,metrics=clean(base),players=a,excluded=b,
        excluded_training_players_min=min(support,default=None),eligible=good)

PPQ=960
BAR=PPQ*2
def trial(cell,left,right):
    """Integer ticks before and after the bar use their own local clock."""
    p,d,g=cell
    before,after=round(60000000/left),round(60000000/right)
    tp=BAR-round(p*960000/before)
    tu=BAR-round((g-d)*960000/before)
    td=BAR+round(d*960000/after)
    te=td+ceil(240*960000/after)
    return [(tp,tu,64,2),(td,te,64,2)],[(0,before),(BAR,after)]

@lru_cache(None)
def rounded(cell):
    count=errors=0
    shortest=shortest_attack=shortest_reset=clearance=late=1e8
    longest=0
    for left,right in product(range(40,181),repeat=2):
        notes,tempo=trial(cell,left,right)
        scan=data.keyaudit.scan(notes,tempo,PPQ)
        clock=data.keyaudit.clock(tempo)
        t,u=notes[0][:2]
        d,z=notes[1][:2]
        times=lambda a,b:(clock(b)-clock(a))/960000
        count+=1
        errors+=not scan['passed']
        shortest=min(shortest,times(t,u))
        shortest_reset=min(shortest_reset,times(u,d))
        shortest_attack=min(shortest_attack,times(t,d))
        longest=max(longest,times(t,d))
        clearance=min(clearance,times(u,BAR))
        late=min(late,times(BAR,d))
        assert times(d,z)>=240
    return dict(pairs=count,failures=errors,first_ms=round(shortest,4),interval_ms=[round(shortest_attack,4),round(longest,4)],
           reset_ms=round(shortest_reset,4),release_before_ms=round(clearance,4),post_ms=round(late,4))

def possible(vals,wide):
    a,b,c=vals
    return bool(a+b-c>=45 and c>b>0 and c>=49 and 145<=a+b<=(450 if wide else 260))

def clock_checks(models,wide):
    def legal(t):
        return (not t['failures'] and t['first_ms']>=45 and 145<=t['interval_ms'][0] and
                t['interval_ms'][1]<=(450 if wide else 260) and t['reset_ms']>=49 and
                t['release_before_ms']>0 and t['post_ms']>0)
    details=[rounded(tuple(float(y) for y in x)) for x in models['joint']]
    # A recombined point can violate constraints even without tick rounding.
    return dict(trials=sum(v['pairs'] for v in details),failures=sum(v['failures'] for v in details),
                minimum_ms={k:min(v[k] for v in details) for k in ('first_ms','reset_ms','release_before_ms','post_ms')},
                interval_ms=[min(v['interval_ms'][0] for v in details),max(v['interval_ms'][1] for v in details)],
                legal=all(legal(t) for t in details),
                ideal_invalid={k:sum(not possible(y,wide) for y in v) for k,v in models.items()})

def panel(rows,wide,short):
    use=[r for r in rows if data.eligible(r,wide,short)]
    train=[r for r in use if r['w']<=3]
    models,sensitivity=fit(train)
    test={w:held(train,[r for r in use if r['w']==w],models) for w in (4,5)}
    clocks=clock_checks(models,wide)
    gate=(not wide and not short and len({r['m'] for r in train})>1 and clocks['legal']
          and all(v['eligible'] for v in test.values()))
    # The sparse arms can put an entire cell on one observation. Never export those triples.
    timings=models['joint'].tolist() if all(g['site'][0]>1 and g['m'][0]>1 for g in sensitivity) else None
    return dict(training=data.inventory(train),held=test,concentration=sensitivity,clock=clocks,
        summary_ms={k:models[k][0].tolist() for k in ('mean','median')},cells_ms=timings,gate=gate and timings is not None)

def main():
    rows=data.source()
    result=dict(pins={str(f.relative_to(data.ROOT)):data.digest(f) for f in
        [D/'PLAN.md',D/'data.py',D/'fit.py',D/'context.py',data.PRE/'measure.py',data.PLAYER/'keyaudit.py',
         data.PLAYER/'r054/link54.py']},isolated=data.inventory(rows),editorial=rounded((120.,62.,99.)))
    for name,wide,short in [('current',False,False),('current_short',False,True),
                            ('wide',True,False),('wide_short',True,True)]:
        v=result[name]=panel(rows,wide,short)
        for w,report in v['held'].items():
            print(name,w,report['inventory']['n'],report.get('players',{}).get('energy'),report.get('excluded',{}).get('energy'),flush=True)
    result['promote']=result['current']['gate']
    result['posthoc']=context.audit(rows)
    (D/'results.json').write_text(json.dumps(result,indent=1,allow_nan=False)+'\n')
    print('eligible',result['promote'])
if __name__=='__main__':main()
