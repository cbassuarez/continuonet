"""Post-hoc matched-slot sensitivity. Read archived evidence only, no player runs."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path

D=Path(__file__).resolve().parent
R=D.parent
L=R.parents[1]/'local/round057'
PANELS={'known':R.parent/'round054/behavior/panel.json','fresh':R/'transfer/panel.json'}
ARMS=('baseline','windows','balance','both')
PINS='9205dbbe22bd043a339e020e0d0577cb3b6d1510bd5f4a0baf7f0c733c4b5c00'
WIDTH=1440
NAMES='rest single offbeat even late early triple split four rapid'.split()
def digest(b):return sha256(b).hexdigest()

def pulse(notes,t):
    """Reconstruct meter12's twelve-bin first-pulse class from final upper attacks."""
    last=None
    bins=set()
    for a in sorted({a for a,u,m,h in notes if h==2 and t<=a<t+WIDTH}):
        if last is not None and a-last<.114*WIDTH:continue
        last=a
        bins.add(min(11,round((a-t)*12/WIDTH)))
    y=sorted(bins)
    if not y:return 'rest'
    if y[0]>1:return 'offbeat'
    if len(y)==1:return 'single'
    if len(y)==2:return 'even' if 5<=y[1]<=7 else ('late' if y[1]>=8 else 'early')
    if len(y)==3:return 'triple' if abs(y[1]-4)+abs(y[2]-8)<=1 else 'split'
    return 'four' if len(y)==4 else 'rapid'

def prefix(notes,t):
    return tuple(sorted((a,min(b,t),p,h) for a,b,p,h in notes if a<t))

def starts(q):
    """The two panels have one slot per token, one finish and no pickups."""
    body=q['text'].replace('|',' ').split()
    tokens=body*q['passes']+q['finish'].split()
    t=0
    out=[]
    for tok in tokens:
        out.append(t)
        t+=960*(Fraction(tok.split('*')[1]) if '*' in tok else 1)
    assert t==9*2880 and all(int(u)==u for u in out)
    return list(map(int,out))+[int(t)]

def collect(test,ledger):
    jobs=json.loads(PANELS[test].read_bytes())
    builds=json.loads((R/'builds.json').read_bytes())
    source=digest((R/'run.py').read_bytes())
    config=digest(json.dumps(jobs,sort_keys=True).encode())
    assert len(jobs)==24
    selected={}
    axes={}
    for arm in ARMS:
        data=json.loads(ledger[test,arm])
        assert (data['test'],data['arm'],data['version'])==(test,arm,builds[arm])
        assert data['script']==source and data['config']==config
        cells=selected[arm]={}
        for i,(job,r) in enumerate(zip(jobs,data['cases'],strict=True)):
            q=job['whole']
            assert 'failed' not in r and all(r[k]==q[k] for k in ('meter','seed','instrument'))
            if r['meter']!='6/8':continue
            grid=starts(q)
            bass=[(a,p) for a,b,p,h in r['notes'] if h==0]
            assert [a for a,p in bass]==grid[:-1] and len(bass)==r['counts']['slots']
            assert r['clock'] and all(mpb==750000 for tick,mpb in r['clock'])
            assert axes.setdefault(i,(bass,r['clock']))==(bass,r['clock'])
            assert len(r['choices'])==r['counts'].get('complete',0)
            hits=0
            for j,forecast,winner,played,window in r['choices']:
                t=grid[j]
                begin=t-t%WIDTH
                assert begin+WIDTH<=grid[j+1] and 0<=j<len(bass)
                assert forecast in NAMES and winner in NAMES and played==pulse(r['notes'],begin)
                assert (i,j) not in cells
                cells[i,j]=dict(t=t,line=job['line'],history=prefix(r['notes'],t),
                                top=forecast,actual=played,window=window)
                hits+=forecast==played
            assert hits==r['counts'].get('matched',0)
    assert len(axes)==12
    return selected,config

def summarize(selected):
    counts={}
    for arm,cells in selected.items():
        counts[arm]=dict(n=len(cells),hits=sum(v['top']==v['actual'] for v in cells.values()),
                         midway=sum(v['t']%WIDTH!=0 for v in cells.values()))
    common=sorted(set.intersection(*(set(d) for d in selected.values())))
    base=selected['baseline']
    aligned=[k for k in common if base[k]['t']%WIDTH==0]
    identical=[k for k in aligned if len({d[k]['history'] for d in selected.values()})==1]
    assert all(len({d[k]['top'] for d in selected.values()})==1 for k in identical)
    def subset(s):
        def vector(f):return {a:sum(f(cells[k],base[k]) for k in s) for a,cells in selected.items()}
        return dict(n=len(s),cases=len({i for i,j in s}),lines=len({base[k]['line'] for k in s}),
                    hit=vector(lambda x,y:x['top']==x['actual']),
                    reference_hit=vector(lambda x,y:y['top']==x['actual']),
                    forecast_changed=vector(lambda x,y:x['top']!=y['top']),
                    played_changed=vector(lambda x,y:x['actual']!=y['actual']))
    records=[dict(case=k[0],slot=k[1],line=base[k]['line'],tick=base[k]['t'],forecast=base[k]['top'],
                  heard={arm:v[k]['actual'] for arm,v in selected.items()}) for k in identical]
    return dict(own=counts,common=subset(common),aligned=subset(aligned),same_history=subset(identical),
                by_line={g:subset([k for k in identical if base[k]['line']==g]) for g in range(6)},
                retained=records)

def main():
    assert __debug__
    # No current events, future release lengths or file order in the prefix rule.
    a=[(0,80,60,2),(1,30,61,1)]
    b=[(1,30,61,1),(0,100,60,2),(45,90,67,2)]
    assert prefix(a,45)==prefix(b,45) and prefix(a,90)!=prefix(b,90)
    assert prefix(a,45)!=prefix(a[:1],45)
    assert pulse([(t,t+120,60,2) for t in (0,24,480,960,1440)],0)=='triple'
    ledger={(s,a):(L/f'{s}-{a}.json').read_bytes() for s in PANELS for a in ARMS}
    assert digest(b''.join(ledger.values()))==PINS
    output=dict(source=digest((R/'run.py').read_bytes()),script=digest(Path(__file__).read_bytes()),
                captures={f'{s}-{a}':digest(b) for (s,a),b in ledger.items()})
    for test in PANELS:
        cells,config=collect(test,ledger)
        result=output[test]=dict(config=config,**summarize(cells))
        for field in ('own','common','aligned','same_history'):print(test,field,result[field])
    path=D/'results.json'
    raw=json.dumps(output,indent=1,allow_nan=False)+'\n'
    if path.exists():assert path.read_text()==raw
    else:path.write_text(raw)
if __name__=='__main__':main()
