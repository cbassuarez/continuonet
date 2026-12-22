"""Classify the first supporting pitch change with grouped evaluation."""
from lab12 import *
from collections import Counter,defaultdict
import sys
import numpy as np
import answer27 as law
MODES=law.MODES
WEIGHT={'mxl':560,'frescobaldi':620,'scarlatti':420,'corelli':560,'schutz':300,
        'seils':315,'monteverdi':315,'jrp':610}
OMIT=('mxl','frescobaldi','scarlatti','corelli','jrp')
def dataset(name):
    rows=read('data/'+name+'.json.gz')
    if name=='train':rows+=read('data/sonatas.json.gz')
    return rows
def source(r):
    s=r['family']
    return 'mxl'if s.startswith('mxl-')else s
def sample(rows,omit):
    # Every scored bass contributes at most once before work capping.
    c=Counter();raw=[];total=Counter()
    for r in rows:c[r['group']]+=1./r['share']
    for r in rows:
        a=min(1.,100/c[r['group']])/r['share']
        raw.append(a);total[source(r)]+=a
    w=np.asarray([0. if source(r)==omit else a*WEIGHT[source(r)]/total[source(r)]for a,r in zip(raw,rows)])
    return w*(sum(WEIGHT.values())/w.sum())
def matrix(rows):
    X=np.asarray([law.features(r['x'],'context')for r in rows],float)
    dims={m:len(law.features(rows[0]['x'],m))for m in MODES}
    y=np.asarray([r['target']for r in rows])
    assert np.isfinite(X).all()
    return X,dims,y
def fit(x,y,mass,steps=24):
    """Multinomial Newton step with stay as reference and ridge on contrasts."""
    good=mass>0
    x=x[good];y=np.eye(3)[y[good]];s=mass[good]
    k=x.shape[1]
    w=np.zeros((k,3))
    reg=np.full(k,4.5);reg[0]=.3
    def value(w):
        p=law.probabilities(x,w)
        return -s@np.log((p*y).sum(axis=1))+.5*reg@(w*w).sum(axis=1),p
    score,p=value(w)
    for i in range(steps):
        g=x.T@(s[:,None]*(p-y))+reg[:,None]*w
        if np.max(abs(g[:,1:]))<.00005:break
        def h(a,b):
            scale=s*p[:,a]*(float(a==b)-p[:,b])
            H=x.T@(scale[:,None]*x)
            if a==b:H+=np.diag(reg)
            return H
        aa=h(1,1);bb=h(2,2);ab=h(1,2)
        H=np.block([[aa,ab],[ab.T,bb]])
        delta=np.linalg.solve(H,g[:,1:].T.reshape(-1)).reshape(2,k).T
        rate=1.
        while rate>1e-7:
            v=w.copy();v[:,1:]-=rate*delta
            t,q=value(v)
            if t<=score:break
            rate*=.5
        if rate<=1.e-7:break
        score,p,w=t,q,v
    return w.round(10).tolist(),dict(steps=i+1,loss=float(score),max_gradient=float(abs(g[:,1:]).max()))
def probe(rows):
    from copy import deepcopy
    small=rows[:250];x,n,y=matrix(small)
    w,stats=fit(x,y,np.ones(len(y)),3)
    p=law.probabilities(x,w)
    for j,r in enumerate(small):
        assert np.allclose(p[j],law.predict(r['x'],dict(feature='context',w=w)),atol=1e-10,rtol=0)
        for m in MODES:assert np.array_equal(x[j,:n[m]],law.features(r['x'],m))
        r2=deepcopy(r);r2.update(target=(r['target']+1)%3,at=-99,description='unknown')
        assert np.array_equal(x[j],law.features(r2['x'],'context'))
    return dict(n=len(small),fit=stats)
def train(rows):
    X,dims,y=matrix(rows);stats={'probe':probe(rows)};models={}
    shuffle=y.copy();buckets=defaultdict(list);rng=np.random.default_rng(271750)
    for i,r in enumerate(rows):
        x=r['x'];buckets[r['family'],x['length'],min(len(x['guide']),5)].append(i)
    for v in buckets.values():shuffle[v]=y[rng.permutation(v)]
    stats['corrupted']=int(sum(shuffle!=y))
    for omit in (None,*OMIT):
        s=sample(rows,omit);suffix='-without-'+omit if omit else ''
        for m in MODES:
            if omit and m=='plain':continue
            X1=X[:,:dims[m]]
            for control in ([False,True] if not omit and m in ('interval','context')else[False]):
                tag=m+suffix+('-shuffle' if control else '')
                w,r=fit(X1,shuffle if control else y,s)
                stats[tag]=r
                models[tag]=dict(feature=m,w=w)
                print(tag,r['steps'],round(r['max_gradient'],7),flush=True)
    weights=sample(rows,None)
    stats['mass']={k:round(float(sum(v for v,r in zip(weights,rows)if r['family']==k)),6)for k in sorted(set(r['family'] for r in rows))}
    return models,stats
def identity(r):
    return r['family'].removeprefix('mxl-').lower()
def evaluate(rows,models):
    X,dim,y=matrix(rows)
    families=sorted(set(identity(r)for r in rows))
    report={};w=np.array([1./r['share']for r in rows])
    quantities=np.asarray([len(r['x']['guide'])-1 for r in rows])
    clear=np.array([all((x['guide'][0][1]-x['support'])*(m-x['support'])>0 for a,m in x['guide'])for x in (r['x']for r in rows)])
    for label,condition in [('all',quantities>0),('running',quantities>=2),('clear',clear)]:
        indexes=defaultdict(list);source=defaultdict(set)
        for i,r in enumerate(rows):
            if condition[i]:
                f=identity(r);indexes[f,r['group']].append(i);source[f].add(r['group'])
        vectors={}
        for f in families:
            v=np.zeros(len(rows))
            for group in source[f]:
                a=indexes[f,group];v[a]=w[a]/sum(w[a])
            if v.sum():vectors[f]=v/v.sum()
        if not vectors:continue
        vectors['macro']=np.mean(list(vectors.values()),axis=0)
        keys=[f for f in vectors if f in ('bach','buxtehude','rameau','sweelinck','scheidt','jacquet de la guerre','frescobaldi')]
        vectors['keyboard']=np.mean([vectors[k]for k in keys],axis=0)
        sub=report[label]=dict(questions=int(sum(condition)),groups={k:len(v)for k,v in source.items()},results={})
        for tag,params in models.items():
            p=law.probabilities(X[:,:dim[params['feature']]],params['w'])
            metrics=np.stack([-np.log(p[np.arange(len(y)),y]),np.square(p[:,0]-(y==0)),
                np.square(p[:,1]-(y==1)),np.square(p[:,2]-(y==2)),y==p.argmax(1),
                p[:,0],y==0,p[:,1],y==1,p[:,2],y==2],axis=1)
            fields=('nll','hold_brier','together_brier','apart_brier','accuracy','p_no_change','no_change','p_with','with','p_independent','independent')
            sub['results'][tag]={f:dict(zip(fields,(vec@metrics).tolist()))for f,vec in vectors.items()}
    return report
def choose(dev):
    s=dev['all']['results']
    score=lambda k:s[k]['macro']['nll']+s[k]['keyboard']['nll']
    return 'context'if score('context')<score('interval')*.997 else 'interval'
def display(result):
    for key,rows in result.items():
        print(key,rows['questions'],list(rows['results']['clock']))
        for m,d in rows['results'].items():
            if '-without-' not in m:print(m,*(round(x['nll'],4)for x in d.values()))
def build():
    check('before-fit')
    models,report=train(dataset('train'))
    write('fits/all.json.gz',models);write('fits/optimization.json',report)
    dev=evaluate(dataset('dev'),read('fits/all.json.gz'));mode=choose(dev)
    write('fits/dev.json',dev);write('fits/pick.json',dict(feature=mode))
    write('answer27.json',dict(selected=models[mode],clock=models['clock'],plain=models['plain'],classes=law.CLASSES))
    display(dev);print('selected',mode)
def transfer():
    check('before-fit');check('before-transfer')
    report=evaluate(dataset('test'),read('fits/all.json.gz'));display(report)
    m=read('fits/pick.json')['feature']
    s=report['all']['results'];other=report['running']['results']
    def delta(a,f,term='nll',suffix=''):
        return a[m+suffix][f][term]-a['clock'+suffix][f][term]
    omitted={k:delta(s,'keyboard',suffix='-without-'+k)for k in OMIT}
    checks=dict(clock=delta(s,'macro')<0 and delta(s,'keyboard')<0,
          controls=all(s[m]['keyboard']['nll']<s[k]['keyboard']['nll']for k in ('plain',m+'-shuffle')),
          composers=sum(delta(s,k)<0 for k in ('bach','buxtehude','rameau','sweelinck'))>=3,
          sustained=delta(other,'keyboard')<0,clear=delta(report['clear']['results'],'keyboard')<0,
          response=delta(s,'keyboard','hold_brier')<0 and delta(s,'keyboard','together_brier')<0,
          source_stability=sum(x<0 for x in omitted.values())>=4 and delta(s,'keyboard',suffix='-without-jrp')<0)
    write('checks/transfer.json',dict(passed=all(checks.values()),checks=checks,omitted=omitted,selected=m,metrics=report))
    print(m,checks,omitted)
if __name__=='__main__':{'train':build,'test':transfer}[sys.argv[1]]()
