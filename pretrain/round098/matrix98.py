"""Pack true contiguous musical sequences without carrying across works or gaps."""
import sys
from pathlib import Path
import numpy as np
from collections import Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import pulse98 as pulse
from observe98 import read
from editions98 import validated

WIDTH={'meter':11,'bass':23,'last':39,'history':71,'short':71,'long':71}
HIDDEN={'short':12,'long':32}
def pack(lengths,lanes=32):
    n=sum(lengths)
    cuts=np.cumsum([0]+list(lengths))
    seq=[[]for _ in range(min(lanes,len(lengths)))]
    for i in sorted(range(len(lengths)),key=lambda i:-lengths[i]):
        q=min(seq,key=len)
        q.extend(range(cuts[i],cuts[i+1]))
    idx=np.full((max(map(len,seq)),len(seq)),n,int)
    for i,s in enumerate(seq):idx[:len(s),i]=s
    inv=np.argsort(idx.ravel())[:n]
    assert np.array_equal(idx.ravel()[inv],np.arange(n))
    mask=np.ones(n+1,bool);mask[cuts]=False
    return idx,inv,mask[idx,None]

class Examples:
    def __init__(self,streams,control=None,strict=()):
        lengths=[];ids=[];features=[];out=[];groups=[];meters=[];steps=[]
        rng=np.random.default_rng(9811)
        for k,g,m in streams:
            n=m['n'];d=m['d']
            period=pulse.signature(n,d)[0]
            events=m['cells'];lengths.append(len(events))
            memory=[]
            past=[t for l,t in events]
            if control=='shuffle':rng.shuffle(past)
            for i,(low,row)in enumerate(events):
                prefix=pulse.context(period,memory)
                if control=='displace':
                    prefix[-16:]=pulse.cell(memory[-period-1]if len(memory)>period else None)
                elif control=='noBar':prefix[-16:]=[0]*16
                elif control=='noUpper':prefix=[0]*48
                elif control=='noBass':low=[0]*len(low)
                elif control not in (None,'shuffle'):raise ValueError(control)
                features.append(pulse.slot(n,d,i,low)+prefix)
                ids.append(k);out.append(pulse.cell(row));memory.append(past[i])
                groups.append(g);meters.append(f'{n}/{d}');steps.append(i)
        self.lengths=lengths
        self.idx,self.inv,self.link=pack(lengths)
        self.x=np.asarray(features,dtype=np.float32);self.y=np.asarray(out,dtype=np.float32)
        assert self.x.shape==(len(out),71) and self.y.shape==(len(out),16)
        self.group=np.array(groups);self.ids=np.array(ids);self.sig=np.array(meters)
        self.steady=(self.x[:,13]==1)&(self.x[:,14]==0)
        self.beat=np.asarray(steps)
        self.strict=np.isin(self.ids,list(strict))
    def weights(self,adapt=None):
        k=Counter(self.group)
        w=np.asarray([min(1,256/k[name])for name in self.group],float)
        if adapt=='steady':w*=self.steady
        elif adapt=='favor':w*=1+3*self.steady
        else:assert adapt is None
        return (w/w.sum()).astype(np.float32)
    def info(self):
        return dict(n=len(self.ids),groups=len(set(self.group)),steady=int(self.steady.sum()),
            steadyGroups=len(set(self.group[self.steady])),streams=len(self.lengths))
def examples(tag,control=None):
    info=validated()
    data=Examples(read(tag),control,strict=[k for k,r in info.items()if r.get('strict')])
    return data
