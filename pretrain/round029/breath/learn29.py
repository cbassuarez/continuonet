"""Predeclared multinomial waiting-time comparisons. One numerical thread."""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,sys,os,time
for key in ('VECLIB_MAXIMUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[key]='1'
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from extract29 import OUT,write
import entry29 as model

c,h,g=map(len,(model.CLOCK,model.RELEASE,model.GRIP))
ARM={'pooled':[],'clock':list(range(c)),'articulation':list(range(c+5)),
     'history':list(range(c+h)),'grip':list(range(c+h+g)),
     'phrase':list(range(c+h))+list(range(c+h+g,len(model.NAMES))),
     'both':list(range(len(model.NAMES)))}
EXTRA=('grip','phrase','both')
RNG=290721


def load():
    raw=(OUT/'examples.json').read_bytes()
    assert sha256(raw).hexdigest()==json.loads((HERE/'inventory.json').read_bytes())['sha256']
    rows=json.loads(raw)
    return {k:np.array([r[k] if r[k] is not None else -1 for r in rows]) for k in rows[0]}


def subset(d,mask):
    return {k:v[mask] for k,v in d.items()}


def mass(d):
    triples=list(zip(d['player'],d['work'],d['take']))
    by=Counter(triples)
    plays=Counter((p,w) for p,w,t in by)
    works=Counter(p for p,w in plays)
    weight=np.array([1/(by[p,w,t]*plays[p,w]*works[p]) for p,w,t in triples])
    return weight/weight.sum()


def softmax(z):
    z=np.column_stack([np.zeros(len(z)),z])
    p=np.exp(z-z.max(axis=1,keepdims=True))
    return p/p.sum(axis=1,keepdims=True)


def normalized(x,cols,mu,sd):
    return np.column_stack([np.ones(len(x)),np.clip((x[:,cols]-mu)/sd,-4,4)])


def pressure(d):
    return d['x'][:,c]<45


def fit(d,cols):
    assert d['work'].max()<=3
    w=mass(d)
    values=d['x'][:,cols]
    mu=w@values
    sd=np.sqrt(w@(values-mu)**2)
    sd[sd<1.e-8]=1.
    X=normalized(d['x'],cols,mu,sd)
    Y=np.eye(5)[d['y']][:,1:]
    p=X.shape[1]
    b=np.zeros((4,p))
    penalty=np.full_like(b,.01)
    penalty[:,0]=0
    for iteration in range(32):
        pred=softmax(X@b.T)[:,1:]
        grad=((pred-Y)*w[:,None]).T@X+penalty*b
        if abs(grad).max()<1.e-10:
            break
        hess=np.diag(penalty.ravel())
        for j in range(4):
            for k in range(j,4):
                block=(X.T*(w*pred[:,j]*((j==k)-pred[:,k])))@X
                hess[j*p:(j+1)*p,k*p:(k+1)*p]+=block
                if k!=j:
                    hess[k*p:(k+1)*p,j*p:(j+1)*p]+=block.T
        step=np.linalg.solve(hess,grad.ravel()).reshape(b.shape)
        b-=step
    assert abs(grad).max()<1.e-8
    return dict(cols=cols,weights=b.tolist(),mean=mu.tolist(),scale=sd.tolist())


def predict(X,net):
    return softmax(normalized(X,net['cols'],net['mean'],net['scale'])@np.array(net['weights']).T)


def swap(d,k,seed):
    rng=np.random.default_rng(seed)
    changed=d['x'].copy()
    ids=defaultdict(list)
    for i,group in enumerate(zip(d['player'],d['work'],d['take'])):
        ids[group].append(i)
    first=c+h if k!='phrase' else c+h+g
    end=c+h+g if k=='grip' else len(model.NAMES)
    for ix in ids.values():
        changed[ix,first:end]=changed[rng.permutation(ix),first:end]
    return changed


def predictions(d,params,perm=True):
    P={k:predict(d['x'],w) for k,w in params.items()}
    if perm:
        P.update({k+'_shuffle':predict(swap(d,k,RNG),params[k]) for k in EXTRA})
    return P


def stats(d,P,sel):
    if not np.any(sel):
        return dict(n=0)
    ds=subset(d,sel)
    w=mass(ds)
    y=ds['y']
    wait=(y==1)|(y==2)
    gap=(ds['gap']>=45)&(ds['gap']<=250)
    n=Counter(zip(ds['player'],ds['take']))
    result=dict(n=len(y),takes=len(n),players=len(set(ds['player'])),sites=len(set(zip(ds['work'],ds['site']))),
       waits=int(wait.sum()),gap=int(gap.sum()),lead_sufficient=int((gap&~pressure(ds)).sum()),
       lead_short=int((gap&pressure(ds)).sum()),all_key_gap_45=int((ds['all_gap']>=45).sum()),
       both_gap_45=int((gap&(ds['all_gap']>=45)).sum()),
       observed=(w@np.eye(5)[y]).tolist(),wait_rate=float(w@wait),models={})
    for arm,p in P.items():
        a=p[sel]
        v=a[:,1]+a[:,2]
        q=a[np.arange(len(y)),y]
        result['models'][arm]=dict(loss=float(w@-np.log(q)),
            brier=float(w@np.sum((np.eye(5)[y]-a)**2,axis=1)),predicted=(w@a).tolist(),
            wait_rate=float(w@v),wait_brier=float(w@(v-wait)**2),
            wait_loss=float(w@-np.log(np.where(wait,v,1-v))))
    return result


def eval_split(d,params,train):
    P=predictions(d,params)
    n=len(d['x'])
    flags=d['x'][:,-4:].astype(bool)
    cuts=np.quantile(train['x'][:,0],[1/3,2/3])
    slices={'all':np.ones(n,dtype=bool),'manual':d['manual'],'pressure':pressure(d),
            'join':flags[:,:3].any(axis=1),'downbeat':d['x'][:,4]==1,
            'join_pressure':flags[:,:3].any(axis=1)&pressure(d),'ordinary':~flags.any(axis=1),
            'fast':d['x'][:,0]<cuts[0],'slow':d['x'][:,0]>cuts[1],'other_clear':d['all_gap']>0}
    slices.update(dict(zip(model.PHRASE,flags.T)))
    return {k:stats(d,P,m) for k,m in slices.items()}


def held_players(train,d,targets):
    players=sorted(set(train['player']))
    rows=defaultdict(list)
    for p in players:
        ntrain=subset(train,train['player']!=p)
        assert p not in ntrain['player']
        params={k:fit(ntrain,v) for k,v in ARM.items()}
        for w in targets:
            test=subset(d,(d['work']==w)&(d['player']==p))
            pred=predictions(test,params,False)
            s=stats(test,pred,np.ones(len(test['x']),dtype=bool))
            rows[w].append(s['models'])
    result={}
    for w,all_rows in rows.items():
        result[w]={}
        for k in ARM:
            item={name:float(np.mean([r[k][name] for r in all_rows]))
                    for name in ('loss','brier','wait_loss','wait_brier')}
            item['wins']=sum(r[k]['loss']<r['history']['loss'] for r in all_rows)
            item['changes']=[round(r[k]['loss']-r['history']['loss'],6) for r in all_rows]
            result[w][k]=item
    return result


def main():
    start=time.perf_counter()
    d=load()
    train=subset(d,d['work']<=3)
    params={k:fit(train,v) for k,v in ARM.items()}
    weights=dict(features=model.NAMES,bins=model.BINS,models=params,enabled=False)
    write(HERE/'weights.json',weights)
    deployed=model.load()
    for k,w in deployed['models'].items():
        actual=predict(d['x'],w)
        assert np.allclose([model.probabilities(x,w) for x in d['x'][::37]],actual[::37],rtol=1e-12,atol=1e-14)
    targets=(4,5)
    results={'train':eval_split(train,params,train)}
    loo=held_players(train,d,targets)
    gates={}
    for w in targets:
        held=subset(d,d['work']==w)
        table=results[w]=eval_split(held,params,train)
        P=predictions(held,params)
        musicians=[stats(held,P,held['player']==p)['models'] for p in sorted(set(held['player']))]
        for k,s in table['all']['models'].items():
            s['player_wins']=sum(r[k]['loss']<r['history']['loss'] for r in musicians)
        for k in EXTRA:
            def better(group,metric='loss',base='history'):
                scores=table[group]['models']
                return scores[k][metric]<scores[base][metric]
            gates.setdefault(k,{})[w]=dict(overall=better('all'),brier=better('all','brier'),
               held_players=loo[w][k]['wins']>=4,pressure=better('pressure'),join=better('join'),
               shuffle=better('all',base=k+'_shuffle'))
    passed=[k for k,v in gates.items() if all(all(z.values()) for z in v.values())]
    # Numeric split names are encoded explicitly for stable JSON sorting.
    report=dict(sets={str(k):v for k,v in results.items()},leave_player_out=loo,gates=gates,
                passed=passed,pace_cut_ms=(1000*2**np.quantile(train['x'][:,0],[1/3,2/3])).tolist(),
                seconds=round(time.perf_counter()-start,3))
    write(HERE/'results.json',report)
    for w in targets:
        for tag in ('all','pressure','join','manual','downbeat'):
            a=results[w][tag]
            print(w,tag,a['n'],a['waits'],{k:round(v['loss'],4) for k,v in a['models'].items() if k in ARM})
    print(gates,passed)


if __name__=='__main__':
    main()
