"""Fixed multinomial ridge on unordered dyads and completed earlier attack groups."""
from collections import Counter
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from extract import HERE,OUT,extract,digest,save
import pairs25 as law

PENALTY=.005


def mass(rows):
    counts=Counter(r['tag'] for r in rows)
    takes=Counter(tag[:2] for tag in counts)
    players=Counter(w for w,p in takes)
    return np.array([1/(len(players)*players[w]*takes[w,p]*counts[w,p,n]) for w,p,n in
                     (r['tag'] for r in rows)])


def solve(x,y,w):
    # A compact Newton solver, matching the separate three-key study's slope penalty.
    size=x.shape[1]
    coef=np.zeros((3,size))
    reg=np.full(size,PENALTY)
    reg[0]=0.
    def objective(beta):
        z=x@beta.T
        z-=z.max(axis=1,keepdims=True)
        logp=z-np.log(np.exp(z).sum(axis=1,keepdims=True))
        return float(-w@(logp*y).sum(axis=1)+.5*((beta**2)*reg).sum()),np.exp(logp)
    for _ in range(30):
        value,p=objective(coef)
        grad=((p-y)*w[:,None]).T@x+reg*coef
        if abs(grad).max()<1.e-10:
            break
        h=np.zeros((3,size,3,size))
        for j in range(3):
            for k in range(3):
                q=w*p[:,j]*((j==k)-p[:,k])
                h[j,:,k,:]=(x.T*q)@x
            h[j,:,j,:]+=np.diag(reg)
        h=h.reshape(size*3,size*3)
        change=np.linalg.solve(h+np.eye(size*3)*1.e-10,grad.flatten()).reshape(3,size)
        step=1.
        while step>1.e-7 and objective(coef-step*change)[0]>value+1.e-12:
            step*=.5
        coef-=step*change
    assert abs(grad).max()<1.e-8
    return coef.tolist()


def contexts(rows,stream,external=False):
    players=sorted({p for w,p,n in stream})
    assert len(players)==7
    for r in rows:
        w,p,n=r['tag']
        i=r['i']
        def prefix(key):
            return [x for x in stream[key] if x[0]<i]
        past=prefix(r['tag'])
        r['features']=law.features(r['x'],i,past)
        if external:
            foreign=players[(players.index(p)+1)%len(players)]
            other=sorted(t for j,m,t in stream if j==w and p==m)
            assert len(other)==5
            rev={'up':'down','down':'up'}
            controls=dict(foreign=prefix((w,foreign,n)),other=prefix((w,p,other[(other.index(n)+1)%5])),
                       no_three=[q for q in past if q[1]==2],no_deep=[q for q in past if q[0]>i-8],
                       reverse=[(j,k,rev.get(c,c),s) for j,k,c,s in past])
            for name,history in controls.items():
                r['features'][name]=law.features(r['x'],i,history)['combined']
            r['deep']=len(controls['no_deep'])<len(past)


def fit(rows):
    assert {r['tag'][0] for r in rows}=={1,2,3}
    y=np.eye(3)[[r['y'] for r in rows]]
    w=mass(rows)
    assert abs(w.sum()-1)<1.e-10
    fitted={mode:solve(np.asarray([r['features'][mode] for r in rows]),y,w) for mode in law.MODES}
    return dict(version=1,kinds=list(law.KINDS),weights=fitted,automatic=False)


def predictions(rows,model):
    return [dict(r,estimate={k:law.distribution(x,model['weights'][k if k in law.MODES else 'combined'])
                            for k,x in r['features'].items()}) for r in rows]


def score(rows):
    if not rows:
        return dict(n=0)
    truth=np.array([r['y'] for r in rows])
    w=mass(rows)
    masks={d:(truth==0)|(truth==d) for d in (1,2)}
    weights={d:mass([r for r in rows if r['y'] in (0,d)]) for d in (1,2)}
    estimates={}
    for name in rows[0]['estimate']:
        p=np.asarray([r['estimate'][name] for r in rows])
        err=np.sum((p-np.eye(3)[truth])**2,axis=1)
        ans=dict(loss=float(-w@np.log(p[np.arange(len(rows)),truth])),brier=float(w@err),
                 mean_up=float(w@p[:,1]),mean_down=float(w@p[:,2]))
        for d,key in ((1,'up'),(2,'down')):
            mask=masks[d]
            if not mask.any():
                continue
            q=p[mask,d]/(p[mask,d]+p[mask,0])
            y=truth[mask]==d
            wt=weights[d]
            ece=sum(abs(float((wt*((q*10).astype(int)==k))@(q-y))) for k in range(10))
            ans[key]=float(-wt@np.log(np.where(y,q,1-q)))
            ans[key+'_ece']=ece
        estimates[name]={k:round(v,7) for k,v in ans.items()}
    players=sorted({r['tag'][1] for r in rows})
    return dict(n=len(rows),players=len(players),takes=len({r['tag'] for r in rows}),
                sites=len({(r['tag'][0],r['i']) for r in rows}),
                counts=Counter(law.KINDS[r['y']] for r in rows),
                empirical=dict(up=round(float(w@(truth==1)),7),down=round(float(w@(truth==2)),7)),
                scores=estimates)


def report(rows):
    out={}
    for label,subset in [('all',rows),('inner',[r for r in rows if r['status']=='inner']),
                         ('risk',[r for r in rows if r['status'] in ('inner','released')]),
                         ('released',[r for r in rows if r['status']=='released']),
                         ('free',[r for r in rows if r['status']=='free']),
                         ('manual',[r for r in rows if r['alignment']!='auto']),
                         ('deep',[r for r in rows if r['deep']])]:
        row=score(subset)
        if label in ('all','inner'):
            players=sorted({r['tag'][1] for r in subset})
            individual=[score([r for r in subset if r['tag'][1]==p]) for p in players]
            row['gains_over_notes']=[round(v['scores']['notes']['loss']-v['scores']['combined']['loss'],7)
                                     for v in individual]
        if label not in ('all','inner') and row['n']:
            row['scores']={k:{m:s[m] for m in ('loss','mean_up','mean_down')} for k,s in row['scores'].items()
                           if k in ('clock','notes','long','combined','no_deep')}
        out[label]=row
    return out


def work_reports(rows):
    return {w:report([r for r in rows if w=='pooled' or r['tag'][0]==int(w)]) for w in ('4','5','pooled')}


def gates(shared,excluded,train):
    evaluations=(shared['4'],shared['5'],excluded['pooled'])
    out={}
    for label in ('all','inner'):
        tests=[item[label] for item in evaluations]
        def better(mode,metric='loss'):
            return all(t['scores']['combined'][metric]<t['scores'][mode][metric] for t in tests)
        conditions={v:better(v) for v in ('clock','notes','combined_recent','foreign','long','no_three','reverse')}
        conditions['brier']=all(t['scores']['combined']['brier']<=t['scores']['notes']['brier'] for t in tests)
        conditions['majority']=all(2*sum(g>0 for g in t['gains_over_notes'])>t['players'] for t in tests)
        conditions['minimum']=all(t['players']>=4 and t['n']>=30 for t in tests[:2])
        directions={}
        for y,kind in ((1,'up'),(2,'down')):
            eligible=[r for r in train if r['y']==y and (label=='all' or r['status']=='inner')]
            people=len({r['tag'][1] for r in eligible})
            directions[kind]=dict(train=len(eligible),players=people,
                support=len(eligible)>=20 and people>=3 and all(t['counts'].get(kind,0)>=5 for t in tests[:2]),
                calibration=all(t['scores']['combined'][kind+'_ece']<.10 for t in tests),
                binary_notes=better('notes',kind),binary_recent=better('combined_recent',kind),
                binary_clock=better('clock',kind),binary_reverse=better('reverse',kind))
        out[label]=dict(conditions=conditions,directions=directions)
    return out


def main():
    rows,stream,inventory=extract()
    assert json.loads((HERE/'inventory.json').read_text())==json.loads(json.dumps(inventory))
    train=[r for r in rows if r['tag'][0]<=3]
    test=[r for r in rows if r['tag'][0]>=4]
    contexts(train,stream)
    current=dict(plan=digest(HERE/'PLAN.md'),inventory=digest(HERE/'inventory.json'),
                 extraction=digest(HERE/'extract.py'),law=digest(HERE/'pairs25.py'),fit=digest(HERE/'learn.py'))
    if sys.argv[1:]==['fit']:
        model=fit(train)
        save(HERE/'pairs25.json',model)
        save(OUT/'fit.json',dict(current,weights=digest(HERE/'pairs25.json')))
        print(len(train),len(test))
        return
    assert sys.argv[1:]==['evaluate']
    frozen=json.loads((OUT/'fit.json').read_text())
    assert frozen==dict(current,weights=digest(HERE/'pairs25.json'))
    model=law.fitted()
    assert fit(train)==model
    contexts(test,stream,True)
    shared=work_reports(predictions(test,model))
    excluded=[]
    for player in sorted({r['tag'][1] for r in train}):
        fold=fit([r for r in train if r['tag'][1]!=player])
        excluded+=predictions([r for r in test if r['tag'][1]==player],fold)
    assert len(excluded)==len(test)
    held=work_reports(excluded)
    check=gates(shared,held,train)
    save(HERE/'metrics.json',dict(frozen=frozen,shared=shared,excluded=held,gates=check))
    print(check)


if __name__=='__main__':
    main()
