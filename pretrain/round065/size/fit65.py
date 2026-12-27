"""Fit approaches independently with the same features, priors and training works."""
from pathlib import Path
from collections import Counter,defaultdict
from hashlib import sha256
import sys,json,gzip
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from collect65 import pin,sha,frozen,L,unpack
import size65 as law
lock=pin(D/'LOCK.md','8ee47a2a8a6e0f90d547a9bbc1bd9e95bb07e97ba44cef6740154755222384ff')
pin(D/'collect65.py','920143b93fafc87a2d56fe2b538c22548ff80558a79ceea448eeb9243e6e1f29')
frozen()
levels=dict(constant=-1,onset=0,last=1,eight=8)
def data(name):
    h={'written':'2e8894b117157d06b56b9e6a648972b49a03aad23430b0da0090e13229ca94b5',
       'live':'1b2e8b25ab1c3096e398f04c1e06611eff368f7c886ecafd70fe8d6491087775'}[name]
    idx=json.loads(pin(D/(name+'.json'),h).read_bytes())
    raw=gzip.decompress((L/(name+'.json.gz')).read_bytes())
    assert sha256(raw).hexdigest()==idx['counts']
    return json.loads(raw)
def unique(x):
    return np.unique(x,return_inverse=True)[1]
class Rows:
    def __init__(self,info,splits,exclude=None):
        self.source={}
        self.x=[]
        entries=[];fast=[];sizes=[];freq=[];keys=[];works=[];players=[]
        for name,count in sorted(info.items()):
            split,group=name.split('|',1)
            if split not in splits or group==exclude:continue
            self.source[name]=sum(count.values())
            for code,n in count.items():
                x,b,f,z=unpack(code)
                self.x.append(x)
                entries.append(b);fast.append(f);sizes.append(z);freq.append(n)
                keys.append(name);works.append(split if split.isdigit()else name);players.append(group)
        self.group=np.array(keys)
        self.player=np.array(players)
        self.work=np.array(works)
        self.n=np.array(freq)
        self.y=np.array(sizes)
        self.entry=np.array(entries,dtype=bool)
        self.fast=np.array(fast,dtype=bool)
        self.all=self.n>0
        self.cache={}
    def weight(self,sel):
        # Within a work give equal total mass to the musicians having an
        # opportunity, and among works to those having a musician.
        if not sel.any():return np.zeros(len(self.y))
        w=self.n*sel
        for k in [self.group,self.work]:
            code=unique(k)
            w=w/np.maximum(1.e-10,np.bincount(code,weights=w)[code])
        return w/w.sum()
    def X(self,key,invert=False):
        name=(key,invert)
        if name not in self.cache:
            self.cache[name]=np.array([law.features(x,b!=invert,levels[key])for x,b in zip(self.x,self.entry,strict=True)])
        return self.cache[name]

def fit(X,y,w,init=None):
    center=np.zeros(X.shape[1]) if init is None else np.asarray(init)
    b=center.copy()
    lam=np.full_like(b,.003);lam[0]=0
    assert 0<w@y<1 and abs(sum(w)-1)<1e-9
    def value(q):
        z=X@q
        return float(w@(np.logaddexp(0,z)-y*z)+.5*lam@((q-center)**2))
    for k in range(64):
        p=1/(1+np.exp(-X@b))
        g=X.T@(w*(p-y))+lam*(b-center)
        h=X.T@((w*p*(1-p))[:,None]*X)+np.diag(lam)
        d=np.linalg.solve(h,g)
        if abs(d).max()<1e-10:break
        a=1.;base=value(b)
        while value(b-a*d)>base+1e-15 and a>1.e-10:a/=2
        b=b-a*d
    assert abs(g).max()<1e-7
    return b
def quant(b):
    s=float(abs(b).max()/127)or 1.
    return dict(scale=s,codes=np.rint(b/s).astype(int).tolist())
def build(d,prior=None):
    specs={}
    for name,depth in levels.items():
        p=prior[name]['raw']if prior else {}
        v={'depth':depth}
        raw={}
        for key,sel,y in [('join',d.all,d.y>1),('triple',d.y>1,d.y==3)]:
            b=fit(d.X(name),y,d.weight(sel),p.get(key))
            v[key]=quant(b)
            raw[key]=b.tolist()
        specs[name]=dict(raw=raw,byte=v)
    return specs
def dump(path,r):
    s=json.dumps(r,indent=1,sort_keys=True,allow_nan=False)+'\n'
    if path.exists():assert path.read_text()==s,path
    else:path.write_text(s)
def run():
    models={}
    src=Rows(data('written'),['fit'])
    base=build(src)
    source=data('live')['24']
    for excluded in [None,*map(str,range(7))]:
        d=Rows(source,['1','2','3'],excluded)
        assert excluded not in set(d.player)
        models['all' if excluded is None else excluded]=dict(cold=build(d),adapt=build(d,base))
    state=dict(pretrain=base,transfer=models,pins={k:sha(D/k)for k in
        ['LOCK.md','PLAN.md','collect65.py','written.json','live.json','size65.py','fit65.py']})
    dump(D/'trained.json',state)
    for name,b in [('pretrain',base),*models['all'].items()]:
        print(name,law.forecast('11111111',True,b['onset']['byte']),flush=True)
if __name__=='__main__':run()
