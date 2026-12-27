"""Fit once. Delay held evaluations to a separate process with no training loop."""
from pathlib import Path
from collections import Counter,defaultdict
from hashlib import sha256
import json,sys,gzip
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from extract64 import L,pinned,sha,labels,turn
import train64 as train
from train64 import law
lock=pinned(D/'LOCK.md','3f30a9795e2ef8fc78576bcfb0f23dccabed11705cea9c431bff6b555f970b60')
inv=pinned(D/'inventory.json','99c88525fb03abdaaf7c63d1f8e252f09c1b20bce4d7f3550882d9ea22a49ab6')
book=json.loads(inv.read_bytes())
assert book['method']==sha(D/'extract64.py')
raw=gzip.decompress((L/'counts.json.gz').read_bytes())
assert sha256(raw).hexdigest()==book['counts']
counts=json.loads(raw)
def write(p,data):
    tmp=p.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,indent=1,sort_keys=True,allow_nan=False)+'\n')
    if p.exists():
        assert p.read_bytes()==tmp.read_bytes(),p
        tmp.unlink()
    else:tmp.replace(p)

class Data:
    def __init__(self,name):
        self.name=name
        self.names=[n for n in counts if n.startswith(name+'|')]
        self.x=[];target=[];groups=[];freq=[]
        flags=defaultdict(list)
        for g,n in enumerate(self.names):
            for key,k in counts[n].items():
                *x,y,fast=map(int,key.split(','))
                self.x.append(tuple(x))
                target.append(turn(x[-1],y))
                assert target[-1]==law.family(x[-1],y)
                groups.append(g)
                freq.append(k)
                tags=set(labels(x,y,fast))
                for label in book['summary'][name]:
                    flags[label].append(label in tags)
        self.y=np.array(target)
        self.groups=np.array(groups)
        self.freq=np.array(freq)
        self.tags={k:np.array(v) for k,v in flags.items()}
        for tag,sel in self.tags.items():
            total=np.bincount(self.y[sel],weights=self.freq[sel],minlength=3)
            assert total.tolist()==book['summary'][name][tag]['targets']
    def weight(self,tag):
        w=self.freq*self.tags[tag]
        totals=np.bincount(self.groups,weights=w)
        return w/np.maximum(1,totals[self.groups])/np.count_nonzero(totals)

def count(data):
    table=defaultdict(lambda:[0,0,0])
    aggregate=np.ones(3)
    for x,y,n in zip(data.x,data.y,data.freq,strict=True):
        aggregate[y]+=n
        for code in law.codes(x):
            table[code][y]+=int(n)
    return dict(max=8,prior=(aggregate/aggregate.sum()).tolist(),table=dict(table))

def train_all():
    fd=train.check()
    data=Data('fit')
    table=count(data)
    trained={}
    desc={}
    for name,k,byte in [('short',2,False),('long',8,False),('feedback',8,True)]:
        w,meta=train.fit(data,k,byte=byte)
        trained[name]=w
        desc[name]=meta
        print(name,meta['updates'],flush=True)
        for variant,warm in [('cold',None),('adapt',w)]:
            model=name+'_'+variant
            ww,spec=train.fit(data,k,subset='skips',initial=warm,byte=byte)
            assert all(not np.shares_memory(ww[key],w[key])for key in w)
            trained[model]=ww
            desc[model]=spec
    parent={k:sha(D/k)for k in ['PLAN.md','extract64.py','inventory.json','LOCK.md','law64.py','train64.py','fit64.py']}
    outcome=dict(pins=parent,fd=fd,specs=desc,simple=len(table['table']))
    blob=dict(count=table,nets={k:{t:m.tolist()for t,m in w.items()}for k,w in trained.items()})
    b=json.dumps(blob,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    outcome['weights']=sha256(b).hexdigest()
    dest=L/'train.json.gz'
    c=gzip.compress(b,mtime=0)
    if dest.exists():assert dest.read_bytes()==c
    else:dest.write_bytes(c)
    write(D/'trained.json',outcome)
    print('locked',outcome['weights'],flush=True)
if __name__=='__main__':train_all()
