"""Local estimates from player-balanced recording aggregates. Do not ship these weights."""
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
import sys,json,re,unicodedata,itertools
sys.path.insert(0,str(Path(__file__).resolve().parent))
from measure162 import NAMES as names,D,L,path,file,method,digest,book,m,keys,packet,geometry
K=len(names)
FIELDS={
    'mean':(0,),
    'travel':(0,1),
    'skip':(0,1,11,12),
    'turn':(0,1,6,7,8),
    'signed':(0,1,3,4,5,6,8),
    'contour':tuple(range(14)),
    'neighbours':tuple(range(14))+tuple(range(15,19))}
PENALTY=(.05,.2,.8)
def expand(row):
    tri=np.triu_indices(K+2)
    mat=np.zeros((K+2,K+2))
    mat[tri]=row['upper']
    mat[(tri[1],tri[0])]=mat[tri]
    q=mat.copy()
    q[:-2,-2:]=row['permuted'];q[-2:,:-2]=q[:-2,-2:].T
    assert row['n']==mat[0,0]>0 and np.isfinite(mat).all()
    assert max(abs(mat[0]-q[0]))<1e-9
    a=np.stack([mat,q])/row['n']
    assert np.linalg.eigvalsh(a).min()>-1e-8
    return a
def inputs(part):
    info=json.loads(path(part).read_bytes())
    assert info['method']==method
    assert set(info['files'])=={k for k in keys if book[k]['part']==part}
    tables=defaultdict(dict)
    for k,w in info['files'].items():
        assert w==digest(file(k))
        data=packet(k)
        for tag,x in data['pool'].items():
            tables[tag][k]=(expand(x),Counter(n=x['n'],runs=x['runs'],movable=x['movable'],recordings=1))
    for tag,x in tables.items():
        assert sum((row[1]for row in x.values()),Counter())==info['counts'][tag]
    return tables
def balance(rows,exclude=()):
    tab=defaultdict(list)
    for k,(a,n) in rows.items():
        if k not in exclude:tab[book[k]['player']].append((a,n))
    return {p:(np.mean([t[0]for t in cells],axis=0),sum((t[1]for t in cells),Counter()))for p,cells in tab.items()}
def pool(tab,omit=None):
    return np.mean([v[0]for p,v in tab.items()if p!=omit],axis=0)

def fit(mats,arm,penalty):
    w=np.zeros(K)
    if arm=='zero':return w
    M=mats[0]
    idx=list(FIELDS[arm])
    gram=M[np.ix_(idx,idx)]
    reg=np.eye(len(idx))*penalty
    reg[0,0]=0
    w[idx]=np.linalg.solve(gram+reg,M[idx,-2:].mean(1))
    return w
def loss(mats,w):
    # axes true/permuted, time estimator
    z=np.vstack([np.repeat(-w[:,None],2,axis=1),np.eye(2)])
    return np.einsum('jc,rij,ic->rc',z,mats,z)
def byte(w):
    step=abs(w).max()/127 if w.any()else 1.
    value=np.rint(w/step).astype(int)
    assert abs(value).max()<=127
    return value*step,dict(scale=step,weights=value.tolist())
def exams(bank):
    train={name:balance(bank[name])for name in ('main','skips')}
    assert set(train['main'])==set(train['skips'])
    for p,(mats,c)in train['skips'].items():print(p,dict(c),'mean',mats[0,0,-2:])
    out={}
    for arm in ('zero',*FIELDS):
        for mode in (('skips',)if arm in ('zero','mean')else train):
            for penalty in ((0.,)if arm in ('zero','mean')else PENALTY):
                name=f'{mode}/{arm}/{penalty}'
                fits={}
                for p,(mats,c)in train['skips'].items():
                    w=fit(pool(train[mode],p),arm,penalty)
                    q,_=byte(w)
                    fits[p]=dict(loss=loss(mats,w).tolist(),quantized=loss(mats,q).tolist())
                out[name]=fits
    return out
def summary(cv):
    scores={}
    for name,players in cv.items():
        scores[name]=np.array([x['loss']for x in players.values()])
    base=scores['skips/zero/0.0']
    const=scores['skips/mean/0.0']
    print('neutral',base.mean(0)[0],'constant',const.mean(0)[0])
    for n in sorted(scores,key=lambda n:scores[n][:,0,:].mean()):
        arm=scores[n]
        print(n, 'marginal x 1000',
              np.round(1000*(base-arm).mean(axis=0).ravel(),4),
              np.round(1000*(base-arm)[:,0,:].mean(-1),3))
def save(filename,data):
    f=D/(filename+'.json')
    x=json.loads(json.dumps(data))
    if f.exists():assert x==json.loads(f.read_bytes())
    else:f.write_text(json.dumps(x,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':
    cv=exams(inputs('fit'))
    summary(cv)
    save('development',cv)
