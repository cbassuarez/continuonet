"""Source-balanced, regularized comparisons. Lock all parameters before the later check."""
from pathlib import Path
import sys,numpy as np,json
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from extract112 import D,L,span,read,digest,pins,load,save
MODES=('bass','density','last','long')
TASKS=('line','active','given')
PENALTIES=(.002,.0002,.00002)
def inputs():
    return pins()|{k:digest(D/k) for k in ('FIT.md','fit112.py','fit.json','work.json','composer.json')}

class Data:
    def __init__(self,arm,strict=False):
        rows=[];group=[];names=[];rest=[];flags=[];end=[]
        X={mode:[]for mode in MODES}
        for k,r in read(arm).items():
            if strict and not r['strict']:continue
            for seq in r['staves']:
                hist=[]
                for b,y in seq:
                    for mode in X:
                        X[mode].append(span.features(b,hist,mode))
                    rows.append(y);group.append(r['group']);names.append(k)
                    rest.append(len(hist));end.append(b[20])
                    flags.append([not b[13],b[14],bool(hist and hist[-1][1][0]>=3),b[4]])
                    hist.append([b,y])
                    if len(hist)>8:hist.pop(0)
        self.x={k:np.asarray(w,float)for k,w in X.items()}
        n,ring,chord,line,voice,turn,wide=np.asarray(rows,dtype=int).T
        self.names=np.asarray(names);self.group=np.asarray(group)
        self.busy=n>=3;self.voice=voice;self.history=np.asarray(rest)
        self.y=dict(active=self.busy.astype(float),line=line.astype(float),given=line.astype(float))
        self.whole,self.long,self.prev,self.compound=np.asarray(flags,bool).T
    def mask(self,task):
        return self.busy.copy()if task=='given'else np.ones(len(self.group),bool)

def weights(groups):
    keys,g,cnt=np.unique(groups,return_inverse=True,return_counts=True)
    return (1./len(keys))/cnt[g]
def prob(z):return .5*(1+np.tanh(.5*z))
def loss(z,y):return np.logaddexp(0,z)-z*y
def fit(x,y,group,ridge):
    w=weights(group);a=np.zeros(x.shape[1]);penalty=np.full(x.shape[1],ridge)
    penalty[0]=0
    def cost(q):
        return float(w@loss(x@q,y)+.5*(q*penalty)@q)
    for j in range(32):
        p=prob(x@a)
        grad=x.T@(w*(p-y))+a*penalty
        hess=x.T@(x*(w*p*(1-p))[:,None])+np.diag(penalty)
        step=np.linalg.solve(hess,grad)
        if np.max(np.abs(grad))<1e-9:break
        f=cost(a);size=1.
        while cost(a-size*step)>f+1e-13:
            size*=.5
            if size<1.e-6:raise AssertionError('line search')
        a-=size*step
    assert np.max(np.abs(grad))<1e-7
    return a
def metrics(target,z,g):
    if not len(target):return None
    w=weights(g);p=prob(z);res=p-target
    bins=np.minimum(9,(10*p).astype(int))
    parts=np.bincount(bins,weights=res*w)
    return dict(loss=float(w@loss(z,target)),brier=float(w@res**2),calibration=float(np.abs(parts).sum()),
      mean=float(w@p),observed=float(w@target),spans=len(g),groups=len(np.unique(g)),events=int(target.sum()))
def measure(d,task,mode,a,detailed):
    mask=d.mask(task)
    z=d.x[mode]@a
    def section(idx,actual=d.y[task]):
        i=mask&idx
        return metrics(actual[i],z[i],d.group[i])
    result=dict(all=section(mask))
    if detailed:
        result.update(whole=section(d.whole),two=section(d.long),after=section(d.prev),compound=section(d.compound))
        if task!='active':result['voice']=section(mask,d.voice)
        result['by']={k:section(d.group==k) for k in sorted(set(d.group[mask]))}
    return result
def score(r):
    return .5*sum(r[k]['all']['loss']for k in ('work','composer'))
def compare(base,new):
    m=base['all'];p=new['all']
    return (p['loss']<m['loss'] and p['brier']<=m['brier']+.002
            and p['calibration']<=m['calibration']+.01)
def shorter(options):
    best=min(map(score,options.values()))
    return next(m for m,a in options.items() if score(a)<=best+.0002)
def train():
    panels={k:Data(k)for k in ('fit','work','composer')}
    trained={};report={};locked={}
    for task in TASKS:
        place=report[task]={}
        d=panels['fit'];i=d.mask(task)
        target=d.y[task][i];group=d.group[i]
        p=weights(group)@target
        a=np.zeros(d.x['bass'].shape[1]);a[0]=np.log(p/(1-p))
        place['constant']={k:measure(v,task,'bass',a,True)for k,v in panels.items()}
        trained[task]={'constant':a.tolist()}
        for mode in MODES:
            options=[];vectors=[]
            for ridge in PENALTIES:
                coef=fit(d.x[mode][i],target,group,ridge)
                coefficients=coef.astype(np.float32).astype(np.float64)
                vectors.append(coefficients)
                one={k:measure(v,task,mode,coefficients,False)for k,v in panels.items()}
                options.append(dict(ridge=ridge,score=score(one),**one))
            j=min(range(len(options)),key=lambda j:options[j]['score'])
            a=vectors[j]
            trained[task][mode]=a.tolist()
            place[mode]=dict(ridge=PENALTIES[j],trials=options,
                **{k:measure(v,task,mode,a,True)for k,v in panels.items()})
        sel=shorter({k:place[k]for k in ('last','long')})
        movement=all(place[sel][arm]['all']['loss']<place['density'][arm]['all']['loss'] for arm in ('work','composer'))
        allowed=[m for m in ('density','last','long')if (m=='density'or (movement and m==sel))
            and all(compare(place['bass'][arm],place[m][arm])for arm in ('work','composer'))]
        pick=shorter({m:place[m]for m in allowed})if allowed else None
        locked[task]=dict(pick=pick,shape=sel,shapePassed=movement)
        print(task,locked[task])
        for name,m in place.items():
            print(name,[(k,round(m[k]['all']['loss'],5),round(m[k]['all']['calibration'],5))for k in panels])
    save('fit112',dict(inputs=inputs(),report=report))
    save('vectors',trained)
    save('lock',dict(report=digest(D/'fit112.json'),values=digest(D/'vectors.json'),choices=locked))
if __name__=='__main__':train()
