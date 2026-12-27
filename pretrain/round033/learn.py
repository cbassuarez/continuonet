"""R033 onset timing. Hold whole composers out of both heads at once."""
from collections import Counter,defaultdict
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import gzip,json,math,sys
import numpy as np
HERE=Path(__file__).resolve().parent
LOCAL=HERE.parents[1]/'local/round033'
sys.path.insert(0,str(HERE))
from pulse33 import family,predict,vector
read=lambda f:json.loads(f.read_bytes())
digest=lambda f:sha256(f.read_bytes()).hexdigest()

def regress(x,y,mass,classes):
    # Baseline-category Newton solver, as in specials/left/fit.py.
    x=np.asarray(x,dtype=float)
    mass=np.asarray(mass)
    w=np.zeros((classes-1,x.shape[1]))
    ridge=np.full_like(w,2.)
    ridge[:,0]=.25
    truth=np.eye(classes)[y]
    for _ in range(30):
        logits=np.column_stack([np.zeros(len(x)),x@w.T])
        values=np.exp(logits-logits.max(axis=1,keepdims=True))
        prob=(values/values.sum(axis=1,keepdims=True))[:,1:]
        gradient=((prob-truth[:,1:])*mass[:,None]).T@x+ridge*w
        hessian=np.block([[(x.T*(mass*p*((i==j)-q)))@x for j,q in enumerate(prob.T)]
                          for i,p in enumerate(prob.T)])+np.diag(ridge.ravel())
        step=np.linalg.solve(hessian,gradient.ravel()).reshape(w.shape)
        w-=step
        if abs(step).max()<1e-8:break
    assert np.isfinite(w).all() and abs(step).max()<1e-6
    return w.tolist()

def train(keys,kind):
    shuffled=kind=='shuffle'
    if shuffled:kind='full'
    data=[]
    for k in keys:
        pairs=[r[3:5] for r in rows[k]]
        if shuffled:
            gen=np.random.default_rng(int(sha256(('r033'+k).encode()).hexdigest()[:16],16))
            gen.shuffle(pairs)
        for (sig,j,past,*_),(y,z) in zip(rows[k],pairs,strict=True):
            data.append((k,sig,j,past,y,z))
    def fit(third):
        count=Counter(r[0] for r in data if not third or r[4])
        works=Counter(meta[k]['composer'] for k in count)
        x,y,mass=[],[],[]
        for k,sig,j,past,a,b in data:
            if third and not a:continue
            x.append(vector(sig,j,past,meta[k]['label'],kind,a if third else 0))
            y.append(b if third else a)
            mass.append(min(1.,100/(works[meta[k]['composer']]*count[k])))
        return regress(x,y,mass,2 if third else 4)
    return dict(kind=kind,next=fit(False),third=fit(True))

def i8(model):
    def head(rows):
        packed=[]
        for a,*w in rows:
            step=max(map(abs,w))/127 or 1.
            q=[round(v/step) for v in w]
            assert max(map(abs,q))<=127
            packed.append([a,step,q])
        return dict(rows=packed)
    return dict(kind=model['kind'],next=head(model['next']),third=head(model['third']))

def evaluate(k,models,sig_filter=None):
    c=meta[k]['label']
    d=family(rows[k][0][0]).replace(c,'')
    scores=defaultdict(lambda:defaultdict(list))
    def add(key,**metrics):
        for name,value in metrics.items():scores[key][name].append(float(value))
    @lru_cache(None)
    def prob(name,r,j,past):
        return predict(models['full' if name=='swap' else name],r,j,past,d if name=='swap' else c)
    for r,j,past,y,z,_ in rows[k]:
        if sig_filter and r!=sig_filter:continue
        base,conditional=prob('full',r,j,past)
        for name in [*models,'swap']:
            p,q=prob(name,r,j,past)
            add(name,loss=-math.log(p[y]),brier=sum((v-(i==y))**2 for i,v in enumerate(p)),
                expectedBreak=1-p[0],actualBreak=y!=0)
            if y:
                add(name,thirdLoss=-math.log(q[y] if z else 1-q[y]),thirdBrier=(q[y]-z)**2,
                    expectedThird=q[y],actualThird=z)
            if name=='i8':
                add(name,changedTop=np.argmax(p)!=np.argmax(base),
                    maxDelta=max(abs(t-u) for t,u in zip(base+conditional,p+q)))
    return {key:{name:max(v) if name=='maxDelta' else sum(v)/len(v) for name,v in metrics.items()}
            for key,metrics in scores.items()}

def average(records):
    result=defaultdict(lambda:defaultdict(list))
    for record in records:
        for key,metrics in record.items():
            for name,v in metrics.items():result[key][name].append(v)
    return {key:{name:max(v) if name=='maxDelta' else sum(v)/len(v) for name,v in metrics.items()}
            for key,metrics in result.items()}

def study(group,unique):
    global rows
    rows={k:[r for r in v if family(r[0])==group and (not unique or r[-1])]
          for k,v in pulses.items() if meta[k]['label'] in group}
    rows={k:v for k,v in rows.items() if v}
    keys=[k for k in rows if meta[k]['partition']=='fit']
    @lru_cache(None)
    def models(composer):
        available=[k for k in keys if meta[k]['composer']!=composer]
        assert {meta[k]['label'] for k in available}==set(group)
        fitted={kind:train(available,kind) for kind in ('meter','history','title','full','shuffle')}
        fitted['i8']=i8(fitted['full'])
        return fitted
    evaluations={}
    groups=defaultdict(lambda:defaultdict(list))
    for k in rows:
        m=meta[k]
        who=m['composer']
        candidate=models(who)
        evaluations[k]=result=evaluate(k,candidate)
        tag=m['partition']+'-'+m['label']
        groups[tag][who].append(result)
        groups[tag+'-'+m['role']][who].append(result)
        for sig in sorted({r[0] for r in rows[k]}):
            groups[tag+'-'+sig][who].append(evaluate(k,candidate,sig))
        if who=='couperin' or k in ('4593716','4671244'):
            groups['check-'+who+'-'+m['label']][who].append(result)
    means={tag:average([average(a) for a in by.values()]) for tag,by in groups.items()}
    counts={tag:len(by) for tag,by in groups.items()}
    sides=[means['fit-'+c] for c in group]
    gate=dict(composers=all(counts['fit-'+c]>=3 for c in group),
              history=all(m['full']['loss']<m['history']['loss'] and
                          m['full']['brier']<m['history']['brier'] for m in sides),
              swap=all(m['full']['loss']<m['swap']['loss'] for m in sides))
    print(group,'distinct' if unique else 'all',gate)
    for t,m in means.items():
        if t.count('-')==1 or t.startswith('check-'):
            print(t,' '.join(f"{a}={m[a]['loss']:.4f}" for a in ('meter','history','full','swap','i8')))
    return dict(gate=gate,means=means,composers=counts,works=evaluations),models(None)

if __name__=='__main__':
    inventory=read(HERE/'inventory.json')
    for line in (HERE/'inputs.sha256').read_text().splitlines():
        v,path=line.split('  ')
        assert digest(HERE.parents[1]/path)==v
    assert inventory['pins']==digest(HERE/'inputs.sha256') and inventory['code']==digest(HERE/'collect.py')
    raw=gzip.decompress((LOCAL/'pulses.json.gz').read_bytes())
    assert sha256(raw).hexdigest()==inventory['sha256']
    pulses=json.loads(raw)
    meta=inventory['works']
    assert pulses.keys()==meta.keys()
    report=dict(inventory=digest(HERE/'inventory.json'),code=digest(HERE/'learn.py'),
                runtime=digest(HERE/'pulse33.py'))
    weights={}
    for g in ('CP','SG'):
        allrows,model=study(g,False)
        distinct,_=study(g,True)
        report[g]=dict(all=allrows,distinct=distinct,
            passes=all(all(d['gate'].values()) for d in (allrows,distinct)))
        weights[g]={k:model[k] for k in ('full','history','i8')}
    file=HERE/'pulse33.json'
    file.write_text(json.dumps(weights,sort_keys=True,separators=(',',':'))+'\n')
    assert read(file)==weights
    report['weights']=digest(file)
    (HERE/'results.json').write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
