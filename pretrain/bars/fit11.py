"""Self-supervised conditional prediction of complete bars.

Train on written prefixes. Report normalized joint probabilities on the
second and later statements, averaged first inside works, then across works.
"""
from collections import Counter,defaultdict
import sys,time
from lab11 import *
import numpy as np
import bar26 as b

MODES=('constant','clock','local','recent','memory')
def load(split):
    rows=read('data/'+split+'-bars.json.gz')
    return [r for r in rows if r['count']]
def dataset(rows,mode='memory'):
    X=[];y=[];source=[];beats=[];pulse=[]
    for j,e in enumerate(rows):
        p=e['shape'];n=len(p)
        for h,target in enumerate(p):
            X.append(b.features(mode,e['bar'],e['total'],e['index'],n,p[:h],e['previous'],e['past'],e['left']))
            y.append(target);source.append(e['id']);beats.append(e['role']);pulse.append(j)
    return np.asarray(X,float),np.asarray(y,int),np.asarray(source),np.asarray(beats),np.asarray(pulse)
def mass(rows,role,ids,positions,exclude=None):
    # Context evidence capped by composer. Repeated statements have a
    # separate allocation so local notation cannot stand in for recall.
    w=np.zeros(len(role))
    for types,budget,cap in [(('local',),1450,240),(('key',),1200,560),(('voice','wind','canon'),440,220)]:
        m=np.isin(role,types)
        names=[rows[k]['composer'] for k in positions]
        if exclude:m&=np.array([s!=exclude for s in names])
        c=Counter(names[i] for i in np.nonzero(m)[0])
        raw=np.array([min(1.,cap/c[s]) if ok else 0. for s,ok in zip(names,m)])
        if raw.sum():w+=raw/raw.sum()*budget
    return w
def fit(x,y,s,steps=115):
    """Deterministic limited-memory BFGS. Multinomial conditional log loss."""
    w=np.zeros((x.shape[1],b.N));ridge=np.full((len(w),1),5.)
    ridge[0]=.18
    ridge[120:]=7.
    target=np.eye(b.N)[y]
    def fg(v):
        z=x@v
        z-=z.max(axis=1,keepdims=True)
        p=np.exp(z);tot=p.sum(1,keepdims=True)
        loss=s@(np.log(tot[:,0])-z[np.arange(len(y)),y])+.5*np.sum(v*v*ridge)
        g=x.T@((p/tot-target)*s[:,None])+ridge*v
        return float(loss),g
    def dot(a,c):return np.sum(a*c)
    cache=[]
    f,g=fg(w)
    for iteration in range(steps):
        if np.max(np.abs(g))<.0002:break
        alphas=[]
        q=g.copy()
        for dx,dg,rho in reversed(cache):
            a=rho*dot(dx,q);alphas.append(a);q-=a*dg
        if cache:
            u,v,_=cache[-1]
            q*=dot(u,v)/dot(v,v)
        else:q*=.0007
        for (dx,dg,rho),a in zip(cache,reversed(alphas)):q+=dx*(a-rho*dot(dg,q))
        a=1.
        slope=dot(g,q)
        if slope<=0:break
        while a>1e-8:
            z=w-a*q;f2,g2=fg(z)
            if f2<=f-.0001*a*slope:break
            a*=.5
        if a<=1e-8:break
        dx=z-w;dg=g2-g;prod=dot(dx,dg)
        if prod>1.e-12:cache=(cache+[(dx,dg,1./prod)])[-10:]
        f,w,g=f2,z,g2
    assert np.isfinite(f) and np.isfinite(w).all()
    return w,dict(iterations=iteration+1,loss=round(f,6),maxgrad=round(float(np.max(abs(g))),6))
def train(rows):
    X,y,ids,role,row=dataset(rows)
    dims={m:len(b.features(m,0,1,0,3,[],[],[],[]))for m in MODES}
    print('features',dims,'examples',len(y),flush=True)
    estimates={};report={}
    def run(key,mode,target,omit=None):
        s=mass(rows,role,ids,row,omit)
        w,r=fit(X[:,:dims[mode]],target,s)
        r['contributors']={n:round(float(s[ids==n].sum()),5)for n in sorted(set(ids.tolist()))}
        estimates[key]=dict(mode=mode,weights=w.round(10).tolist());report[key]=r
        print(key,r['iterations'],r['maxgrad'],flush=True)
    for mode in MODES:run(mode,mode,y)
    rng=np.random.default_rng(260411)
    shuffled=y.copy()
    buckets=defaultdict(list)
    for k,i in enumerate(row):buckets[(ids[k],len(rows[i]['shape']))].append(k)
    for v in buckets.values():shuffled[v]=y[rng.permutation(v)]
    for mode in MODES[2:]:run(mode+'-shuffled',mode,shuffled)
    for author in ('Bach','Pachelbel','Frescobaldi'):
        for mode in MODES[2:]:run(mode+'-without-'+author,mode,y,author)
    return estimates,report
def summarize(rows,models):
    rows=[r for r in rows if r['index']>0]
    x,y,ids,role,which=dataset(rows)
    prev=np.asarray([v for r in rows for v in r['past'][-1]])
    source_list=sorted(set(ids.tolist()))
    view={}
    def measure(key,p):
        assert p.shape==(len(y),b.N) and np.max(abs(p.sum(1)-1.))<1e-7
        nll=-np.log(p[np.arange(len(y)),y])
        hit=np.argmax(p,axis=1)==y
        again=(p[np.arange(len(y)),prev]-(y==prev))**2
        quiet=(p[:,0]-(y==0))**2
        z={}
        for work in source_list:
            subset=ids==work
            z[work]=dict(nll=float(nll[subset].mean()),accuracy=float(hit[subset].mean()),
                   repeat_brier=float(again[subset].mean()),rest_brier=float(quiet[subset].mean()))
        z['mean']={k:float(np.mean([s[k]for s in z.values()]))for k in z[source_list[0]]}
        view[key]=z
    for key,state in models.items():
        weights=np.asarray(state['weights'])
        p=b.probabilities(x[:,:len(weights)],weights)
        measure(key,p)
        if key=='local':
            measure('literal',.7*np.eye(b.N)[prev]+.3*p)
            last=np.asarray([a for r in rows for a in (r['previous'] or r['past'][-1])])
            measure('last-bar',.7*np.eye(b.N)[last]+.3*p)
    return dict(bars=len(rows),beats=len(y),works={i:int(sum(ids==i))for i in source_list},results=view)
def select(dev):
    scores=dev['results']
    pick='local'
    for m in MODES[3:]:
        if scores[m]['mean']['nll']<scores[pick]['mean']['nll']*.997:pick=m
    return pick
def display(result):
    s=result['results']
    for k,v in s.items():
        print(k,*(f'{r["nll"]:.4f}' for r in v.values()),f'{v["mean"]["repeat_brier"]:.4f}',flush=True)
def probe(rows):
    tr=rows[:48];X,y,*_=dataset(tr)
    w,d=fit(X,y,np.ones(len(y)),8)
    r=tr[0]
    shape=tuple(r['shape'])
    a=b.joint(w,'memory',r['bar'],r['total'],r['index'],len(shape),r['previous'],r['past'],r['left'],[shape])[0]
    z=np.log(b.probabilities(X,w)[range(len(shape)),y[:len(shape)]]).sum()
    assert abs(a-z)<1.e-8
    assert d['loss']<len(y)*np.log(17)
    # Changing any target can affect only later inputs.
    for x in tr:
        clone=dict(x,shape=[*x['shape'][:-1],16-x['shape'][-1]])
        assert np.array_equal(dataset([x])[0],dataset([clone])[0])
    # Feature prefixes agree with all restricted fits.
    for m in MODES[:-1]:
        v=dataset(tr,m)[0]
        assert np.array_equal(v,X[:,:v.shape[1]])
    print('fixture',len(y),d)
def train_and_select():
    check('before-fit')
    rows=load('train')
    probe(rows)
    all_models,stats=train(rows)
    write('fits/models.json.gz',all_models)
    write('fits/optimization.json',stats)
    models=read('fits/models.json.gz')
    dev=summarize(load('dev'),models)
    display(dev);chosen=select(dev)
    print('from dev:',chosen,flush=True)
    write('fits/dev.json',dev)
    write('fits/selection.json',dict(pick=chosen,objective='mean joint log loss per beat by work'))
def transfer():
    check('before-test')
    models=read('fits/models.json.gz')
    pick=read('fits/selection.json')['pick']
    result=summarize(load('test'),models)
    display(result)
    s=result['results']
    v=s[pick];base=s['local']
    rival=['clock','constant','literal','last-bar',pick+'-shuffled']
    passed=all(v['mean']['nll']<s[n]['mean']['nll']for n in rival)
    usable=passed and pick!='local' and v['mean']['nll']<base['mean']['nll']
    keys=list(result['works'])
    if usable:
        usable=sum(v[k]['nll']<base[k]['nll']for k in keys)>=2 and v['mean']['repeat_brier']<base['mean']['repeat_brier']
    leaves={}
    for work in ('Bach','Pachelbel','Frescobaldi'):
        suffix='-without-'+work
        leaves[work]=s[pick+suffix]['mean']['nll']-s['local'+suffix]['mean']['nll']
    result.update(pick=pick,base_checks=bool(passed),prior=bool(usable and max(leaves.values())<0),omissions=leaves)
    print('base and prior',passed,result['prior'],leaves)
    write('checks/transfer.json',result)
if __name__=='__main__':
    if sys.argv[1:]==['train']:train_and_select()
    elif sys.argv[1:]==['test']:transfer()
    else:raise SystemExit('choose train or test')
