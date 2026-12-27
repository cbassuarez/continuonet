"""Equalize works and musicians. Materialize every fit before opening test outcomes."""
from pathlib import Path
from hashlib import sha256
import sys,json,gzip
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from contact66 import check,L,sha,dump
from gather66 import labels
import ring66
check()
assert sha(D/'LOCK.md')=='6d3cb281805c3b010c306ec03db9a74b6fc25439c4842a54dc10b7b4924f05b9'
assert sha(D/'groups.json')=='0a433728d8ccc47b906e1487c50a372c01815b3dfaebde9c74acf018acc95e47'
manifest=json.loads((D/'groups.json').read_bytes())
assert manifest['method']==sha(D/'gather66.py')
arms=('constant','leaps','geometry','time')
def data(width):
    raw=gzip.decompress((L/('groups'+str(width)+'.json.gz')).read_bytes())
    assert sha256(raw).hexdigest()==manifest['widths'][str(width)]['sha256']
    return json.loads(raw)
class View:
    def __init__(self,source,works,task,omit=None):
        self.rows=[]
        for k,g in sorted(source.items()):
            work,player=map(int,k.split('|'))
            if work not in works or player==omit:continue
            for x,n in sorted(g.items()):
                v=json.loads(x)
                y=v[-1]if task=='grip'else v[-2]
                if y==-1:continue
                self.rows.append((work,player,v,int(n),y,set(labels(v))))
        self.keys=np.array([10*w+p for w,p,*_ in self.rows])
        self.musician=self.keys%10
        self.f=np.array([v[3]for v in self.rows])
        self.y=np.array([v[4]for v in self.rows])
        self.mask={k:np.array([k in r[-1]for r in self.rows])for k in ['all','entry','held','rise','fall','back','change','leap','step','sweep','wideSweep']}
        self.mask['upSkips']=self.mask['rise'] & self.mask['leap']
        self.mask['turn']=self.mask['back']|self.mask['change']
        self.mask['downSkips']=self.mask['fall'] & self.mask['leap']
        self.X={m:np.array([ring66.features(m,*r[2][:6])for r in self.rows])for m in arms}
    def weight(self,selector):
        w=selector*self.f
        if not w.any():return None
        for k in [self.keys,self.keys//10]:
            w=w/np.maximum(1.e-9,np.bincount(k,weights=w)[k])
        return w/w.sum()
def train(d,m):
    x=d.X[m];y=d.y;w=d.weight(d.mask['all'])
    lam=np.full(x.shape[1],.005)
    lam[0]=0
    b=np.zeros(len(lam))
    def loss(b):
        z=x@b
        return w@(np.logaddexp(0,z)-z*y)+.5*lam@(b*b)
    for i in range(64):
        p=1/(1+np.exp(-x@b))
        grad=x.T@(w*(p-y))+lam*b
        h=x.T@((w*p*(1-p))[:,None]*x)+np.diag(lam)
        step=np.linalg.solve(h,grad)
        if abs(step).max()<1e-10:break
        a=1.;base=loss(b)
        while loss(b-step*a)>base+1e-15 and a>=1.e-9:a*=.5
        b-=a*step
    assert abs(grad).max()<1.e-8
    s=float(abs(b).max()/127)or 1.
    q=np.rint(b/s).astype(int).tolist()
    return dict(raw=b.tolist(),bytes=dict(method=m,s=s,q=q),steps=i+1)
if __name__=='__main__':
    source=data(24)
    models={}
    for task in ('grip','middle'):
        fits={}
        for player in [None,*range(7)]:
            d=View(source,[1,2,3],task,player)
            if player is None:assert sum(d.f)==(341 if task=='grip'else 408)
            else:assert player not in d.musician
            fits['all'if player is None else str(player)]={m:train(d,m)for m in arms}
        models[task]=fits
    dump(D/'trained.json',dict(fits=models,pins={f:sha(D/f)for f in ['PLAN.md','GATHER.md','LOCK.md','contact66.py','gather66.py','groups.json','ring66.py','fit66.py']}))
