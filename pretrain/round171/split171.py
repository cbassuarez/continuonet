"""Freeze the old probability of a light entrance and predict its later state."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import learn171 as fit
import settle171 as s
from settle171 import np,D,L,move,source

def binary(bank,split,far):
    features=[];truth=[];keys=[];rows=[];counts={}
    for key,stream,method in source.observations(bank,split):
        score,times,notes=s.aligned(bank,key)
        history={}
        for i,x,old,act,_ in stream:
            if not act or len(act['after'])>=3:continue
            horizon=s.after(score,times,notes,i,act)
            if isinstance(horizon,str):continue
            filled=int(horizon[0]>=s.HOLD)
            history[i]=(1,filled)
            if act['gap_ms']>=move.MIN_GAP/1000 or (far and act['choice']!='thin'):continue
            features.append(list(x)+list(s.earlier(history,i)))
            truth.append(filled);keys.append(key);rows.append((key,i))
    from collections import Counter
    by=Counter(keys);members=Counter((w,p)for w,p,t in by);represented=Counter(p for w,p in members)
    wgt=np.array([1/(by[k]*members[k[:2]]*represented[k[1]]*len(represented)) for k in keys])
    assert np.isclose(wgt.sum(),1)
    return np.asarray(features),np.asarray(truth),wgt,np.asarray([key[0]for key in keys])

def design(x,m,sd):
    z=np.clip((x[...,:len(m)]-m)/sd,-4,4)
    return np.concatenate([np.ones((*z.shape[:-1],1)),z],axis=-1)

def logistic(z):
    return 1/(1+np.exp(-z.clip(-40,40)))

def train(x,y,w,reg):
    a=np.zeros(x.shape[1])
    penalty=np.eye(len(a))*reg
    penalty[0,0]=0
    for i in range(35):
        p=logistic(x@a)
        grad=x.T@(w*(p-y))+penalty@a
        if np.max(np.abs(grad))<1e-11:return a
        hessian=x.T@((w*p*(1-p))[:,None]*x)+penalty
        a-=np.linalg.solve(hessian,grad)
    raise ValueError('optimizer did not converge')

def evaluate(d,arm):
    x=design(d['x'],np.asarray(arm['mean']),np.asarray(arm['sd']))
    coeff=np.asarray(arm['coeff'])
    p=logistic(x@coeff)
    original=fit.apply(move.load('recent',False),d)
    _,thin,breath,full=np.moveaxis(original,2,0)
    joint=np.stack([breath,full,thin*p,thin*(1-p)],axis=2)
    output=joint/joint.sum(axis=2,keepdims=True)
    metric=fit.losses(output,d)
    q,scale=fit.base.quantize(coeff)
    pc=logistic(x@(q.astype(float)*scale))
    eligible=(d['w']>0)&(d['y']>=2)
    metric['changes']=int(((pc>=.5)!=(p>=.5))[eligible].sum())
    metric['coarse']=dict(fill=float(d['w'][eligible]@p[eligible]/d['w'][eligible].sum()),
        observed=float(d['w'][eligible]@(d['y'][eligible]==2)/d['w'][eligible].sum()))
    return metric

def choose(data,spec):
    dev,details=s.collect(data,'dev')
    inputs={};models={};results={};losses={}
    for far,kind in ((True,'distant'),(False,'all')):
        x,y,w,work=binary(data,'train',far)
        inputs[kind]=dict(rows=len(y),delayed=int(y.sum()),rate=float(w@y))
        if far:
            d,_=s.collect(data,'train')
            assert len(y)==sum(spec['source']['train']['outcomes'][k] for k in ('delayed','light'))
        mu=w@x;std=np.sqrt(w@(x-mu)**2).clip(.10)
        for view,n in [('constant',0),('score',13),('current',22),('recent',44),
                       ('settling',len(s.FEATURES)),('permuted',len(s.FEATURES))]:
            if view in fit.INPUTS:assert fit.INPUTS[view]==n
            z=design(x,mu[:n],std[:n])
            target=y.copy()
            if view=='permuted':
                rng=np.random.default_rng(fit.base.SEED)
                for k in np.unique(work):target[work==k]=rng.permutation(y[work==k])
            tag=kind+'-'+view
            alternatives=[]
            for reg in (.01,.1,1.,10.)if n else (1.,):
                coeff=train(z,target,w,reg)
                arm=dict(reg=reg,coeff=coeff.tolist(),mean=mu[:n].tolist(),sd=std[:n].tolist())
                report=evaluate(dev,arm)
                alternatives.append((report['loss'],arm,report))
            loss,models[tag],results[tag]=min(alternatives,key=lambda q:q[0])
            losses[tag]=[t[0]for t in alternatives]
            print(tag,loss,results[tag]['resolution'])
    # Also score the exact split used by R022 in our previous comparison.
    p=spec['prior']
    models['inherited']=dict(mean=[],sd=[],coeff=[float(np.log(p[2]/p[3]))])
    results['inherited']=evaluate(dev,models['inherited'])
    assert np.isclose(results['inherited']['loss'],spec['development']['dev']['previous-recent']['loss'])
    assert np.ptp([q['original']for q in results.values()])<1.e-10
    selected=min((name for name in results if not name.endswith('permuted')),key=lambda n:results[n]['loss'])
    fit.write(L/'splits.json',models)
    return dict(inputs=inputs,selection=selected,results=results,alternatives=losses,models=source.digest(L/'splits.json'),
        primary=source.digest(D/'fit.json'),study=source.digest(Path(__file__)),plan=source.digest(D/'SECOND.md'))

if __name__=='__main__':
    mode=sys.argv[1]
    spec=json.loads((D/'fit.json').read_bytes())
    assert spec['inputs']==fit.identity()
    data=source.inputs(source.ARCHIVE)
    if mode=='fit':
        params=choose(data,spec)
        print('selected',params['selection'],params['inputs'])
        fit.write(D/'second.json',params)
    elif mode in ('evaluate','verify'):
        params=json.loads((D/'second.json').read_bytes())
        assert params['study']==source.digest(Path(__file__))and params['plan']==source.digest(D/'SECOND.md')
        assert params['primary']==source.digest(D/'fit.json')and params['models']==source.digest(L/'splits.json')
        models=json.loads((L/'splits.json').read_bytes())
        d,summ=s.collect(data,'test')
        results={name:evaluate(d,arm)for name,arm in models.items()}
        assert np.ptp([q['original']for q in results.values()])<1.e-10
        out=dict(frozen=source.digest(D/'second.json'),loss=results)
        if mode=='evaluate':fit.write(D/'transfer.json',out)
        else:assert json.loads((D/'transfer.json').read_bytes())==out
        for name in ('inherited',params['selection']):print(name,results[name]['loss'],results[name]['resolution'])
    else:raise SystemExit('fit, evaluate, verify')
