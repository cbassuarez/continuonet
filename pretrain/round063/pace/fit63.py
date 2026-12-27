"""Estimate pace-invariant AR weights from pooled moments. No song data needed at inference."""
from pathlib import Path
from collections import defaultdict,Counter
from functools import lru_cache
import numpy as np
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from measure63 import book,path,digest,load
assert digest(D/'LOCK.md')=='5c4f621fd1224c728b7078ded745967e6730176feae07be4f8972faaf4f1e828'
R60=D.parents[1]/'round060/recordings/motor.json'
assert digest(R60)=='13cba203a74c114168845df7e9d3dfd747d4761af1308718acc77e4678fd1577'
def read(p):return json.loads(p.read_bytes())
prior=read(R60)
health=read(D/'integrity.json')
assert health['index']==digest(D/'inventory.json')
files=read(D/'inventory.json')['outputs']
assert set(files)==set(book)
assert all(digest(path(k))==v for k,v in files.items())
records={k:load(k)['pool']for k in book if k not in health['excluded']}
SPLIT=('fit','magna','archive')
assert all(len({m['part']for m in book.values()if m['player']==p})==1 for p in {m['player']for m in book.values()})
CLOCKS=('bb','bh','hb','hh')
def unpack(x,d):
    n=1+2*(d+1)
    a=np.zeros((n,n))
    a[np.triu_indices(n)]=x
    a+=np.triu(a,1).T
    assert abs(a[0,0]-1)<1e-8 and min(np.linalg.eigvalsh(a))>-1e-9
    # Each resulting matrix is ordered [bias, latest gap, ..., oldest gap, target].
    v=[]
    for clocks in CLOCKS:
        history,target=[1+(d+1)*int(c=='h')for c in clocks]
        idx=[0,*range(history+1,history+d+1),target]
        v.append(a[np.ix_(idx,idx)])
    return np.array(v)
@lru_cache(None)
def pool(tag,part,d,null=False):
    key=tag+str(d)
    by=defaultdict(list)
    n=runs=0
    for k,r in records.items():
        if book[k]['part']!=part or key not in r:continue
        s=r[key]
        by[book[k]['player']].append(unpack(s['null'if null else'xx'],d))
        n+=s['n'];runs+=s['runs']
    people={k:np.mean(v,axis=0)for k,v in by.items()}
    return people,dict(players=len(by),recordings=sum(map(len,by.values())),runs=runs,n=n)
def joint(*args):
    people,s=pool(*args)
    return np.mean(list(people.values()),axis=(0,1))
def train(a,start=None):
    n=len(a)-2
    mean=np.ones(n)/n
    r=a[1:-1,1:-1].copy()+np.eye(n)*.001
    v=a[1:-1,-1]+.001*mean
    if start is not None:
        r+=np.eye(n)*.02
        v+=.02*start
    m=np.block([[r,np.ones((n,1))],[np.ones((1,n)),np.zeros((1,1))]])
    fit=np.linalg.solve(m,np.r_[v,1.])[:-1]
    assert abs(sum(fit)-1)<1e-9
    return fit
def q8(b):
    q=np.rint(127*b/np.max(abs(b))).astype(int)
    assert max(abs(q))==127 and sum(q)>0
    return q/sum(q),dict(q=q.tolist(),scale=1./float(sum(q)))
def radius(b):
    r=np.roots(np.r_[1.,-b])
    assert min(abs(r-1))<1e-8
    return float(max(abs(np.delete(r,np.argmin(abs(r-1))))))
def coefficients():
    pool60=prior['pooledByte'][0]*prior['pooledScale']
    offset,slope=np.array(prior['paceByte'])*prior['paceScale']
    fixed=dict(constant=[pool60],pooled=[joint('all','fit',4)[0,-1]],
        R060=[offset-slope*pool60,*([slope/3]*3)])
    for k in [1,2,3,4,8]:fixed['mean'+str(k)]=[0]+[1/k]*k
    pre=train(joint('all','fit',4))
    moving=joint('motion','fit',4)
    fit=train(moving,pre)
    null=train(joint('motion','fit',4,True),train(joint('all','fit',4,True)))
    long=train(joint('all','fit',8))
    long_null=train(joint('all','fit',8,True))
    a,s=q8(fit)
    b,w=q8(long)
    data=dict(frozen=pre,cold=train(moving),adapt=fit,byte=a,shuffle=null,
              eight=long,q8=b,shuffle8=long_null)
    for k,v in data.items():fixed[k]=[0.,*v]
    roots={k:radius(v) for k,v in data.items()}
    assert np.max(abs(null-.25))<1e-7 and np.max(abs(long_null-.125))<1e-7
    return {k:[float(z)for z in v]for k,v in fixed.items()},dict(byte=s,q8=w),roots
def evaluate(people,stats,models,d,by):
    scores={};rank={}
    for name,beta in models.items():
        if len(beta)>d+1:continue
        r=np.r_[beta,np.zeros(1+d-len(beta)),-1.]
        z=np.array([r@a@r for a in people.values()])
        assert z.min()>-1e-9
        scores[name]=dict(loss=float(z.mean()),cross=float(z[:,1:3].mean()),clocks=z.mean(0).tolist())
        if by:
            for who,x in zip(people,z,strict=True):
                rank.setdefault(who,{})[name]=float(x.mean())
    return dict(**stats,metrics=scores,byPlayer=rank)
def trial(part,d,rows,roots):
    models=('adapt','byte')if d==4 else ('eight','q8')
    rivals=['constant','pooled','R060','mean1','mean2','mean3','mean4','shuffle']
    if d==8:rivals+=['mean8','shuffle8','adapt','byte']
    tests={}
    for tag in ('motion','all','strict'):
        m=rows[tag+str(d)]
        metrics=m['metrics']
        rival=min(rivals,key=lambda k:metrics[k]['loss'])
        cross=min(rivals,key=lambda k:metrics[k]['cross'])
        summary=dict(rival=rival,cross=cross,results={})
        for k in models:
            gain=metrics[rival]['loss']-metrics[k]['loss']
            lead=metrics[cross]['cross']-metrics[k]['cross']
            winners=sum(x[k]<x[rival] for x in m['byPlayer'].values())
            ok=gain>0 and lead>0 and roots[k]<1
            if tag=='motion':
                ok&=(m['players']>=3 and m['n']>=(100 if d==4 else 60) and winners>m['players']/2)
            summary['results'][k]=dict(gain=gain,crossGain=lead,win=winners,players=m['players'],passed=bool(ok))
        tests[tag]=summary
    adapt=rows['motion'+str(d)]['metrics']
    return dict(details=tests,passed=all(r['passed']for x in tests.values()for r in x['results'].values()),
                   adaptation=adapt['adapt']['loss']<min(adapt[k]['loss']for k in ['cold','frozen']))
def run():
    coefs,assets,roots=coefficients()
    out=dict(model=coefs,asset=assets,poles=roots,results={},gates={})
    for part in SPLIT:
        rows={}
        for d in (4,8):
            for tag in ('motion','all','majority','brisk','long','longFast','movingFast','strict'):
                data,stats=pool(tag,part,d)
                if not data:continue
                rows[tag+str(d)]=evaluate(data,stats,coefs,d,by=tag in ('motion','all','strict'))
        out['results'][part]=rows
        if part!='fit':
            out['gates'][part]={str(d):trial(part,d,rows,roots)for d in (4,8)}
    chosen=None
    if all(x['4']['passed']for x in out['gates'].values()):
        chosen='q8' if all(x['8']['passed']for x in out['gates'].values())else 'byte'
    out['choice']=chosen
    return out
if __name__=='__main__':
    result=run()
    (D/'results.json').write_text(json.dumps(result,indent=1,allow_nan=False)+'\n')
    print('choice',result['choice'],result['asset'])
    for part,tests in result['gates'].items():
        for depth,g in tests.items():
            t=g['details']['motion']
            print(part,depth,g['passed'],g['adaptation'],t['rival'],list(t['results'].values())[0])
