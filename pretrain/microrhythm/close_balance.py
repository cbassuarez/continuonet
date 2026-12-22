"""Conditional on one marked host. Hold out whole Couperin collections, never random attacks."""
from pathlib import Path
from collections import Counter, defaultdict
import json,math
import numpy as np
import hashlib

OUT=Path(__file__).resolve().parents[2]/'local/rhythm/micro-07'
DATA=OUT/'marks/pairs.jsonl'


def features(a,b,section,kind,genre,model):
    common={'offset':1.,'longer':max(-3.,min(3.,math.log2(b['d']/a['d']))),
            'final':float(section=='final'),'arrival starts bar':float(b['beat']==0),
            'penult starts bar':float(a['beat']==0),'meter '+b['timesig']:1.}
    if 'role' in model:common['role '+kind]=1.
    if 'genre' in model and genre!='unspecified':
        common['genre '+genre]=1.
        if 'role' in model:common[genre+' '+kind]=1.
    return common


def probability(w,f):
    z=sum(w.get(k,0)*v for k,v in f.items())
    return float(1/(1+np.exp(-z)))


def fit(rows,model):
    f=[x['design'][model] for x in rows]
    names=sorted({k for col in f for k in col})
    X=np.array([[c.get(n,0.) for n in names] for c in f])
    y=np.array([r['y'] for r in rows])
    m=Counter(r['piece'] for r in rows)
    w=np.array([len(y)/len(m)/m[r['piece']] for r in rows])
    penalty=np.array([0. if k=='offset' else 4. for k in names])
    beta=np.zeros(len(names))
    for _ in range(32):
        p=1/(1+np.exp(-X@beta))
        step=np.linalg.solve((X.T*(w*p*(1-p)))@X+np.diag(penalty),X.T@(w*(y-p))-penalty*beta)
        beta+=step
        if abs(step).max()<1e-8:break
    assert abs(step).max()<1.e-7
    return dict(zip(names,beta.tolist()))


def summarize(rows):
    d=defaultdict(list)
    for r in rows:
        d[r['piece']].append([[-math.log(p if r['y'] else 1-p),float((p>.5)==r['y']) if p!=.5 else .5]
                              for p in r['pred'].values()])
    avg=np.mean([np.mean(v,axis=0) for v in d.values()],axis=0)
    return dict(n=len(rows),movements=len(d),by_model={k:dict(loss=round(float(loss),6),accuracy=round(float(acc),6))
                for k,(loss,acc) in zip(rows[0]['pred'],avg)})


def main():
    full=[r for r in map(json.loads,DATA.read_text().splitlines()) if r['dataset']=='concerts' and 'penult' in r and r['kind'] in ('PAC','IAC','HC')]
    rows=[];models=['time','genre','role','role_genre']
    for r in full:
        a,b=r['penult'],r['arrival']
        if (a['code']=='plain')==(b['code']=='plain'):continue
        r['y']=int(b['code']!='plain')
        r['design']={k:features(a,b,r['section'],r['kind'],r['genre'],k) for k in models}
        rows.append(r)
    groups={}
    for g in sorted({x['collection'] for x in rows}):
        train=[x for x in rows if x['collection']!=g]
        test=[x for x in rows if x['collection']==g]
        assert not {r['piece'] for r in train}&{r['piece'] for r in test}
        weights={k:fit(train,k) for k in models}
        for r in test:r['pred']={k:probability(weights[k],r['design'][k]) for k in models}
        groups[g]=summarize(test)
    summary=summarize(rows)
    loss=lambda model:summary['by_model'][model]['loss']
    pick='role' if loss('role')<min(loss('genre'),loss('time')) else ('genre' if loss('genre')<loss('time') else 'time')
    if loss('role_genre')<loss(pick):pick='role_genre'
    report=dict(source='DCMLab Couperin editions. Retain original credits and CC BY-NC-SA 4.0 terms.',
                task='Arrival marked, conditional on one marked side. Written score only.',
                digest=hashlib.sha256(DATA.read_bytes()).hexdigest(),matched=len(full),overall=summary,
                by_collection=groups,model=pick,weights=fit(rows,pick))
    for name,subset in [('same_duration',[r for r in rows if r['arrival']['d']==r['penult']['d']]),
                        ('internal',[r for r in rows if r['section']=='internal']),
                        ('fresh',[r for r in rows if r['fresh']]),
                        ('immediate',[r for r in rows if not r['intervening']])]:
        if subset:report[name]=summarize(subset)
    print(pick,summary,report.get('same_duration'))
    (OUT/'balance.json').write_text(json.dumps(report,indent=1)+'\n')


if __name__=='__main__':main()
