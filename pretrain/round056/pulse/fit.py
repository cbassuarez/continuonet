"""Pretrain on simple pulses. Adapt to compound meter with a fixed shrinkage penalty."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
import gzip, json, os, sys
import numpy as np
D=Path(__file__).resolve().parent
ROOT=D.parents[2]
P=ROOT/'local/round055/player-f064816d40a2'
L=ROOT/'local/round056/pulse'
sys.path[:0]=[str(D),str(P)]
import meter12 as old,shape56 as head
def digest(path):return sha256(path.read_bytes()).hexdigest()
def write(file,data):file.write_text(json.dumps(data,sort_keys=True,indent=1,allow_nan=False)+'\n')
def rows():
    inv=json.loads((D/'inventory.json').read_bytes())
    raw=gzip.decompress((L/'onsets.json.gz').read_bytes())
    assert sha256(raw).hexdigest()==inv['rows'] and digest(D/'scan.py')==inv['source']
    seen={}
    for key,series in json.loads(raw).items():
        group=inv['files'][key]['group']
        for sig,bars in series:
            # Reset after every excluded or abbreviated measure. Include empty pulses.
            n,d=map(int,sig.split('/'))
            width=head.width(dict(time_signature=sig,meter=4*n/d))
            period=3840*n//(d*width)
            count=period*len(bars)
            history=[]
            signature=(sig,tuple(map(tuple,bars)))
            if len(bars)>2 and signature in seen:assert group==seen[signature],(group,seen[signature])
            seen[signature]=group
            for events in bars:
                for start in range(0,width*period,width):
                    j=len(history)
                    x=head.features(j,period,history)
                    base=old.feature(j,count,j==count-1,0,1,history,[],period)
                    y=old.classify(old.positions(events,start,width))
                    yield group,sig,x,base,y
                    history.append(y)

def fit(x,y,g,initial=None):
    w=initial.copy() if initial is not None else np.zeros((x.shape[1],10))
    mass=weights(g)
    targets=np.eye(10)[y]
    center=w.copy()
    m=v=0.
    for t in range(1,161):
        grad=x.T@((old.soft(x@w)-targets)*mass[:,None])+6*(w-center)
        m=.9*m+.1*grad
        v=.99*v+.01*grad*grad
        w-=.065*m/(1-.9**t)/(np.sqrt(v/(1-.99**t))+1.e-8)
    return w

def weights(g):
    counts=Counter(g)
    return np.array([len(g)/len(counts)/counts[k] for k in g])

def quantize(w):
    scale=np.maximum(np.max(np.abs(w),axis=0),1.e-10)/127
    return dict(matrix=np.rint(w/scale).astype(int).tolist(),scale=scale.tolist(),names=old.NAMES)
def stats(z,y):
    p=old.soft(z)
    peak=p.max(axis=1);ok=p.argmax(axis=1)==y
    conf=sum(abs((ok[v]-peak[v]).sum()) for i in range(10) if (v:=(peak*10).astype(int)==i).any())/len(y)
    return dict(loss=float(-np.log(p[np.arange(len(y)),y]).mean()),
                accuracy=float(ok.mean()),calibration=float(conf),
                brier=float(((p-np.eye(10)[y])**2).sum(axis=1).mean()))
def main():
    manifest=json.loads((P/'r055/manifest.json').read_bytes())
    for name in ('models/meter12.json','meter12.py'):assert digest(P/name)==manifest['files'][name]
    os.chdir(P)
    group,sig,x,base,y=zip(*rows())
    X,B,Y,G=np.array(x,float),np.array(base,float),np.array(y),np.array(group)
    compound=np.array([s.endswith('/8') for s in sig])
    train=np.array([g.startswith('fit|') for g in group])
    simple=train&~compound
    tune=train&compound
    held=~train&compound
    frozen=fit(X[simple],Y[simple],G[simple])
    adapted=fit(X[tune],Y[tune],G[tune],frozen)
    def counts(mask):
        return dict(works=len(set(G[mask])),pulses=int(mask.sum()),classes=dict(Counter(old.NAMES[y] for y in Y[mask])),
                    meters=dict(Counter(np.array(sig)[mask].tolist())))
    print('pulses',counts(simple),counts(tune),counts(held),flush=True)
    report=dict(pulses=dict(simple=counts(simple),tune=counts(tune),held=counts(held)),scores={},folds={},
        code={name:digest(D/name) for name in ('scan.py','inventory.json','fit.py','shape56.py','../PLAN.md')},
        parent=manifest['sha256'],seed=56001)
    # Finite differences on a fixed small fit including the regularizer.
    xx=X[tune][:48]; yy=np.eye(10)[Y[tune][:48]]
    w=adapted.copy()
    def loss():
        return -(yy*np.log(old.soft(xx@w))).sum()+3*((w-frozen)**2).sum()
    grad=xx.T@(old.soft(xx@w)-yy)+6*(w-frozen)
    errors=[]
    for a,b in ((0,1),(2,3),(11,4),(22,7),(33,9)):
        h=1.e-5; w[a,b]+=h;u=loss();w[a,b]-=2*h;v=loss();w[a,b]+=h
        errors.append(float(abs((u-v)/(2*h)-grad[a,b])))
    assert max(errors)<1.e-6
    report['gradient_error']=max(errors)
    def marginal(mask):
        return np.log(np.bincount(Y[mask],weights=weights(G[mask]),minlength=10)+.5)
    write(D/'pulse56.json',quantize(adapted))
    rounded=head.weights()
    rng=np.random.default_rng(56001)
    shuffle=X.copy()
    for g in sorted(set(G[tune])):
        m=np.flatnonzero((G==g)&tune)
        shuffle[m,8:]=X[rng.permutation(m),8:]
    models=dict(frozen=frozen,adapted=adapted,byte=rounded,
        scratch=fit(X[tune],Y[tune],G[tune]),phase=fit(X[tune,:8],Y[tune],G[tune]),
        shuffle=fit(shuffle[tune],Y[tune],G[tune],frozen))
    for g in sorted(set(G[held])):
        mask=(G==g)&held
        z={k:X[mask,:len(w)]@w for k,w in models.items()}
        z['marginal']=np.tile(marginal(tune),(int(mask.sum()),1))
        z['inherited']=sum(a*(B[mask,:len(w)]@w) for a,w in zip((.6,.4),old.model()[1:],strict=True))
        report['scores'][g]=dict(n=int(mask.sum()),metrics={k:stats(v,Y[mask]) for k,v in z.items()},
          rounding_changes=int((z['byte'].argmax(1)!=z['adapted'].argmax(1)).sum()))
    for g in sorted(set(G[tune])):
        leave=G!=g
        test=tune&~leave
        a,b=simple&leave,tune&leave
        prior=frozen if np.array_equal(a,simple) else fit(X[a],Y[a],G[a])
        updated=fit(X[b],Y[b],G[b],prior)
        z=dict(adapted=X[test]@updated,frozen=X[test]@prior,
               marginal=np.tile(marginal(b),(int(test.sum()),1)))
        report['folds'][g]=dict(n=int(test.sum()),metrics={k:stats(v,Y[test]) for k,v in z.items()})
    def summary(values):
        rows=list(values)
        return {k:float(np.mean([v['metrics'][k]['loss'] for v in rows])) for k in rows[0]['metrics']}
    mean=report['means']={part:summary(v for g,v in report['scores'].items() if g.startswith(part+'|')) for part in ('test','external')}
    mean['folds']=summary(report['folds'].values())
    t=mean['test'];cv=mean['folds']
    report['approved']=bool(t['adapted']<min(t['frozen'],t['inherited'],t['marginal']) and
        cv['adapted']<cv['marginal'] and t['byte']-t['adapted']<.01)
    report['model']=digest(D/'pulse56.json')
    write(D/'results.json',report)
    print(mean,report['approved'])
if __name__=='__main__':main()
