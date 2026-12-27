"""Which subset of common keys? A conditional comparison with fixed cardinality."""
from collections import defaultdict
from itertools import combinations
from math import log2,prod
from pathlib import Path
import numpy as np
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from contact116 import collect,decay

arms=dict(chance=[],register=[0,1],age=[2],harmony=[0,1,3,4,5,6],visible=list(range(9)),
          dry=list(range(12)),wrong=list(range(9))+[12,13,14])
def coded(joins):
    table,env=decay.measure()
    tests=[]
    for j in joins:
        keys=j['keys']
        selected=tuple(i for i,v in enumerate(keys)if v['y']==0)
        if not 0<len(selected)<len(keys):continue
        def per(v):
            k=v['k'];age=v['age']
            def tail(q):
                return [decay.level(env,q,age),*(min(2.,age*1000/table['keys'][q][m])for m in ('last20','last30'))]
            return [(k-60)/12,v['top'],log2(age),v['oldroot'],v['root'],v['third'],v['must'],
                v['holding'],v['cluster'],*tail(k),*tail(35+(k-35+13)%51)]
        f=np.array([per(v)for v in keys])
        alternatives=list(combinations(range(len(keys)),len(selected)))
        x=np.array([f[list(p)].sum(axis=0)for p in alternatives])
        # Subtract the same vector from every proposed subset at a particular join.
        tests.append(dict(tag=(j['work'],j['person'],j['take'],j['site']),kind=j['kind'],
            held=any(v['y']==1 for v in keys),x=x-x.mean(axis=0),index=alternatives.index(selected)))
    return tests

def weights(rows):
    levels=defaultdict(set)
    for z in rows:
        k=z['tag']
        for i,v in enumerate(k):levels[k[:i]].add(v)
    w=np.asarray([1/prod(len(levels[r['tag'][:i]])for i in range(4))for r in rows])
    assert abs(w.sum()-1.)<1.e-8
    return w

def matrix(rows):
    a=max(len(row['x'])for row in rows)
    b=rows[0]['x'].shape[1]
    X=np.zeros((len(rows),a,b))
    mask=np.zeros((len(rows),a),bool)
    for i,row in enumerate(rows):
        n=len(row['x']);mask[i,:n]=1
        X[i,:n]=row['x']
    return X,mask,np.array([row['index']for row in rows])

def soft(z,mask):
    z=np.where(mask,z,-np.inf)
    p=np.exp(z-z.max(1,keepdims=True))
    return p/p.sum(1,keepdims=True)

def fit(rows,arm):
    X,mask,y=matrix(rows)
    f=X[:,:,arms[arm]];w=weights(rows);rid=.01
    size=f.shape[2]
    scale=np.maximum(.15,np.sqrt(((f*f).sum(1)/mask.sum(1)[:,None]).T@w))
    x=f/scale
    B=np.zeros(size);a=np.arange(len(rows))
    def scores(b):
        p=soft(x@b,mask)
        return -w@np.log(p[a,y])+.5*rid*b@b,p
    for _ in range(45):
        base,p=scores(B)
        error=p.copy();error[a,y]-=1
        g=(x*(w[:,None]*error)[:,:,None]).sum((0,1))+rid*B
        if np.linalg.norm(g)<1e-8:return B/scale
        centered=x-(x*p[:,:,None]).sum(1)[:,None,:]
        m=centered.reshape((-1,size))
        H=m.T@((w[:,None]*p).reshape((-1,1))*m)+rid*np.eye(size)
        step=np.linalg.solve(H,g)
        lr=1
        while scores(B-lr*step)[0]>base-1e-4*lr*g@step:
            lr*=.5
            assert lr>1e-12
        B-=lr*step
    raise ValueError('nonconvergence')

def report(rows,models):
    if not rows:return dict(n=0)
    X,mask,y=matrix(rows)
    out=dict(n=len(rows),works=len({v['tag'][0]for v in rows}),
             sites=len({(v['tag'][0],v['tag'][3])for v in rows}))
    w=weights(rows);idx=np.arange(len(y))
    for name,beta in models.items():
        b=np.array([beta[z['tag'][1]]for z in rows])
        p=soft((X[:,:,arms[name]]*b[:,None,:]).sum(axis=2),mask)
        tie=p==p.max(1,keepdims=True)
        accuracy=w@(tie[idx,y]/tie.sum(1))
        loss=-w@np.log(p[idx,y])
        p[idx,y]-=1
        brier=w@np.sum(p*p,axis=1)
        out[name]=dict(loss=round(float(loss),7),top=round(float(accuracy),5),brier=round(float(brier),6))
    return out

def main():
    items=coded(collect()[0])
    train=[q for q in items if q['kind']=='moving'and q['tag'][0]<=3]
    allfits={name:fit(train,name)for name in arms}
    fixed={name:[b]*7 for name,b in allfits.items()}
    held={name:[fit([r for r in train if r['tag'][1]!=j],name)for j in range(7)] for name in arms}
    def pick(key):
        if key in ('same','change'):return [q for q in items if q['kind']==key]
        return [q for q in items if q['kind']=='moving'and q['tag'][0]==int(key[0])and(len(key)==1 or q['held'])]
    record=dict(train=report(train,fixed),coefficients={k:b.tolist()for k,b in allfits.items()},
            modules={p:decay.fp(D/p)for p in ('decay116.py','contact116.py','FIT.md','contacts.json','decay.json')})
    for group,models in [('work',fixed),('musician',held)]:
        record[group]=test={}
        for key in ('4','5','4held','5held','same','change'):
            test[key]=r=report(pick(key),models)
            print(group,key,r['n'],[round(r[name]['loss'],4)for name in arms])
    def passable(arm):
        for group in ('work','musician'):
            for key in ('4','5'):
                base=record[group][key]
                if base[arm]['loss']>=min(base[k]['loss']for k in ('chance','register','age','harmony')):return False
                strict=record[group][key+'held']
                if strict[arm]['loss']>=strict['chance']['loss']:return False
                if arm=='dry'and base[arm]['loss']>=min(base['visible']['loss'],base['wrong']['loss']):return False
        return True
    record['eligible']=[arm for arm in ('visible','dry') if passable(arm)]
    print(record['eligible'])
    decay.save(D/'fit.json',record)
if __name__=='__main__':main()
