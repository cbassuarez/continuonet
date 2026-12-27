"""R024 written upper parts, no player import. Uses frozen local archives only."""
from array import array
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

import numpy as np
import ornament24 as head

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SPECIAL=ROOT/'pretrain/specials'
DATA=ROOT/'local/specials/cadence-data'
PRIOR=ROOT/'pretrain/round022/cadence'
SEED=240901
sys.path[:0]=[str(SPECIAL),str(PRIOR)]
from cadence_sources import MORE, OLD, SOURCES, Skip, dcml, windows
import policy as prior22


def digest(path):
    h=sha256()
    with path.open('rb') as f:
        for buf in iter(lambda:f.read(65536),b''):
            h.update(buf)
    return h.hexdigest()


def save(name,data):
    (HERE/name).write_text(json.dumps(data,sort_keys=True,ensure_ascii=False,allow_nan=False,indent=1)+'\n')


def archive(family):
    path=OLD/'round-006/sources'/(SOURCES[family]+'.zip')
    assert digest(path)==MORE[family]
    return path


def transfer(family,prefix,counts):
    with ZipFile(archive(family)) as z:
        root=z.namelist()[0]
        for f in sorted(z.namelist()):
            if not (f.startswith(root+'notes/'+prefix) and f.endswith('.notes.tsv')):
                continue
            name=Path(f).name.removesuffix('.notes.tsv')
            group=name[:7] if family=='corelli' else re.match(r'op09n\d+swv\d+',name)[0]
            info=dict(source=name,work=family+'/'+group,corpus=family)
            try:
                bass,parts,pos=dcml(z.read(f),family,counts)
                rows=list(windows(info,bass,parts,pos,{},counts,(1,2,5,7)))
            except (Skip,AssertionError,ValueError) as error:
                counts['skip '+type(error).__name__]+=1
                continue
            counts['processed']+=1
            yield from rows


class Bank:
    def __init__(self):
        self.raw=array('d')
        self.labels=array('b')
        self.work=array('i')
        self.pairs=array('i')
        self.names={}
        self.files=set()
        self.excluded=Counter()
        self.n=0

    def add(self,r):
        a,b=r['bass']
        ranks=[]
        for i,(x,y) in enumerate(r['upper']):
            if r['meter'] is None or r['beat'] is None or not r['continuous'][i] or x<=a or y<=b:
                self.excluded['time, continuity or register']+=1
                continue
            keys=r['path'][i]
            assert keys[0]==x and keys[-1]==y and r['offsets'][i][-1]==r['dur'][0]
            labels=head.target(keys,r['offsets'][i],r['upper_attack'][i][1])
            self.labels.extend(-1 if t is None else t for t in labels)
            self.raw.extend((a,b,x,y,*r['dur'],r['meter'],r['beat']))
            self.work.append(self.names.setdefault(r['work'],len(self.names)))
            self.files.add((r['corpus'],r['source']))
            ranks.append((self.n,labels[0]))
            self.n+=1
        for (i,left),(j,right) in combinations(ranks,2):
            if left!=right:
                self.pairs.extend((j,i) if len(self.pairs)%4 else (i,j))

    def finish(self):
        self.raw=np.asarray(self.raw).reshape(-1,8)
        self.labels=np.asarray(self.labels).reshape(-1,6)
        self.work=np.asarray(self.work)
        self.pairs=np.asarray(self.pairs).reshape(-1,2)
        self.x=np.empty((self.n,len(head.features(self.raw[0]))))
        for j,row in enumerate(self.raw):
            self.x[j]=head.features(row)
        return dict(n=self.n,groups=len(self.names),scores=len(self.files),pairs=len(self.pairs),
                    excluded=self.excluded,down=int(np.sum(self.raw[:,1]-self.raw[:,0]==-1)))

    def select(self,k):
        if k==6:
            l,r=self.pairs.T
            return self.x[l]-self.x[r],self.labels[l,0].astype(float),self.work[l],l
        mask=self.labels[:,k]>=0
        return self.x[mask],self.labels[mask,k].astype(float),self.work[mask],np.where(mask)[0]


def read(report):
    splits=SPECIAL/'work-splits.json'
    verified=json.loads((PRIOR/'checks.json').read_text())
    assert digest(splits)==verified['split'] and digest(PRIOR/'weights.json')==verified['weights']
    report['inputs']=dict(r022=verified['weights'],split=verified['split'],**MORE)
    folds=json.loads(splits.read_text())
    banks=defaultdict(Bank)
    for name in ('other','rows','crim'):
        path=DATA/(name+'.jsonl')
        assert digest(path)==verified['inputs'][name]['sha256']
        report['inputs'][name]=verified['inputs'][name]['sha256']
        with path.open() as f:
            for row in map(json.loads,f):
                banks['crim' if name=='crim' else folds[row['work']]].add(row)
    report['archives']={}
    for family,prefix in [('corelli','op04'),('schutz','op09')]:
        c=report['archives'][prefix]=Counter()
        for r in transfer(family,prefix,c):
            banks[prefix].add(r)
    report['sources']={}
    seen=set()
    for name,bank in banks.items():
        assert not seen.intersection(bank.names)
        seen.update(bank.names)
        report['sources'][name]=bank.finish()
        print(name,report['sources'][name],flush=True)
    return banks


def mass(work,train):
    c=np.bincount(work)[work].astype(float)
    a=c**(-.5 if train else -1.)
    return a/a.mean()


def expit(z):
    return 1/(1+np.exp(np.clip(-z,-100,100)))


def solve(x,y,scale,intercept=True,verify=False):
    w=np.zeros(x.shape[1])
    lam=np.full_like(w,2.)
    if intercept:
        lam[0]=.05
    def f(w):
        z=x@w
        return scale@(np.logaddexp(0,z)-y*z)+.5*lam@(w*w)
    error=None
    if verify:
        v=np.linspace(-.1,.1,len(w))
        gradient=x.T@(scale*(expit(x@v)-y))+lam*v
        residuals=[]
        for j in (0,len(w)//2,len(w)-1):
            move=np.zeros_like(w)
            move[j]=1.e-5
            residuals.append(abs((f(v+move)-f(v-move))/2.e-5-gradient[j])/len(y))
        error=float(max(residuals))
        assert error<1.e-7
    for _ in range(40):
        p=expit(x@w)
        g=x.T@(scale*(p-y))+lam*w
        h=(x.T*(scale*p*(1-p)))@x+np.diag(lam)
        step=np.linalg.solve(h,g)
        if abs(step).max()<1.e-7:
            return w,error
        fx=f(w)
        for _ in range(30):
            if f(w-step)<=fx+1.e-8:
                break
            step*=.5
        else:
            raise ValueError('Damping failed')
        w-=step
    raise ValueError('No convergence')


def fit(k,train,dev):
    x,y,work,_=train.select(k)
    scale=mass(work,True)
    voice=k==6
    rng=np.random.default_rng(SEED+k)
    shuffled=y.copy()
    for group in np.unique(work):
        mask=work==group
        shuffled[mask]=rng.permutation(y[mask])
    result={}
    for name,width in [('clock',head.CLOCK),('source',head.SOURCE),('shuffled',x.shape[1]),('raw',x.shape[1])]:
        w,error=solve(x[:,:width],shuffled if name=='shuffled' else y,scale,
                      intercept=not voice,verify=name=='raw')
        result[name]=w
    result['prior']=.5 if voice else float(np.average(y,weights=scale))
    dx,dy,groups,_=dev.select(k)
    raw=dx@result['raw']
    cal,_=solve(raw[:,None] if voice else np.column_stack((np.ones(len(dy)),raw)),
                dy,mass(groups,False),intercept=not voice)
    result.update(slope=max(float(cal[-1]),1.e-5),intercept=0. if voice else float(cal[0]))
    return result,error


def score(k,bank,w,prior):
    x,y,grp,indices=bank.select(k)
    if not len(y):
        return dict(n=0)
    groups,ids=np.unique(grp,return_inverse=True)
    counts=np.bincount(ids)
    positive=np.bincount(ids,weights=y)
    scale=mass(grp,False)/len(y)
    p={n:expit(x[:,:len(w[n])]@w[n]) for n in ('clock','source','shuffled','raw')}
    p.update(prior=np.full_like(y,w['prior']),cal=expit((x@w['raw'])*w['slope']+w['intercept']))
    if k==0 or k==1:
        p['r022']=1-prior[indices,0] if k==0 else prior[indices,2]/(1-prior[indices,0])
    if k==6:
        left,right=bank.pairs.T
        a,b=prior[left,0],prior[right,0]
        p['r022_independent']=(1-a)*b/((1-a)*b+a*(1-b))
    def loss(p):
        a=np.clip(p,1.e-12,1.-1.e-12)
        values=-np.where(y>0,np.log(a),np.log1p(-a))
        return np.bincount(ids,weights=values)/counts
    def ece(p):
        return round(float(abs(np.bincount(np.minimum((10*p).astype(int),9),weights=scale*(p-y))).sum()),6)
    losses={n:loss(v) for n,v in p.items()}
    for j in (0,len(y)//2,len(y)-1):
        if k==6:
            l,r=bank.pairs[j]
            replay=head.choose(bank.raw[l],bank.raw[r])
            assert abs(1-replay-head.choose(bank.raw[r],bank.raw[l]))<1.e-10
        else:
            replay=head.predict(bank.raw[indices[j]])[head.HEADS[k]]
        assert abs(replay-p['cal'][j])<1.e-10
    return dict(n=len(y),positive=int(y.sum()),works=len(counts),
                informative=int(((positive>0)&(positive<counts)).sum()),
                mean_y=round(float(scale@y),6),mean_p=round(float(scale@p['cal']),6),
                nats={n:round(float(v.mean()),7) for n,v in losses.items()},
                brier={n:round(float(scale@((v-y)**2)),7) for n,v in p.items()},
                ece={n:ece(p[n]) for n in ('cal','raw')},
                wins={n:int((v>losses['cal']).sum()) for n,v in losses.items() if n!='cal'})


def accepted(row):
    if row['n']<60 or row['informative']<3 or min(row['positive'],row['n']-row['positive'])<30:
        return False
    losses=row['nats']
    return losses['cal']<min(losses[n] for n in ('clock','prior','shuffled')) and row['ece']['cal']<=.1


def main():
    plan=(HERE/'PLAN.md').read_bytes().split(b'\n## Additional incumbent check')[0]
    report=dict(plan=sha256(plan).hexdigest(),amended=digest(HERE/'PLAN.md'),seed=SEED,
                numpy=np.__version__,gradients={},metrics={})
    banks=read(report)
    fits={}
    weights={}
    for k,name in enumerate(head.HEADS):
        fits[name],report['gradients'][name]=fit(k,banks['train'],banks['dev'])
        w=fits[name]
        weights[name]=dict(weights=w['raw'].tolist(),slope=w['slope'],intercept=w['intercept'])
    save('weights.json',weights)
    head.load.cache_clear()
    assert head.load()==weights
    report['weights']=digest(HERE/'weights.json')
    for split,bank in banks.items():
        prior=np.vstack([prior22.predict(bank.raw[i:i+2048]) for i in range(0,len(bank.raw),2048)])
        scores=report['metrics'][split]={}
        for k,name in enumerate(head.HEADS):
            scores[name]=score(k,bank,fits[name],prior)
        print(split,{n:v.get('nats',{}).get('cal') for n,v in scores.items()},flush=True)
    report['gate']={n:all(accepted(report['metrics'][s][n]) for s in ('test','op04')) for n in head.HEADS}
    print('gate',report['gate'])
    save('metrics.json',report)


if __name__=='__main__':
    main()
