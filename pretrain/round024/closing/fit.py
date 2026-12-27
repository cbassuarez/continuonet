"""Calibrate and test the R024 ending clock. Uses the authorized MR05 aligned intervals."""
from collections import Counter, defaultdict
from hashlib import sha256
from math import log
from pathlib import Path
from statistics import mean, median
import json
import sys

import numpy as np
import closing24 as clock

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
LOCAL=ROOT/'local'
PLAYER=LOCAL/'round024/player-dc853f33e869'
CELLS=LOCAL/'rhythm/micro-05/performance/cells.jsonl'
ACORD=LOCAL/'work/acord.zip'
OUT=LOCAL/'round024/closing'
sys.path.insert(0,str(PLAYER))
import corpus,trajectories,tempo12

PINS={'cells':'f1c8b110225027a091f315f7f8b1d6b69f0de8f2bb3b4a79abab0c502368da03',
      'archive':'4cb6efca4bb28b596aa97934e41084909b1fd7bb43e2caa0c11f1e9e04dbfe8c'}
PHASE={1:'approach',2:'preparation'}


def digest(path):
    h=sha256()
    with path.open('rb') as f:
        for raw in iter(lambda:f.read(65536),b''):
            h.update(raw)
    return h.hexdigest()


def save(path,v):
    path.write_text(json.dumps(v,indent=1,allow_nan=False,sort_keys=True)+'\n')


def load(works):
    assert digest(CELLS)==PINS['cells'] and digest(ACORD)==PINS['archive']
    models=json.loads((PLAYER/'models/tempo12.json').read_text())
    check=json.loads((PLAYER/'r024/manifest.json').read_text())
    for file in ('models/tempo12.json','tempo12.py','trajectories.py','legacy/score.py','corpus.py'):
        assert check['files'][file]==digest(PLAYER/file)
    prior=models[-2]
    scores={w:corpus.prepare(s,corpus.SIG[w]) for w,s in corpus.scores(ACORD).items() if w in works}
    takes=defaultdict(dict)
    with CELLS.open() as f:
        for r in map(json.loads,f):
            if r['work'] in works:
                take=takes[r['work'],r['player'],r['take']]
                assert r['position'] not in take
                take[r['position']]=r
    assert len(takes)==35*len(works)
    rows=[]
    stats={}
    for work in sorted(works):
        seq=scores[work]
        n=len(seq)
        counts=stats[work]=Counter(written=n)
        signatures=[(e['b'],e['d']) for e in seq]
        def recurring(i):
            # Current position is the penultimate element of a repeated four-attack cell.
            return i>=6 and any(signatures[j:j+4]==signatures[i-2:i+2] for j in range(i-5))
        for (w,player,take),seen in sorted(takes.items()):
            if w!=work:
                continue
            history=[]
            for i,e in enumerate(seq[:-1]):
                if i not in seen:
                    history=[]
                    counts['gap']+=1
                    continue
                r=seen[i]
                assert e['id']==r['score_id'] and e['d']==r['written'] and e['b']==r['bass']
                assert e['on']+e['d']==seq[i+1]['on']
                if history:
                    assert seen[i-1]['end']==r['on']
                if len(history)<clock.MIN_HISTORY:
                    counts['short_prefix']+=1
                else:
                    m,d=map(int,r['meter'].split('/'))
                    ref,x=clock.features(seq[i-1]['d'],e['d'],seq[i+1]['d'],m,d,r['quarter_offset'],history)
                    prev=[clock.clip(log(v/ref)) for v in history[-clock.MAX_HISTORY:]]
                    old=tempo12.row(trajectories.state(seq,i),prev,[])
                    z=sum(a*b for a,b in zip(prior,old))
                    assert len(prior)==24
                    dist=n-1-i
                    end=next((j-i for j in range(i+1,min(i+3,n-1))
                              if seq[j]['on']+seq[j]['d']<seq[j+1]['on']),None)
                    rows.append(dict(work=w,player=player,take=take,site=i,phase=PHASE.get(dist,'body'),
                                     distance=dist,pause=end,recur=recurring(i),manual=r['source']!='auto',
                                     x=x,y=log((r['end']-r['on'])/e['d']/ref),tempo12=z,ref=ref))
                    counts['observations']+=1
                history.append((r['end']-r['on'])/e['d'])
    return rows,stats


def mass(rows):
    players=Counter((r['work'],r['player']) for r in rows)
    pieces=Counter(w for w,p in players)
    s=np.array([1/(players[r['work'],r['player']]*pieces[r['work']]) for r in rows])
    return s/s.sum()


def ridge(rows,width):
    x=np.array([r['x'][:width] for r in rows],float)
    y=np.array([r['y'] for r in rows])
    a=mass(rows)*len(y)
    penalty=np.full(width,8.)
    penalty[0]=.1
    w=np.zeros(width)
    for _ in range(10):
        scale=a*np.minimum(1,.12/np.maximum(1.e-9,abs(y-x@w)))
        w=np.linalg.solve((x.T*scale)@x+np.diag(penalty),x.T@(scale*y))
    return w.tolist()


def base(model,r,k='meter'):
    return clock.clip(sum(a*b for a,b in zip(model[k],r['x'])))


def forecast(model,r):
    z=base(model,r)
    offset=model['offset']
    return dict(median=0.,tempo12=r['tempo12'],duration=base(model,r,'duration'),meter=z,
                ending=z+offset.get(r['phase'],0.),
                approach_only=z+offset['approach']*(r['phase']=='approach'),
                displaced=z+offset.get(PHASE.get(r['distance']-2),0.))


def fit(rows,drop=None):
    rows=[r for r in rows if r['player']!=drop]
    assert set(r['work'] for r in rows)=={1,2,3}
    body=[r for r in rows if r['phase']=='body']
    model=dict(duration=ridge(body,clock.WIDTH),meter=ridge(body,len(body[0]['x'])),offset={},radius={})
    for phase in PHASE.values():
        group=[r for r in rows if r['phase']==phase]
        by_work=defaultdict(lambda:defaultdict(list))
        for r in group:
            by_work[r['work']][r['player']].append(r['y']-base(model,r))
        # Each player supplies a median. A fourth neutral work shrinks the estimate.
        effect=[mean(median(ys) for ys in v.values()) for v in by_work.values()]
        assert len(effect)==3
        model['offset'][phase]=clock.clip(sum(effect)/4,.12)
    for phase in ('body',*PHASE.values()):
        group=[r for r in rows if r['phase']==phase]
        residual=np.array([abs(r['y']-forecast(model,r)['ending']) for r in group])
        order=np.argsort(residual)
        model['radius'][phase]=float(residual[order][np.searchsorted(np.cumsum(mass(group)[order]),.8)])
    return model


def summarize(model,rows):
    if not rows:
        return dict(n=0)
    scale=mass(rows)
    errors=[{k:z-r['y'] for k,z in forecast(model,r).items()} for r in rows]
    avg=lambda v:round(float(scale@np.asarray(v)),7)
    return dict(n=len(rows),players=len({r['player'] for r in rows}),
                sites=len({(r['work'],r['site']) for r in rows}),
                mae={k:avg([abs(e[k]) for e in errors]) for k in errors[0]},
                bias={k:avg([e[k] for e in errors]) for k in ('meter','ending')},
                coverage=avg([abs(e['ending'])<=model['radius'][r['phase']] for e,r in zip(errors,rows)]))


def evaluate(model,rows):
    groups={}
    for w in sorted({r['work'] for r in rows}):
        batch=[r for r in rows if r['work']==w]
        out=groups[w]={}
        for phase in ('body','preparation','approach'):
            parts=[r for r in batch if r['phase']==phase]
            out[phase]=s=summarize(model,parts)
            if phase!='body':
                by_player=[summarize(model,[r for r in parts if r['player']==p])['mae']
                           for p in sorted({r['player'] for r in parts})]
                s['wins']=sum(v['meter']>v['ending'] for v in by_player)
                s['manual']=summarize(model,[r for r in parts if r['manual']])
        out['whole']=summarize(model,batch)
        for field in ('pause','recur'):
            matches=[r for r in batch if r['phase']=='body' and r[field]]
            for r in matches:
                assert not model['offset'].get(r['phase'],0.)
            out[field]=summarize(model,[dict(r,phase='preparation') for r in matches])
    return groups


def main():
    train,sizes=load((1,2,3))
    if sys.argv[1:] == ['fit']:
        model=fit(train)
        fitted=dict(model=model,plan=digest(HERE/'PLAN.md'),inputs=PINS,train=evaluate(model,train),sizes=sizes)
        OUT.mkdir(exist_ok=True,parents=True)
        save(OUT/'fit.json',fitted)
        print(model['offset'],model['radius'])
        return
    assert sys.argv[1:]==['evaluate']
    fixed=json.loads((OUT/'fit.json').read_text())
    m=fixed['model']
    assert fixed['plan']==digest(HERE/'PLAN.md') and fit(train)==m
    test,counts=load((4,5))
    results=evaluate(m,test)
    leave=[]
    for p in sorted({r['player'] for r in test}):
        model=fit(train,p)
        subset=[r for r in test if r['player']==p and r['phase']=='preparation']
        if subset:
            leave.append(summarize(model,subset))
    gate={}
    for w,v in results.items():
        s=v['preparation']
        gate['work'+str(w)]=s['players']>=4 and s['mae']['ending']<min(s['mae']['meter'],s['mae']['median'])
        gate['players'+str(w)]=s['wins']*2>s['players']
        print(w,{phase:v[phase] for phase in PHASE.values()})
    gate['positive']=m['offset']['preparation']>0
    gate['omitted']=all(r['mae']['meter']>r['mae']['ending'] for r in leave)
    print(gate)
    save(HERE/'clock.json',dict(m,enabled=all(gate.values())))
    save(HERE/'checks.json',dict(fixed,sizes={**sizes,**counts},held=results,leave_player=leave,
                                gate=gate,clock_sha256=digest(HERE/'clock.json')))


if __name__=='__main__':
    main()
