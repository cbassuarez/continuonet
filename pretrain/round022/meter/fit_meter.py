"""Frozen controls for the meter and pre-ending study. Run fit before opening test."""
import os
for key in ('VECLIB_MAXIMUM_THREADS','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[key]='1'
import argparse
import json
import numpy as np
from extract_meter import HERE, OUT, ROOT, FEATURES, BASE, ACC, METER, END, digest, save

FLAT = BASE + ACC
BLOCKS = {'duration':BASE, 'accent':FLAT, 'meter':FLAT+METER, 'ending':FLAT+END,
          'both':FEATURES}
PENALTIES = (.0001,.001,.01)


def indices(names):
    return [FEATURES.index(name) for name in names]


def data(split):
    audit = json.loads((OUT/(split+'.json')).read_text())
    path = OUT/(split+'.npz')
    assert digest(path) == audit['sha256']
    assert tuple(audit['features']) == FEATURES
    assert all(digest(ROOT/name)==value for name,value in audit['code'].items())
    with np.load(path,allow_pickle=False) as f:
        d = dict(f)
    assert np.all(np.isfinite(d['x']))
    w = np.zeros(len(d['x']))
    for source in np.unique(d['source']):
        groups = np.unique(d['group'][d['source']==source])
        for key in groups:
            mask = d['group']==key
            w[mask] = 1./len(groups)/mask.sum()
    d['w'] = w/w.sum()
    d['audit'] = audit
    return d


def standard(d):
    mean = d['w']@d['x']
    sd = (d['w']@((d['x']-mean)**2))**.5
    return mean,sd.clip(.1)


def design(d,model):
    x = d['x'][:,indices(model['features'])]
    a = np.clip((x-model['mean'])/model['sd'],-4,4)
    return np.column_stack((np.ones(len(a)),a))


def sigmoid(z):
    return np.exp(-np.logaddexp(0.,-z))


def logloss(z,d):
    return np.logaddexp(0., z)-d['y']*z


def regression(x,d,penalty):
    l2 = np.eye(x.shape[1])*penalty
    l2[0,0]=0
    theta = np.zeros(x.shape[1])
    for step in range(40):
        p = sigmoid(x@theta)
        g = x.T@(d['w']*(p-d['y'])) + l2@theta
        h = x.T@((d['w']*p*(1.-p))[:,None]*x) + l2
        theta -= np.linalg.solve(h,g)
        if np.linalg.norm(g) < 1.e-9:
            return theta, step+1
    raise ArithmeticError('No convergence')


def predict(model,d):
    return design(d,model) @ model['theta']


def fit():
    train, dev=data('train'), data('dev')
    assert set(train['group']).isdisjoint(dev['group'])
    mu,sd = standard(train)
    results = dict(plan_sha256=digest(HERE/'PLAN.md'), code=digest(HERE/'fit_meter.py'),
                   source={'train':train['audit'],'dev':dev['audit']},models={})
    for name,cols in BLOCKS.items():
        ids=indices(cols)
        model=dict(features=cols,mean=mu[ids].tolist(),sd=sd[ids].tolist())
        x = design(train,model)
        cases = []
        for penalty in PENALTIES:
            theta,steps=regression(x,train,penalty)
            dev_loss = float(dev['w']@logloss(predict(model|{'theta':theta},dev),dev))
            cases.append(dict(penalty=penalty,dev=dev_loss,steps=steps,theta=theta.tolist()))
        choice = min(cases,key=lambda c:c['dev'])
        results['models'][name]=model | choice | {'grid':[(r['penalty'],r['dev'])for r in cases]}
        print(name,choice['penalty'],round(choice['dev'],6))
    save(HERE/'fit.json',results)


def displace(d,features):
    """Same movement's feature blocks, rotated together without touching any labels."""
    x = d['x'].copy()
    idx=indices(features)
    for piece in np.unique(d['work']):
        rows = np.flatnonzero(d['work']==piece)
        x[np.ix_(rows,idx)] = x[np.ix_(np.roll(rows,max(1,len(rows)//3)),idx)]
    return d | {'x':x}


def summary(d,model):
    z = predict(model,d)
    y = d['y']
    p = sigmoid(z)
    nll = logloss(z,d)
    def part(mask):
        w = d['w'][mask]
        if not len(w):
            return None
        w /= w.sum()
        return dict(count=len(w),groups=len(np.unique(d['group'][mask])),
                    nll=float(w@nll[mask]),brier=float(w@(p[mask]-y[mask])**2),
                    estimated=float(w@p[mask]),observed=float(w@y[mask]))
    subsets = {'all':d['w']>0,'pre_ending':d['distance']>0, 'arrival':d['distance']==0,
               'structural':~np.isin(d['endpoint'], ('none','inside')),
               'same_bar_length':np.isin(d['sig'],('3/4','6/8'))}
    for name in ('group','source','sig','endpoint','distance'):
        for key in np.unique(d[name]):
            subsets[name+'/'+str(key)] = d[name]==key
    return {name:part(mask) for name,mask in subsets.items() if np.any(mask)}


def evaluate():
    model = json.loads((HERE/'fit.json').read_text())
    assert model['plan_sha256']==digest(HERE/'PLAN.md')
    assert model['code']==digest(HERE/'fit_meter.py')
    seen = set()
    report = {'fit_sha256':digest(HERE/'fit.json')}
    arms = model['models']
    for split in ('train','dev','test'):
        d = data(split)
        if split != 'test':
            assert d['audit'] == model['source'][split]
        else:
            report['test_source'] = d['audit']
        assert seen.isdisjoint(d['group'])
        seen.update(d['group'])
        results = {name:summary(d,arm) for name,arm in arms.items()}
        for case,features in [('meter',METER),('ending',END)]:
            results[case+'_displaced'] = summary(displace(d,features),arms['both'])
        report[split] = results
        print(split,[(k,round(v['all']['nll'],6)) for k,v in results.items()])
    save(HERE/'results.json',report)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('fit','evaluate'))
    args=parser.parse_args()
    {'fit':fit,'evaluate':evaluate}[args.action]()
