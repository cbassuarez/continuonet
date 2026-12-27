"""Pretrain, adapt, quantize, and measure the grouping law without retaining music."""
import os
for s in ('VECLIB_MAXIMUM_THREADS','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[s]='1'
from pathlib import Path
from hashlib import sha256
import json,gzip,sys,math
from collections import Counter
import numpy as np
D=Path(__file__).resolve().parent;ROOT=D.parents[2];L=ROOT/'local/round062/written'
sys.path.insert(0,str(D))
import law62
assert __debug__ and sys.dont_write_bytecode
assert sha256((D/'LOCK.md').read_bytes()).hexdigest()=='e6af2575c46544ab1a6bb661e203d3a7f615e08087f35276f12acd22e2352add'
def data():
    meta=json.loads((D/'inventory.json').read_bytes())
    assert sha256((D/'extract.py').read_bytes()).hexdigest()==meta['code']
    raw=gzip.decompress((L/'counts.json.gz').read_bytes())
    assert sha256(raw).hexdigest()==meta['counts']=='2f58db2e9c1d1947648806ac41268a38112522c7d7eac607de195860757cda50'
    for k,b in sorted(json.loads(raw).items()):
        for v,c in sorted(b.items()):
            bits,other=v.split('_')
            move,grip,y=map(int,other)
            assert 3<=len(bits)<=8 and c>0 and (not grip or bits.endswith('000') and move)
            yield k,bits,move,grip,y,c

def sigmoid(z):
    return np.exp(-np.logaddexp(0,-z))

def objective(x,y,w,b,reg,center):
    z=x@b
    return w@(np.logaddexp(0,z)-y*z)+.5*reg@((b-center)**2)

def optimize(x,y,w,init=None):
    d=x.shape[1]
    reg=np.r_[0,np.full(d-1,1.25)]
    center=np.zeros(d)
    if init is None:
        b=np.zeros(d); b[0]=math.log((w@y+.5)/(w@(1-y)+.5))
    else:
        b=init.copy()
        center=2.5*init/(reg+2.5)
        reg=reg+2.5
    best=objective(x,y,w,b,reg,center)
    for _ in range(48):
        p=sigmoid(x@b)
        grad=x.T@(w*(p-y))+reg*(b-center)
        h=x.T@((w*p*(1-p))[:,None]*x)+np.diag(reg)
        dv=np.linalg.solve(h,grad)
        if abs(dv).max()<1e-10:break
        f=1.
        while f>1e-7:
            q=b-f*dv
            new=objective(x,y,w,q,reg,center)
            if new<=best:
                b=q;best=new
                break
            f/=2
        if f<=1e-7:break
    return b

def codes(b,rule):
    scale=float(np.max(np.abs(b)))/127
    q=np.rint(b/scale).astype(int)
    assert np.abs(q).max()==127
    return dict(rule=rule,scale=scale,codes=q.tolist())

def controls(x,y,w):
    avg=(w@y+.5)/(sum(w)+1)
    out=dict(pooled=np.full(len(y),avg))
    pair=None
    for name,m in (('last',x[:,2]),('two',x[:,2]+2*x[:,3]),('count',x[:,2:5].sum(1))):
        k=m.astype(int)
        odds=(np.bincount(k,w*y,minlength=4)+8*avg)/(np.bincount(k,w,minlength=4)+8)
        out[name]=odds[k]
        if name=='two':pair=np.log(odds/(1-odds))
    return out,pair

def measures(p,y,w):
    w=w/sum(w)
    v=np.minimum(9,(p*10).astype(int))
    return {k:float(value)for k,value in dict(rate=w@y,predicted=w@p,
       loss=-w@(y*np.log(p)+(1-y)*np.log1p(-p)),brier=w@((p-y)**2),correct=w@((p>=.5)==y),
       ece=sum(abs(np.bincount(v,w*(p-y))))).items()}

def result(records):
    keys,bits,moved,grip,y,c=zip(*records)
    groups,ix=np.unique(keys,return_inverse=True)
    x=np.array([law62.features(b,m)for b,m in zip(bits,moved)],float)
    assert np.all(x[:,:5]==np.array([law62.features(b,m,True)for b,m in zip(bits,moved)]))
    y=np.array(y,float);c=np.array(c,float)
    fit=np.array([k.startswith('fit|')for k in keys])
    motion=x[:,1]>0
    def mass(which):
        n=which*c
        return 100*n/np.maximum(np.bincount(ix,n)[ix],1)
    def both(x,y):
        pre=optimize(x[fit],y[fit],mass(fit)[fit])
        return pre,optimize(x[fit],y[fit],mass(fit&motion)[fit],pre)
    full,adapt=both(x,y)
    small,local=both(x[:,:5],y)
    cold=optimize(x[fit],y[fit],mass(fit&motion)[fit])
    fast=codes(adapt,'history')
    estimates={name:sigmoid(x@b)for name,b in [('frozen',full),('adapt',adapt),('cold',cold)]}
    def portable(spec):
        return np.array([law62.forecast(b,m,spec)for b,m in zip(bits,moved)])
    estimates['byte']=portable(fast)
    assert np.max(abs(estimates['byte']-sigmoid((x@fast['codes'])*fast['scale'])))<1e-12
    # Shuffle the output classes among equally mobile rows of the same source, using exact counts.
    blocks=[np.flatnonzero((ix==j)&fit&(motion==a))for j,g in enumerate(groups)if g.startswith('fit|')for a in (True,False)]
    blocks=[z for z in blocks if len(z)]
    rng=np.random.default_rng(620414)
    shuffled=[]
    for r in range(16):
        yy=y.copy()
        for q in blocks:
            cnt=c[q].astype(int)
            toss=rng.permutation(np.repeat(y[q],cnt))
            yy[q]=np.add.reduceat(toss,np.cumsum(cnt)-cnt)/cnt
            assert abs(c[q]@(yy[q]-y[q]))<1e-6
        shuffled.append(sigmoid(x@both(x,yy)[1]))
    report={};all_tests={};checks={};pair_candidates={}
    for name,subset in [('all',np.ones(len(y),bool)),('motion',motion)]:
        baseline,table=controls(x,y,mass(fit&subset))
        if name=='motion':pair_candidates['two']=codes(table,'two')
        tests={**baseline,**estimates,'three':sigmoid(x[:,:5]@(local if name=='motion'else small)),
               'twoByte':portable(pair_candidates.get('two')or codes(table,'two'))}
        report[name]={}
        for part in ('fit','test','external'):
            rows=np.array([k.startswith(part+'|')for k in keys])&subset
            w=mass(rows)
            vals={k:measures(v,y,w)for k,v in tests.items()}
            trials=[measures(v,y,w)['loss']for v in shuffled]
            vals['shuffle']=dict(loss=float(np.mean(trials)),min=min(trials),max=max(trials))
            work={}
            for j in np.unique(ix[rows]):
                keep=(ix==j)&rows
                losses={k:measures(v[keep],y[keep],c[keep])['loss']for k,v in tests.items()}
                work[groups[j]]=dict(losses=losses,n=int(sum(c[keep])),joined=int(y[keep]@c[keep]))
                for k in losses:
                    assert np.isfinite(losses[k])
            for k in tests:assert abs(np.mean([r['losses'][k]for r in work.values()])-vals[k]['loss'])<1e-9
            report[name][part]=dict(groups=len(work),n=int(sum(c[rows])),joined=int(c[rows]@y[rows]),
             metrics=vals,byGroup=work,flips={k:int(c[rows]@((tests[k][rows]>=.5)!=(tests[z][rows]>=.5)))for k,z in [('adapt','byte'),('two','twoByte')]})
            if name=='motion'and part!='fit':
                def gate(v,q,rivals,margin):
                    key=min((k for k in rivals if k!='shuffle'),key=lambda k:vals[k]['loss'])
                    mixed=[r for r in work.values()if 0<r['joined']<r['n']]
                    checks={}
                    for target in (v,q):
                        adv=vals[key]['loss']-vals[target]['loss']
                        wins=sum(r['losses'][target]<r['losses'][key]for r in mixed)
                        ok=adv>margin and 2*wins>len(mixed) and (
                            'shuffle' not in rivals or vals[target]['loss']<vals['shuffle']['loss'])
                        checks[target]=dict(gain=adv,wins=wins,groups=len(mixed),passed=ok)
                    return dict(rival=key,checks=checks,passed=all(t['passed']for t in checks.values()))
                basic=('last','pooled','count')
                all_tests[part]={'history':gate('adapt','byte',(*basic,'two','three','shuffle'),0),
                          'two':gate('two','twoByte',basic,.005)}
                checks[part]=dict(adaptation=vals['adapt']['loss']<min(vals['cold']['loss'],vals['frozen']['loss']))
            print(name,part,' '.join(k+':%.4f'%z['loss']for k,z in vals.items()))
    for key,arm in [('history','adapt'),('two','two')]:
        for part in ('test','external'):
            s=report['all'][part]['metrics']
            ok=s[arm]['loss']<s['pooled']['loss']
            all_tests[part][key].update(fullBelowPooled=ok)
            all_tests[part][key]['passed']&=ok
    choice=next((k for k in ['history','two']if all(g[k]['passed']for g in all_tests.values())),None)
    spec={'history':fast,'two':pair_candidates['two'],None:None}[choice]
    return dict(groups=report,gates=all_tests,adaptation=checks,transfer=choice),spec

if __name__=='__main__':
    res,spec=result(list(data()))
    (D/'results.json').write_text(json.dumps(res,sort_keys=True,indent=1)+'\n')
    print(res['transfer'],res['gates'])
    if spec:
        (D/'group62.json').write_text(json.dumps(spec,indent=1)+'\n')
