"""Frozen eight-thousand-parameter precision trial. Keep the full float model for comparisons."""
from pathlib import Path
import sys,base64,json,time
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from gradient99 import learn,hidden_backward,R,L,trial,law
from codec99 import store,unpack
from train98 import examples,params,load,digest
from lock98 import sealed
ARMS={'float':{},'double':dict(master=64),'mix':dict(wbits=16),
    'weight8':dict(wbits=8),'weight4':dict(wbits=4),'grad8':dict(gbits=8),
    'grad4':dict(gbits=4),'recover4':dict(gbits=4,feedback=True),
    'through8':dict(hbits=8),'joint8':dict(wbits=8,gbits=8),
    'all8':dict(wbits=8,gbits=8,hbits=8)}
def path(key):return L/(key+'.json')
def serialize(p,key,bits):
    doc=store(p,bits)
    out=path(key)
    out.write_text(json.dumps(doc,sort_keys=True,separators=(',',':'))+'\n')
    v=unpack(load(out))
    count=sum(len(base64.b64decode(s))for r in doc['weights'].values()
        for k,s in r.items()if k!='shape')
    assert p.keys()==v.keys()and all(p[k].shape==v[k].shape for k in v)
    return dict(sha256=digest(out),codec=bits,raw=count,payload=out.stat().st_size,
                maxAbs=round(max(float(np.max(abs(v[k]-x)))for k,x in p.items()),9))
def train():
    ref=sealed()
    key=ref['prediction']
    w=params(key,load(R/'selection.json')['fits'][key])
    X=examples('fit')
    L.mkdir(exist_ok=True,parents=True)
    z,tape=learn.forward(w,X)
    _,delta=learn.objective(X.y,z,X.weights())
    y=learn.backward(w,X,tape,delta)
    h=hidden_backward(w,X,tape,delta)
    assert all(np.array_equal(y[k],h[k])for k in y)
    out={}
    for tag,config in ARMS.items():
        t=time.monotonic()
        p,curve=trial(X,**config)
        if tag=='float':
            for k in p:assert np.array_equal(p[k],w[k]),k
            for bits in (16,8,4):
                name='post'+str(bits)
                out[name]=dict(**serialize(p,name,bits),training='float')
        bits=config.get('wbits',config.get('master',32))
        doc=serialize(p,tag,bits)
        out[tag]=dict(**doc,config=config,curve=curve)
        if tag in ('grad8','grad4','recover4','through8'):
            name=tag+'Post8'
            out[name]=dict(**serialize(p,name,8),training=tag)
        print(tag,bits,doc['raw'],round(time.monotonic()-t,2),curve[-1],flush=True)
    return dict(reference=digest(R/'lock.json'),frozen=digest(D/'PLAN.md'),
        methods={s:digest(D/s)for s in ('codec99.py','train99.py','gradient99.py')},variants=out)
if __name__=='__main__':
    report=train()
    (D/'training.json').write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')
