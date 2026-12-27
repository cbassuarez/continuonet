"""Measure lower precision learning and a compact single-state payload before transfer."""
import sys,base64,json,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fold108 import *
from gradient99 import mixed_forward,hidden_backward,as_weights
from codec99 import store,unpack,rounded
from assess99 import benchmark
from transfer101 import delta
RULE=dict(loss=.003,aux=.003,brier=.003,calibration=.01)
CONFIG=dict(grad8=dict(grad=8),through8=dict(recur=8),aware8=dict(weight=8),
            both8=dict(grad=8,recur=8,weight=8),mix=dict(weight=16))
def choice():
    s=load(D/'choice.json')
    assert s['passed'] and s['fits']==digest(D/'fits.json')
    o=load(D/'fits.json')
    assert o['pins']==pin()
    r=o['fits'][s['key']]
    assert r['window']==law.WINDOW
    return r,get(s['key'],r)
def run(bundle,recipe,grad=None,recur=None,weight=None):
    data,w,sel=bundle
    mass=recipe['mass']/100
    w=(w*np.where(sel,mass,1-mass)).astype('f')
    p=initialize(recipe['width'],recipe['seed'])
    m={k:np.zeros_like(x)for k,x in p.items()};v={k:np.zeros_like(x)for k,x in p.items()}
    for t in range(1,recipe['epoch']+1):
        q=as_weights(p,weight)
        z,tape=(mixed_forward if weight==16 else learn.forward)(q,data)
        loss,dz=learn.objective(data.y,z,w)
        g=hidden_backward(q,data,tape,dz,recur)if recur else learn.backward(q,data,tape,dz)
        for k in g:
            if p[k].ndim==2:g[k]+=.0003*p[k]
            if grad:g[k]=rounded(g[k],grad)
        norm=learn.adam(p,g,m,v,t,.012*(1/3 if t>60 else 1))
        assert np.isfinite(loss+norm)
    return p
def encode(p,bits,matrix=None):
    if matrix is None:return store(p,bits)
    mixed=store(p,8)
    mixed['weights'][matrix]=store(p,4)['weights'][matrix]
    mixed['four']=matrix
    return mixed
def restore(o):
    if 'four'not in o:return unpack(o)
    return {k:unpack(dict(bits=4 if k==o['four']else 8,weights={k:r}))[k]
        for k,r in o['weights'].items()}
def size(o):
    return sum(len(base64.b64decode(text))for r in o['weights'].values()for k,text in r.items() if k!='shape')
def precision():
    raw,_=corpus()
    sets=panels(raw)
    bundle=merge(raw)
    params,original=choice()
    gold={k:predict(original,d)for k,d in sets.items()}
    assert assess(original,sets)==params['scores']
    checks={};timing={}
    def compare(label,p,bits,matrix=None,config=None):
        o=encode(p,bits,matrix);dest=L/(label+'.json')
        dest.write_text(json.dumps(o,sort_keys=True,separators=(',',':'))+'\n')
        v=restore(load(dest))
        results={k:predict(v,d)for k,d in sets.items()}
        scores={k:report(sets[k],pred)['macro'] for k,pred in results.items()}
        errors=[]
        for key,bound in RULE.items():
            if max(s[key]-params['scores'][k]['all']['macro'][key]for k,s in scores.items())>bound:errors.append(key)
        differences={k:delta(gold[k],r)for k,r in results.items()}
        top=sum(s['top']for s in differences.values())
        if top>.01*sum(s['n']for s in differences.values()):errors.append('choice')
        timing[label]=benchmark(v,sets['work'])
        checks[label]=dict(raw=size(o),payload=dest.stat().st_size,pin=digest(dest),changes=differences,
                 scores=scores,top=top,rejected=errors,training=config)
        print(label,size(o),top,errors,flush=True)
    for b in (32,16,8,4):compare('post'+str(b),original,b)
    for k in ('D','V','U','W'):compare('four'+k,original,8,k)
    for label,cfg in CONFIG.items():
        p=run(bundle,params,**cfg)
        compare(label,p,16 if label=='mix'else 8,config=cfg)
        if 'weight'not in cfg:compare(label+'Float',p,32,config=cfg)
    survivors=[k for k,r in checks.items()if not r['rejected']]
    selected=min(survivors,key=lambda k:(checks[k]['payload'],checks[k]['top'],int(not k.startswith('post'))))
    summary=dict(code=digest(Path(__file__)),selection=digest(D/'choice.json'),codec=digest(Q/'codec99.py'),
        gradient=digest(Q/'gradient99.py'),panels=RULE,checks=checks,winner=selected)
    export(D/'precision.json',summary)
    export(D/'latency.json',dict(microseconds=timing))
    print('choice',selected,flush=True)
if __name__=='__main__':precision()
