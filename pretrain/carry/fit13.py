"""Fit conditional log probabilities of all possible sets of sustained upper keys."""
from lab13 import read, write, check
import numpy as np
import boundary28 as rule
from collections import defaultdict, Counter
import sys
SEED=2813
LAMBDAS=(.0003,.0015,.0075)
def observations(split):
    rows=read('data/'+split+'.json.gz');trace=defaultdict(list)
    for r in rows:
        x=r['x'];q=r['source'],r['work'],r['take']
        held=[z['key']for z in r['y'] if z['label']=='carry']
        assert [z['key']for z in r['y']]==x['available']
        y=sum(1<<j for j,m in enumerate(x['available'])if m in held)
        prior=trace[q]
        assert not prior or prior[-1][0]<r['i']
        r['group']=q;r['code']=y;r['memory']=tuple(prior[-10:])
        prior.append(rule.summary(r['i'],x,held))
    return rows
def displace(rows):
    # Different player's *prior* joins at the same score position.
    # Keep the current notes, clock and two immediate slots unchanged.
    ids=sorted(set(z['source']for z in rows));past=defaultdict(list)
    for r in rows:past[r['group']].append(rule.summary(r['i'],r['x'],rule.members(r['code'],r['x']['available'])))
    no=[]
    for r in rows:
        q,w,t=r['group'];other=ids[(ids.index(q)+1)%len(ids)]
        out=[z for z in past[other,w,t] if z[0]<r['i']-2][-8:]
        nearby=[z for z in r['memory'] if z[0]>=r['i']-2]
        no.append(dict(r,memory=out+nearby))
    return no
def balanced(rows):
    sizes=Counter(z['group']for z in rows)
    pieces=Counter(q[:2]for q in sizes);players=Counter(q[0]for q in pieces)
    return np.array([1/(len(players)*players[p]*pieces[p,w]*sizes[p,w,t])for p,w,t in (r['group']for r in rows)])
def table(rows,mode,shuffle=False):
    ids=sorted(set(r['source']for r in rows))
    choice=np.array([r['code']for r in rows])
    matrix=[rule.design(r['x'],r['i'],r['memory'],mode)for r in rows]
    size=np.array([len(x) for x in matrix])
    start=np.cumsum(size)-size
    group=np.repeat(np.arange(len(size)),size)
    if shuffle:
        rng=np.random.default_rng(SEED)
        for n in np.unique(size):
            index=np.flatnonzero(size==n)
            choice[index]=choice[rng.permutation(index)]
    return dict(X=np.vstack(matrix),base=start,group=group,y=choice,size=size,w=balanced(rows),
                player=np.array([ids.index(r['source'])for r in rows]))
def pred(q,beta):
    s=q['X']@beta;ix=q['base'];g=q['group']
    p=np.exp(s-np.maximum.reduceat(s,ix)[g])
    return p/np.add.reduceat(p,ix)[g]
def fit(q,lam,omit=None):
    X,ix,grp,targets=(q[k]for k in ('X','base','group','y'))
    weights=q['w'].copy()
    if omit is not None:
        weights[q['player']==omit]=0.
    weights/=weights.sum()
    D=X.shape[1]
    w=np.zeros(D)
    def objective(beta):
        z=pred(q,beta)
        return float(-np.log(z[ix+targets])@weights+.5*lam*beta@beta),z
    cost,p=objective(w)
    for step in range(25):
        P=p[:,None]*X;mu=np.add.reduceat(P,ix,axis=0)
        g=weights@(mu-X[ix+targets])+lam*w
        if np.max(abs(g))<5e-10:break
        H=X.T@(weights[grp,None]*P)-mu.T@(weights[:,None]*mu)+np.eye(D)*lam
        delta=np.linalg.solve(H,g)
        a=1.
        while a>1.e-7:
            val,z=objective(w-a*delta)
            if val<=cost:break
            a*=.5
        if a<=1.e-7:break
        w=w-a*delta;cost,p=val,z
    assert np.isfinite(w).all() and max(abs(g))<1.e-6
    return w.round(10).tolist(),dict(steps=step+1,risk=cost,gradient=float(max(abs(g))))
def stats(q,beta,only=None):
    p=pred(q,np.asarray(beta))
    y,ix,size,weights,pl=[q[k]for k in ('y','base','size','w','player')]
    w=weights.copy()
    if only is not None:w[pl!=only]=0.
    w/=w.sum()
    assert np.allclose(np.add.reduceat(p,ix),1.)
    loss=-np.log(p[ix+y]);brier=np.zeros_like(loss);mixprob=brier.copy()
    accuracy=brier.copy();predicted=brier.copy();observed=brier.copy()
    for k in np.unique(size):
        ids=np.flatnonzero(size==k)
        n=int(np.log2(k))
        masks=(np.arange(k)[:,None]>>np.arange(n))&1
        mass=p[ix[ids,None]+np.arange(k)]
        marg=mass@masks;target=masks[y[ids]]
        brier[ids]=np.mean((marg-target)**2,axis=1)
        accuracy[ids]=np.argmax(mass,axis=1)==y[ids]
        predicted[ids]=marg.mean(axis=1);observed[ids]=target.mean(axis=1)
        mixprob[ids]=mass[:,1:-1].sum(axis=1)
    def avg(z,where=None):
        wt=w if where is None else w*where
        return round(float(wt@z/wt.sum()),8) if wt.sum() else None
    multi=size>=4
    mixed=(y>0)&(y+1<size)
    return dict(n=int((w>0).sum()),nll=avg(loss),marginal_brier=avg(brier),correct=avg(accuracy),
        carry=avg(observed),predicted=avg(predicted),multi=avg(loss,multi),mixed=avg(loss,mixed),
        mixed_rate=avg(mixed,multi),mixed_prediction=avg(mixprob,multi),mixed_brier=avg((mixprob-mixed)**2,multi),
        players=[avg(loss,pl==p)for p in np.unique(pl)])
def tiny(rows):
    part=rows[:181];q=table(part,'memory')
    w,log=fit(q,.0015)
    z=pred(q,np.asarray(w))
    for r,i,k in zip(part,q['base'],q['size']):
        law=rule.law(dict(mode='memory',weights=w),r['x'],r['i'],r['memory'])
        assert np.allclose(law,z[i:i+k],atol=1.e-11,rtol=0)
        # Unseen lifts and future attacks cannot change a conditioning record.
        x=r['x'];at=x['span']*rule.POSITION
        assert all(a<=at+1e-6 and (u is None or u<=at+1e-6) for p,a,u in x['notes'])
        assert all(j<r['i']for j,*_ in r['memory'])
    return dict(n=len(part),fit=log,stats=stats(q,w))
def train():
    tr=observations('train');dev=observations('dev')
    out=dict(probe=tiny(tr),arms={});models={};omitted={}
    for mode in (*rule.MODES,'shuffle'):
        field='memory'if mode=='shuffle'else mode
        T=table(tr,field,mode=='shuffle');V=table(dev,field)
        rows=[]
        for l in LAMBDAS:
            w,log=fit(T,l);a=stats(V,w)
            rows.append(dict(weight=w,lam=l,dev=a,fit=log))
        best=min(rows,key=lambda a:a['dev']['nll'])
        models[mode]=dict(mode=field,weights=best['weight'],regularization=best['lam'])
        print(mode,len(best['weight']),best['lam'],best['dev']['nll'],best['dev']['marginal_brier'],flush=True)
        out['arms'][mode]=[dict(lam=z['lam'],dev=z['dev'],fit=z['fit'])for z in rows]
        if mode in ('score','current','recent','memory','independent','habit'):
            omitted[mode]=[fit(T,best['lam'],p)[0]for p in range(7)]
    write('fits/development.json',out)
    write('boundary28.json',models)
    write('fits/omitted.json',omitted)
def test():
    test=observations('test');dev=observations('dev')
    assert sorted(set(r['source']for r in test))==sorted(set(r['source']for r in dev))
    summary={};om=read('fits/omitted.json')
    for name,row in read('boundary28.json').items():
        V=table(test,row['mode'])
        out=stats(V,row['weights']);summary[name]=out
        if name in om:
            out['omitted']=[stats(V,w,p)['nll']for p,w in enumerate(om[name])]
            out['omitted_mean']=round(float(np.mean(out['omitted'])),8)
        print(name,out['nll'],out.get('omitted_mean'),out['marginal_brier'],out['mixed'])
    older=stats(table(displace(test),'memory'),read('boundary28.json')['memory']['weights'])
    summary['displaced']=older;candidate=summary['memory'];recent=summary['recent']
    checks={n:candidate['nll']<summary[n]['nll'] for n in ('score','current','independent','shuffle','recent','habit','displaced')}
    checks['omitted']=candidate['omitted_mean']<recent['omitted_mean']
    checks['players']=sum(a<b for a,b in zip(candidate['players'],recent['players']))>=4
    print('displaced',older['nll'],checks)
    write('fits/test.json',dict(arms=summary,checks=checks,passed=all(checks.values())))
if __name__=='__main__':
    check('before-fit')
    if sys.argv[1]=='fit':train()
    elif sys.argv[1]=='test':check('before-transfer');test()
    else:raise ValueError
