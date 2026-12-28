"""Conditional forecasts for already distant moves. No changes to the inference archive."""
from pathlib import Path
from hashlib import sha256
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from settle171 import D,L,source,move,np,collect,checks,FEATURES,LABELS
import fit22 as base

INPUTS={k:len(move.FEATURES[k])for k in ('score','current','recent')}
INPUTS.update({k:len(FEATURES)for k in ('settling','long','back8','permuted')})
CLASS=['breath','full','delayed','light']
assert list(LABELS)==CLASS

def identity():
    files=[D/f for f in ('PLAN.md','learn171.py','settle171.py')]
    files+=[Path(m.__file__)for m in (base,source,move)]
    files+=[source.ROOT/p for p in ('player/align.py','player/corpus.py','player/legacy/score.py')]
    files.extend(base.WEIGHTS/v for v in ('current.int8.npz','recent.npz'))
    return {str(f.relative_to(source.ROOT)):source.digest(f)for f in files}

def write(path,data):
    path.write_text(json.dumps(data,sort_keys=True,allow_nan=False,indent=1)+'\n')

def weights_digest(w):
    h=sha256()
    for k,v in sorted(w.items()):
        h.update(k.encode());h.update(str(v.shape).encode());h.update(v.tobytes())
    return h.hexdigest()

def frozen(name,arm):
    with np.load(L/(name+'.npz'),allow_pickle=False)as f:
        assert f['classes'].tolist()==CLASS
        assert f['features'].tolist()==list(FEATURES[:INPUTS[name]])
        w={k:f[k]for k in f.files if k not in ('features','classes')}
    assert weights_digest(w)==arm['weights']
    return w

def fit(data):
    a,b=map(lambda key:data[key][0],('train','dev'))
    freq=base.prior(a)
    assert len(freq)==len(CLASS)and min(freq)>0
    mu,sd=base.normalization(a)
    checks=base.check_derivatives(base.transform(a,mu,sd),freq)
    store={};curves={}
    for name,n in INPUTS.items():
        train=base.transform(a,mu[:n],sd[:n])
        dev=base.transform(b,mu[:n],sd[:n])
        if name=='permuted':
            rng=np.random.default_rng(base.SEED)
            y=train['y'].copy()
            for work in source.SPLIT['train']:
                mask=(train['work'][:,None]==work)&(train['w']>0)
                y[mask]=rng.permutation(y[mask])
            train=train|dict(y=y)
        candidates=[]
        curves[name]=[]
        for penalty in base.PENALTIES:
            init=base.initialize(n,freq,name in ('long','back8'))
            candidate,curve=base.train(init,train,dev,penalty,name=='back8')
            candidates.append(candidate);curves[name].append(curve)
        chosen,w=min(candidates,key=lambda x:x[0]['dev'])
        arm=dict(chosen,coefficients=sum(v.size for v in w.values()))
        raw=dict(w,mean=mu[:n],scale=sd[:n])
        arm['weights']=weights_digest(raw)
        path=L/(name+'.npz')
        np.savez_compressed(path,classes=CLASS,features=FEATURES[:n],**raw)
        assert all(np.array_equal(v,raw[k])for k,v in frozen(name,arm).items())
        store[name]=arm
        print(name,chosen,flush=True)
    write(L/'curves.json',curves)
    return dict(archive=source.EXPECTED,classes=CLASS,seed=base.SEED,steps=base.BUDGET,
                penalties=base.PENALTIES,width=base.WIDTH,inputs=identity(),
                checks=checks,source={k:v[1]for k,v in data.items()},prior=freq.tolist(),
                arms=store)

def losses(pred,d):
    y=d['y']
    nll=base.nll(pred,y)
    merged=np.stack([pred[:,:,0],pred[:,:,1],pred[:,:,2:].sum(axis=2)],2)
    hard=base.nll(merged,np.minimum(y,2))
    late=base.nll(pred[:,:,2:]/pred[:,:,2:].sum(axis=2,keepdims=True),np.maximum(0,y-2))
    def value(vals,mask=True):
        w=d['w']*mask
        return float(np.sum(vals*w)/w.sum())if w.sum()>0 else None
    assert np.allclose(hard+late*(y>=2),nll)
    return dict(loss=value(nll),original=value(hard),resolution=value(late,y>=2),
        expected={cl:value(pred[:,:,i])for i,cl in enumerate(CLASS)},
        actual={cl:value(y==i)for i,cl in enumerate(CLASS)},
        downbeat=value(nll,d['accent']),estimated=value(nll,~d['annotated'][:,None]),
        annotated=value(nll,d['annotated'][:,None]),
        by_player={str(p):value(nll,(d['player']==p)[:,None]) for p in np.unique(d['player'])})

def apply(raw,data,precision=False):
    params={k:v for k,v in raw.items()if k not in ('mean','scale')}
    if precision:
        params={k:q.astype(float)*scale for k,v in params.items()
                for q,scale in [base.quantize(v,axis=0)]}
    x=base.transform(data,raw['mean'],raw['scale'])
    return base.probabilities(params,x)[0]

def assess(d,spec):
    result={}
    freq=np.asarray(spec['prior'])
    tau=freq[2]/sum(freq[2:])
    result['constant']=losses(np.broadcast_to(freq,d['y'].shape+(4,)),d)
    for model in ('current','recent'):
        original=apply(move.load(model,model=='current'),d)
        _,thin,breath,full=np.moveaxis(original,2,0)
        joint=np.stack([breath,full,thin*tau,thin*(1-tau)],axis=2)
        result['previous-'+model]=losses(joint/joint.sum(axis=2,keepdims=True),d)
    for name,arm in spec['arms'].items():
        raw=frozen(name,arm)
        prob=apply(raw,d)
        metric=losses(prob,d)
        quant=apply(raw,d,True)
        w=(d['w']>0)
        v=(quant.argmax(axis=2)!=prob.argmax(axis=2))&w
        metric['compressed']=dict(loss=losses(quant,d)['loss'],changed=int(v.sum()),
               worst=float(abs(quant-prob)[w].max()))
        result[name]=metric
        if name=='long':
            result['exchange']=losses(apply(raw,base.reorder(d)),d)
            result['muted']=losses(apply(raw,d|dict(older=np.zeros_like(d['older']))),d)
    return result

def main(mode):
    L.mkdir(parents=True,exist_ok=True)
    checks()
    data=source.inputs(source.ARCHIVE)
    if mode=='fit':
        bank={k:collect(data,k)for k in ('train','dev')}
        spec=fit(bank)
        metrics={k:assess(d,spec) for k,(d,_)in bank.items()}
        for k in INPUTS:
            assert np.isclose(metrics['dev'][k]['loss'],spec['arms'][k]['dev'])
        spec['development']=metrics
        spec['preferred']=min((k for k in metrics['dev']if k not in ('permuted','exchange','muted')),
                              key=lambda k:metrics['dev'][k]['loss'])
        print('development',spec['preferred'],flush=True)
        write(D/'fit.json',spec)
    elif mode in ('evaluate','verify'):
        spec=json.loads((D/'fit.json').read_bytes())
        assert spec['inputs']==identity()and spec['archive']==source.EXPECTED
        d,summary=collect(data,'test')
        report=dict(fit=source.digest(D/'fit.json'),source=summary,loss=assess(d,spec))
        if mode=='evaluate':write(D/'evaluation.json',report)
        else:assert json.loads((D/'evaluation.json').read_bytes())==report
        print('development choice',spec['preferred'],summary['outcomes'])
        for k,t in report['loss'].items():print(k,round(t['loss'],6),round(t['resolution'],6))
    else:raise SystemExit('fit, evaluate, verify')
if __name__=='__main__':main(sys.argv[1])
