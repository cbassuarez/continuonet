"""MR09. Learn the written path into a known cadence, conditional on both sites."""
from collections import defaultdict,Counter
from fractions import Fraction
from pathlib import Path
import math,json,hashlib
import numpy as np

HOME=Path(__file__).resolve().parents[2]/'local/rhythm'
OUT=HOME/'micro-09'
PAIRS=HOME/'micro-07/marks/pairs.jsonl'
SCORE=HOME/'micro-05/score/rows.jsonl'
LABELS=['direct','anticipate','return','step','other']
MODELS=['meter','approach','unmarked','joint']


def save(path,o):
    path.write_text(json.dumps(o,indent=1,ensure_ascii=False,allow_nan=False)+'\n')


def context(d,top,goal,low,bass,before,accent,triple,final,mark,answer):
    return dict(d=d,top=top,goal=goal,low=low,bass=bass,before=before,accent=accent,
                triple=triple,final=final,mark=mark,answer=answer)


def design(c,mode):
    u,v=c['top'],c['goal']
    x=[1.,np.clip(math.log2(c['d']),-3.,2.),c['accent'],c['triple'],c['final']]
    if mode=='meter':return x
    prior=0 if c['before'] is None else u-c['before']
    a=None if c['low'] is None else (u-c['low'])%12
    x.extend([prior==0,0<abs(prior)<=2,prior>0,a==7,a in (3,4),a==5,a==0])
    if mode!='unmarked':x.append(c['mark'])
    if mode=='approach':return x
    b=None if c['bass'] is None else (v-c['bass'])%12
    x.extend([b==0,b in (3,4),b==7,v-u==1,v-u==-2,v==u,v>u,abs(v-u)>2,
              c['low'] is not None and c['bass'] is not None and (c['bass']-c['low'])%12==5])
    if mode=='joint':x.extend([c['answer'],c['mark'] and c['answer']])
    return x


def samples():
    streams=defaultdict(list)
    for r in map(json.loads,SCORE.read_text().splitlines()):
        streams[r['name'],r['voice'],r['segment']].append(r)
    lookup={(name,q['chord_id']):(s,i) for (name,voice,seg),s in streams.items() for i,q in enumerate(s)}
    out=[]
    for p in map(json.loads,PAIRS.read_text().splitlines()):
        if not p.get('linked') or p['kind'] not in ('PAC','IAC','HC'):continue
        a,b=p['penult'],p['arrival']
        seq,i=lookup[p['piece'],a['chord_id']]
        end,j=lookup[p['piece'],b['chord_id']]
        assert seq is end and j-i-1==p['intervening']
        if seq[j]['tie_uncertain']:continue
        start=Fraction(p['harmony_q']);finish=Fraction(p['t_q']);dur=finish-start
        pitches=[max(q['keys']) for q in seq[i:j+1]]
        rel=[m-pitches[-1] for m in pitches]
        f=[float((finish-Fraction(q['t_q']))/dur) for q in seq[i+1:j]]
        assert all(0<k<1 for k in f)
        label=('direct' if j==i+1 else 'anticipate' if rel[-2]==0 else
               'return' if len(rel)>=4 and rel[-2]==rel[0] and any(x!=rel[0] for x in rel[1:-2]) else
               'step' if abs(rel[-2])<=2 else 'other')
        before=max(seq[i-1]['keys']) if i else None
        c=context(float(dur),pitches[0],pitches[-1],a['bass'],b['bass'],before,b['beat']==0,
             b['timesig'].split('/')[0] in ('3','6','9'),p['section']=='final',a['code']!='plain',b['code']!='plain')
        out.append(dict(piece=p['piece'],group=p['collection'],bar=b['mn'],data=p['dataset'],
                        at=p['t_q'],role=p['kind'],path=rel,remaining=f,c=c,y=LABELS.index(label),label=label))
    return out


def softmax(x):
    f=np.exp(x-x.max(1,keepdims=True))
    return f/f.sum(1,keepdims=True)


def fit(rows,mode):
    X=np.array([design(r['c'],mode) for r in rows],float)
    Y=np.eye(len(LABELS))[[r['y'] for r in rows]]
    counts=Counter(r['piece'] for r in rows)
    w=np.array([len(rows)/len(counts)/counts[r['piece']] for r in rows])
    # Reference category is "other". Use the same penalty in every comparison.
    k=len(LABELS)-1
    B=np.zeros((k,X.shape[1]));lam=np.full_like(B,4.);lam[:,0]=.01
    for _ in range(36):
        P=softmax(np.column_stack([X@B.T,np.zeros(len(X))]))[:,:k]
        g=((P-Y[:,:k])*w[:,None]).T@X+lam*B
        H=np.block([[X.T@((w*P[:,a]*((a==b)-P[:,b]))[:,None]*X)
                        for b in range(k)] for a in range(k)])+np.diag(lam.ravel())
        delta=np.linalg.solve(H,g.ravel()).reshape(B.shape)
        B-=delta
        if abs(delta).max()<1.e-7:break
    assert abs(delta).max()<1.e-6
    return B.tolist()


def predict(weights,mode,c):
    return softmax(np.array([list(np.array(weights)@np.array(design(c,mode)))+[0.]]))[0]


def evaluate(rows):
    pieces=defaultdict(list)
    for r in rows:
        pieces[r['piece']].append([[-math.log(p[r['y']]),float(np.argmax(p)==r['y'])] for p in r['scores'].values()])
    mean=np.mean([np.mean(s,axis=0) for s in pieces.values()],axis=0)
    return dict(n=len(rows),pieces=len(pieces),by_model={k:dict(loss=round(float(l),5),accuracy=round(float(a),5))
            for k,(l,a) in zip(MODELS,mean)})


def main():
    rows=samples()
    concerts=[r for r in rows if r['data']=='concerts']
    keyboard=[r for r in rows if r['data']=='clavecin']
    metrics={}
    for group in sorted({r['group'] for r in concerts})+['keyboard']:
        train=[r for r in concerts if r['group']!=group]
        test=keyboard if group=='keyboard' else [r for r in concerts if r['group']==group]
        assert not {r['piece'] for r in test}&{r['piece'] for r in train}
        W={k:fit(train,k) for k in MODELS}
        for r in test:r['scores']={k:predict(w,k,r['c']).tolist() for k,w in W.items()}
        metrics[group]=evaluate(test)
    overall=evaluate(concerts)
    loss=lambda k:overall['by_model'][k]['loss']
    eligible=loss('joint')<min(loss('approach'),loss('meter'))
    patterns=defaultdict(Counter)
    for r in concerts:
        patterns[(r['path'][0],r['label'])][(tuple(r['path']),tuple(r['remaining']))]+=1
    units=[dict(offset=k,label=lab,path=list(line),remaining=list(f),n=n)
           for (k,lab),counts in sorted(patterns.items()) for (line,f),n in counts.most_common() if n>=2]
    save(OUT/'fit.json',dict(overall=overall,by_group=metrics,eligible=eligible,counts=Counter(r['label'] for r in concerts),
         placements={str(a)+str(b):evaluate([r for r in concerts if r['c']['mark']==a and r['c']['answer']==b])
              for a in (0,1) for b in (0,1)},
         source={str(p.relative_to(HOME)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [SCORE,PAIRS]}))
    save(OUT/'model.json',dict(source='DCMLab Couperin concerts. CC BY-NC-SA 4.0, see MR09.md',eligible=eligible,
         labels=LABELS,weights=W,units=units))
    (OUT/'paths.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
    print(overall,metrics['keyboard'],eligible,flush=True)


if __name__=='__main__':main()
