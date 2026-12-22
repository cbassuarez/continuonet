"""Trained release distribution and nested player exclusions."""
from lab10 import *
from collections import Counter,defaultdict
import sys
import numpy as np
import touch25 as law
def partition(name):return read('data/path-'+name+'.json.gz')
def identity(row):return row['id'][1]
def weights(items):
    strata=[(identity(r),r['across']) for r in items]
    counts=Counter(strata)
    q=np.array([min(1.,70./counts[k])for k in strata])
    both=np.array([flag for p,flag in strata])
    scale=q.sum()/2.
    for mask in [both,~both]:q[mask]*=scale/q[mask].sum()
    return q
def matrix(items,mode):
    return np.asarray([law.features(r['event'],r['history'],r['slot'],mode)for r in items],dtype=float)
def soft(z):
    r=np.exp(z-z.max(1,keepdims=True))
    return r/r.sum(1,keepdims=True)
def design(items,mode,shuffle=False,steps=180):
    y=np.eye(len(law.EDGES)+1)[[law.target(r['after']) for r in items]]
    if shuffle:
        buckets=defaultdict(list)
        for j,r in enumerate(items):buckets[(*r['id'][:3],r['across'])].append(j)
        rng=np.random.default_rng(25103)
        for b in buckets.values():y[b]=y[rng.permutation(b)]
    x=matrix(items,mode);s=weights(items)[:,None]
    w=np.zeros((x.shape[1],y.shape[1]));reg=np.full_like(w,6.)
    if mode=='history':reg[matrix(items[:1],'shape').shape[1]:]=12.
    reg[0]=.2
    m=np.zeros_like(w);v=m.copy()
    for i in range(1,steps+1):
        g=x.T@((soft(x@w)-y)*s)+reg*w
        m=.9*m+.1*g;v=.999*v+.001*g*g
        w-=.045*(m/(1.-.9**i))/(np.sqrt(v/(1.-.999**i))+1.e-8)
    assert np.isfinite(w).all()
    d=dict(mode=mode,w=w.tolist(),shuffled=shuffle)
    assert np.allclose(law.predict(d,items[0]['event'],items[0]['history'],items[0]['slot']),soft(x@w)[0],rtol=0,atol=1.e-12)
    return d
def losses(design,items):
    y=np.eye(len(law.EDGES)+1)[[law.target(r['after']) for r in items]]
    p=soft(matrix(items,design['mode'])@design['w'])
    # E[1(gap >= threshold)] minus the observed indicator, sign cancels on squaring.
    ranked=np.mean((p.cumsum(1)[:,:-1]-y.cumsum(1)[:,:-1])**2,axis=1)
    assert np.isfinite(ranked).all()
    players=np.array([identity(r)for r in items])
    inside=np.array([not r['across']for r in items])
    def summary(mask):
        if not mask.any():return dict(n=0,macro=None,players={})
        d={k:dict(loss=float(ranked[(players==k)&mask].mean()),n=int(np.sum((players==k)&mask)))for k in sorted(set(players[mask].tolist()))}
        return dict(n=int(mask.sum()),players=d,macro=float(np.mean([r['loss']for r in d.values()])),
             micro=float(ranked[mask].mean()),accuracy=float((p[mask].argmax(1)==y[mask].argmax(1)).mean()),
             predicted=p[mask].mean(0).tolist(),observed=y[mask].mean(0).tolist(),
             log_loss=float(-np.sum(y[mask]*np.log(p[mask]+1.e-15))/mask.sum()))
    return dict(inside=summary(inside),across=summary(~inside),all=summary(np.ones(len(items),bool)))
def fits():
    tr=partition('train');dev=partition('dev')
    check('before-fit')
    # Brief run on training only verifies deployment parity.
    small=tr[:100];assert any(q['across']for q in small)and any(not q['across']for q in small)
    design(small,'history',steps=4)
    players=sorted(set(identity(r)for r in tr))
    bank={};reports={}
    for omit in ['all',*players]:
        x=[r for r in tr if identity(r)!=omit];z=[r for r in dev if identity(r)!=omit]
        ds={k:design(x,k)for k in law.MODES}
        report={k:losses(d,z)for k,d in ds.items()}
        mode='history'if report['history']['inside']['macro']<.99*report['shape']['inside']['macro'] else 'shape'
        ds['shuffled']=design(x,mode,shuffle=True)
        report['shuffled']=losses(ds['shuffled'],z)
        bank[omit]=dict(selection=mode,models=ds,rows=len(x),players=sorted(set(identity(r)for r in x)))
        reports[omit]=dict(selection=mode,metrics=report)
        print(omit,mode,*(f"{k} {v['inside']['macro']:.5f}"for k,v in report.items()))
    write('bank10.json',bank);write('checks/development.json',reports)
    d=bank['all'];write('touch25.json',dict(algorithm='multinomial-logit',threshold_us=law.EDGES,
         selected=d['models'][d['selection']],gap=d['models']['gap'],plain=d['models']['plain'],shape=d['models']['shape']))
def evaluate():
    check('before-test')
    held=partition('test')
    bank=read('bank10.json');reports={}
    for omit,d in bank.items():
        z=held if omit=='all'else [r for r in held if identity(r)==omit]
        if not z:
            reports[omit]=dict(n=0,inside=0);continue
        assert omit not in d['players']
        test={n:losses(v,z)for n,v in d['models'].items()}
        inside={n:v['inside']['macro']for n,v in test.items()}
        reports[omit]=dict(n=len(z),selection=d['selection'],metrics=test,inside=test['shape']['inside']['n'],
                         delta=None if inside['gap']is None else inside[d['selection']]-inside['gap'])
        print(omit,d['selection'],reports[omit]['inside'],{k:None if v is None else round(v,6)for k,v in inside.items()})
    comp=reports['all'];inside={k:v['inside']['macro']for k,v in comp['metrics'].items()}
    selected=inside[comp['selection']]
    dif=[v['delta']for k,v in reports.items()if k!='all'and v['inside']]
    tests={k:selected<inside[k]for k in ('plain','gap','shuffled')}
    tests.update(omitted=float(np.mean(dif))<0,players=2*sum(d<0 for d in dif)>=len(dif))
    report=dict(tests=tests,passed=all(tests.values()),eligible=len(dif),wins=sum(d<0 for d in dif),
                mean_omitted_delta=float(np.mean(dif)),reports=reports)
    write('checks/test.json',report)
    print(tests,report['wins'],report['eligible'],report['mean_omitted_delta'])
if __name__=='__main__':{'fit':fits,'test':evaluate}[sys.argv[1]]()
