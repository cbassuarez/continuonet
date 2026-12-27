"""Distill the difference between two causal pulse forecasts. Development editions only."""
import json,sys
from pathlib import Path
from collections import Counter
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import fit70 as f
from observe70 import o
def params(data,keys):
    groups=[data[k]['r']for k in keys]
    n=sum(map(len,groups))
    rows=sum(groups,[])
    w=np.array([1/len(g)/len(keys)for g in groups for _ in g])
    y=np.array([int(r['target'][1]>0)for r in rows],float)
    # Fixed Newton updates. The player uses only the part explained by memory.
    fits={}
    for name in ('recent','matched','displaced'):
        X=design(rows,name)
        coef=f.fit(X,y,w)
        p=np.exp(-np.logaddexp(0,-X@coef))
        grad=X.T@(w*(p-y))+np.r_[0.,f.LAMBDA*coef[1:]]
        assert np.abs(grad).max()<1e-9
        fits[name]=coef
    fits['delta']=fits['matched']-np.pad(fits['recent'],(0,4))
    assert fits['delta'].shape==(24,)
    return fits
def design(rows,name):
    return np.array([f.features(r,0,name)for r in rows],float)
def quantize(coef,bits=8):
    maxval=2**(bits-1)-1
    scale=float(max(abs(coef))/maxval)
    q=np.rint(coef/scale).astype(np.int8)
    assert min(q)>=-maxval and max(q)<=maxval
    return dict(scale=scale,weights=q.tolist())
def loss(data,key,coef):
    rows=data[key]['r']
    y=np.array([int(r['target'][1]>0)for r in rows],float)
    z={name:design(rows,name)@coef[name]for name in ('recent','matched','displaced')}
    base=z['recent']
    X=design(rows,'matched')
    assert np.max(np.abs(X@coef['delta']+base-z['matched']))<1e-12
    z['copy90']=np.log(9.)*(2*X[:,-3]-1.)
    drift={}
    for bits in (4,8):
        model=quantize(coef['delta'],bits)
        approx=base+X@np.array(model['weights'])*model['scale']
        k='q'+str(bits)
        z[k]=approx
        diff=approx-z['matched']
        drift[k]=dict(maxLogOdds=float(max(abs(diff))),absLogOdds=float(abs(diff).mean()),
           labelChanges=int(np.sum((approx>=0)!=(z['matched']>=0))))
    return dict(pulses=len(rows),changes=int(np.sum(y!=X[:,-3])),scores={k:f.evaluate(v,y)for k,v in z.items()},drift=drift)
def check(data,composer):
    folds={}
    for k,v in data.items():
        train=[j for j,d in data.items() if j!=k and (not composer or d['composer']!=v['composer'])]
        pred=loss(data,k,params(data,train))
        folds[k]=dict(training=train,**pred)
    means={key:np.mean([w['scores'][key]for w in folds.values()],axis=0).tolist()for key in pred['scores']}
    match=json.loads((D/'results.json').read_bytes())['meters']['3/4']['composer'if composer else'main']
    for k in ('matched','displaced','recent'):np.testing.assert_allclose(means[k],match['mean'][k],atol=1e-10,rtol=0)
    for k in ('recent','displaced'):assert np.all(np.array(means['q8'])<means[k])
    wins={k:(np.array([v['scores'][k]for v in folds.values()])>
          np.array([v['scores']['q8']for v in folds.values()])).sum(0).tolist()for k in ('recent','displaced','copy90')}
    print('composer'if composer else'works',[(k,round(v[0],5),round(v[1],5))for k,v in means.items()],wins)
    return dict(means=means,wins=wins,folds=folds)
def run():
    corpus={k:dict(composer=v['composer'],r=[r for r in v['observations']if r['gap']==4])
            for k,v in f.load().items() if v['panel']=='keys' and v['meter']=='3/4'}
    assert len(corpus)==7 and sum(len(v['r'])for v in corpus.values())==1119
    assert sum(len(v['r'])for v in corpus.values()if v['composer']=='lully')==282
    source=json.loads((D.parents[1]/'round056/dance/editions.json').read_bytes())['works']
    credits={key:{k:source[key][k]for k in ('composer','edition','bounds','part','license','sha256','url')}for key in corpus}
    assert all('creativecommons.org/publicdomain/'in v['license']for v in credits.values())
    folds={v:check(corpus,v=='composer')for v in ('work','composer')}
    fitted=params(corpus,list(corpus))
    coef=fitted['delta']
    pins={k:f.sha(D/k)for k in ('../PLAN.md','FIT.md','results.json','fit70.py','train70.py','inventory.json')}
    tags=['bias','second','third','low','lowInside','far','events','exact']
    tags+=[k+'_'+what for k in ('ago3','ago2','ago1','matched')for what in ('at','inside','several','held')]
    out=dict(pins=pins,folds=folds,features=tags,coef=coef.tolist(),q4=quantize(coef,4),q8=quantize(coef))
    o.save(D/'precision.json',out)
    model=dict(precision='signed int8',meter='3/4',target='upper attack inside pulse',
               editionCount=7,pulses=1119,sources=credits,**out['q8'])
    o.save(D.parent/'phrase70.json',model)
if __name__=='__main__':run()
