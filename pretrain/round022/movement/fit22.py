"""Full-sequence backpropagation for the R022 movement decision. No autograd dependency."""
import os
for env in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[env] = '1'
import argparse
import json
import sys
from pathlib import Path
import numpy as np
import movement22 as m
from extract22 import HERE, OUT, ROOT, SPLIT, digest

SEED = 22031
WIDTH = 12
BUDGET = 120
PENALTIES = (.0003, .003)
WEIGHTS = HERE / 'weights'


def write(file, payload):
    file.write_text(json.dumps(payload, indent=2, sort_keys=True, allow_nan=False)+'\n')


def dataset(name):
    path = OUT / (name + '.npz')
    meta = json.loads((OUT / (name+'.json')).read_text())
    assert digest(path) == meta['sha256']
    assert all(digest(ROOT/p) == d for p,d in meta['dependencies'].items())
    with np.load(path, allow_pickle=False) as f:
        d = dict(f)
    mask = d['y'] >= 0
    players = np.unique(d['player'])
    assert tuple(np.unique(d['work'])) == SPLIT[name] and len(players) == 7
    # Equal player, work, take, then usable join.
    w = np.zeros(mask.shape)
    for player in players:
        for work in SPLIT[name]:
            j = (d['player'] == player) & (d['work'] == work)
            assert j.sum() == 5
            w[j] = mask[j] / mask[j].sum(axis=1, keepdims=True)
    w /= w.sum()
    return d | {'w':w, 'y':np.where(mask, d['y'], 0), 'meta':meta}


def quantize(a, axis=None):
    peak = np.max(np.abs(a), axis=axis, keepdims=True)
    scale = np.maximum(peak, 1.e-18) / 127.
    q = np.rint(a / scale).clip(-127,127).astype(np.int8)
    return q, scale


def pack(a):
    q, s = quantize(a)
    return q.astype(float)*s


def reorder(data):
    """Replace only older histories with those of another performer, same work, take and time."""
    old = data['older']
    order = np.arange(len(old))
    for w in np.unique(data['work']):
        for t in np.unique(data['take']):
            which = np.flatnonzero((data['work'] == w) & (data['take'] == t))
            if len(which):
                assert len(which) == 7
                order[which] = np.roll(which, 2)
    assert np.all(data['player'] != data['player'][order])
    return data | {'older':old[order]}


def normalization(d):
    mu = np.sum(d['x'] * d['w'][..., None], axis=(0,1))
    sd = np.sum((d['x'] - mu)**2 * d['w'][..., None], axis=(0,1))**.5
    return mu, sd.clip(.10)


def transform(d, mean, scale):
    return d | {'x':np.clip((d['x'][...,:len(mean)] - mean) / scale, -4, 4)}


def prior(d):
    return np.bincount(d['y'].ravel(), weights=d['w'].ravel(), minlength=len(m.CLASSES))


def initialize(n, frequencies, memory):
    weights = {'W':np.zeros((n, 4)), 'b':np.log(frequencies)}
    if memory:
        rng = np.random.default_rng(SEED)
        weights.update(E=rng.normal(0, .2, (len(m.FEEDBACK),WIDTH)),
                       V=rng.normal(0, .03, (WIDTH,4)),
                       decay=np.linspace(-1., 3., WIDTH))
    return weights


def probabilities(params, d):
    # The feed at timestep i represents the completed transition i-3, never the candidate i.
    z = d['x'] @ params['W'] + params['b']
    h, r, v = None, None, None
    if 'E' in params:
        r = 1./(1.+np.exp(-params['decay']))
        v = np.tanh(d['older'] @ params['E'])
        h = np.zeros((v.shape[0], v.shape[1]+1, v.shape[2]))
        for t in range(v.shape[1]):
            h[:, t+1] = r*h[:,t] + (1.-r)*v[:,t]
        z += h[:,1:] @ params['V']
    z -= z.max(axis=-1,keepdims=True)
    scores = np.exp(z)
    return scores / scores.sum(axis=-1,keepdims=True), (h,r,v)


def nll(p,y):
    return -np.log(np.take_along_axis(p,y[...,None],axis=2)[...,0].clip(1e-300))


def loss_grad(params,d,l2,low_precision=False):
    pred, (h, r, v) = probabilities(params, d)
    loss = np.sum(d['w'] * nll(pred,d['y']))
    dz = d['w'][...,None] * (pred - np.eye(4)[d['y']])
    if low_precision:
        dz = pack(dz)
    def reduce(a,b):
        return a.reshape(-1,a.shape[2]).T @ b.reshape(-1,b.shape[2])
    grads = {'W':reduce(d['x'],dz), 'b':dz.sum(axis=(0,1))}
    if 'E' in params:
        grads['V'] = reduce(h[:,1:], dz)
        direct = dz @ params['V'].T
        dv = np.zeros_like(direct)
        gr = np.zeros_like(r)
        dh = np.zeros_like(h[:,0])
        for t in range(dz.shape[1]-1,-1,-1):
            dh += direct[:,t]
            if low_precision:
                dh = pack(dh)
            gr += np.sum(dh*(h[:,t]-v[:,t]), axis=0)
            dv[:,t] = (1.-r) * dh * (1.-v[:,t]**2)
            dh *= r
        grads['E'] = reduce(d['older'],dv)
        grads['decay'] = gr*r*(1.-r)
    for k in params:
        if k not in ('decay', 'b'):
            loss += .5*l2*np.sum(params[k]**2)
            grads[k] += l2*params[k]
        if low_precision:
            grads[k] = pack(grads[k])
    return loss, grads


def check_derivatives(d, frequencies):
    rng = np.random.default_rng(SEED)
    tiny = {k:d[k][:3,:15].copy() for k in ('x','y','w','older')}
    tiny['w'] /= tiny['w'].sum()
    p = initialize(tiny['x'].shape[2], frequencies, True)
    p['W'] += rng.normal(0,.02,p['W'].shape)
    loss, gradient = loss_grad(p,tiny,.0003)
    errors = {}
    for k,v in p.items():
        step = rng.normal(size=v.shape)
        step /= np.linalg.norm(step)
        delta = 1.e-5
        plus = loss_grad(p|{k:v+delta*step}, tiny, .0003)[0]
        minus = loss_grad(p|{k:v-delta*step}, tiny, .0003)[0]
        errors[k] = float(abs((plus-minus)/(2*delta) - np.sum(gradient[k]*step)))
    assert max(errors.values()) < 1.e-8
    for _ in range(12):
        _, g = loss_grad(p,tiny,.0003)
        for k in p:
            p[k] -= .05*g[k]
    after = loss_grad(p,tiny,.0003)[0]
    assert after < loss
    return {'derivative_max_error':errors, 'tiny_before':loss, 'tiny_after':after}


def train(params, train_data, dev, reg, low_precision):
    best, curve = None, []
    m1 = {k:np.zeros_like(v) for k,v in params.items()}
    m2 = {k:np.zeros_like(v) for k,v in params.items()}
    for step in range(1, BUDGET+1):
        _, grads = loss_grad(params,train_data,reg,low_precision)
        for k,g in grads.items():
            m1[k] = .9*m1[k] + .1*g
            m2[k] = .999*m2[k] + .001*g*g
            params[k] -= .025 * (m1[k]/(1.-.9**step)) / ((m2[k]/(1.-.999**step))**.5 + 1.e-8)
        if step % 5 == 0:
            def score(d):
                p = probabilities(params,d)[0]
                return float(np.sum(nll(p,d['y'])*d['w']))
            current = {'step':step, 'train':score(train_data), 'dev':score(dev), 'l2':reg}
            curve.append(current)
            if best is None or current['dev'] < best[0]['dev']:
                best = current, {k:v.copy() for k,v in params.items()}
    return best, curve


def save(name, features, mu, scale, params):
    files = {}
    base = dict(features=features, classes=m.CLASSES, mean=mu, scale=scale)
    for mode in ('float','int8'):
        kw = dict(base)
        for key,val in params.items():
            if mode == 'int8':
                kw[key], kw['q_'+key] = quantize(val, axis=0)
            else:
                kw[key] = val
        path = WEIGHTS/(name + ('.int8.npz' if mode=='int8' else '.npz'))
        np.savez_compressed(path, **kw)
        files[path.name] = {'sha256':digest(path), 'bytes':path.stat().st_size}
    return files


def fit():
    a,b = dataset('train'),dataset('dev')
    mu,scale = normalization(a)
    freq = prior(a)
    checks = check_derivatives(transform(a,mu,scale),freq)
    curves = {}
    WEIGHTS.mkdir(exist_ok=True)
    report = {'seed':SEED, 'budget':BUDGET, 'l2':PENALTIES, 'width':WIDTH, 'priors':freq.tolist(),
              'python':sys.version, 'numpy':np.__version__, 'checks':checks,
              'source':{d['meta']['split']:d['meta'] for d in (a,b)}, 'models':{},
              'training_code':digest(Path(__file__)), 'plan':digest(HERE/'PLAN.md')}
    for name in m.ARMS:
        base = name if name in m.FEATURES else 'long'
        features = m.FEATURES[base]
        mean,std = mu[:len(features)], scale[:len(features)]
        train_data = transform(a,mean,std)
        dev = transform(b,mean,std)
        if name == 'permuted':
            rng = np.random.default_rng(SEED)
            y = train_data['y'].copy()
            for work in SPLIT['train']:
                j = (train_data['work'][:,None] == work) & (train_data['w']>0)
                y[j] = rng.permutation(y[j])
            train_data['y'] = y
        curves[name] = []
        runs = []
        for penalty in PENALTIES:
            w = initialize(len(features),freq,base=='long')
            candidate, curve = train(w,train_data,dev,penalty,name=='back8')
            curves[name].append(curve)
            runs.append(candidate)
        selected, weights = min(runs,key=lambda row:row[0]['dev'])
        report['models'][name] = selected | {'files':save(name,features,mean,std,weights),
                                             'parameters':sum(w.size for w in weights.values())}
        print(name,selected,flush=True)
    write(OUT/'curves.json',curves)
    write(HERE/'fit.json',report)


def breakdown(pred,d):
    truth = d['y']
    probs = pred
    def mean(values,cond=True):
        mass = d['w']*cond
        if mass.sum() == 0.:
            return None
        return float(np.sum(mass*values)/mass.sum())
    loss = nll(probs,truth)
    result = {'nll':mean(loss),'by_player':{str(player):mean(loss,(d['player']==player)[:,None]) for player in np.unique(d['player'])},
              'accent':mean(loss,d['accent']), 'interior':mean(loss,~d['accent']),
              'brier':mean(((probs-np.eye(4)[truth])**2).sum(axis=-1)),
              'accuracy':mean(probs.argmax(axis=-1)==truth), 'classes':{}}
    far = truth>0
    dist = probs[...,1:].sum(axis=2)
    result['far_nll'] = mean(-np.log(np.where(far,dist,1.-dist).clip(1.e-30)))
    result['far_strategy'] = mean(loss + np.log(dist.clip(1.e-30)),far)
    for i,label in enumerate(m.CLASSES):
        q = probs[...,i]
        result['classes'][label] = {'observed':mean(truth==i), 'estimated':mean(q),
                                    'loss_given_class':mean(loss,truth==i),
                                    'brier':mean((q-(truth==i))**2)}
    return result


def evaluate_one(d,fit_report):
    p = np.broadcast_to(fit_report['priors'], d['w'].shape+(4,))
    report = {'constant':breakdown(p,d)}
    for name in m.ARMS:
        pair = []
        for quantized in (False,True):
            w = dict(m.load(name,quantized))
            dataset = transform(d,w.pop('mean'),w.pop('scale'))
            prob = probabilities(w,dataset)[0]
            pair.append(prob)
            suffix = '_int8' if quantized else ''
            report[name+suffix] = breakdown(prob,d)
            if name == 'long' and not quantized:
                swapped = reorder(dataset)
                report['older_swapped'] = breakdown(probabilities(w,swapped)[0],d)
                erased = dataset | {'older':np.zeros_like(dataset['older'])}
                report['older_erased'] = breakdown(probabilities(w,erased)[0],d)
        a,b = pair
        report[name+'_int8'].update(max_prob_difference=float(abs(a-b)[d['w']>0].max()),
                                   argmax_changes=int(np.sum((a.argmax(2) != b.argmax(2)) & (d['w']>0))))
    print(d['meta']['split'],[(k, round(v['nll'],6)) for k,v in report.items()])
    return report


def evaluate():
    report = json.loads((HERE/'fit.json').read_text())
    assert digest(Path(__file__)) == report['training_code']
    assert digest(HERE/'PLAN.md') == report['plan']
    for row in report['models'].values():
        for name,info in row['files'].items():
            assert digest(WEIGHTS/name) == info['sha256']
    data = {name:dataset(name) for name in SPLIT}
    assert all(report['source'][k] == data[k]['meta'] for k in ('train','dev'))
    results = {k:evaluate_one(d,report) for k,d in data.items()}
    results['test_source'] = data['test']['meta']
    results['fit_sha256'] = digest(HERE/'fit.json')
    write(HERE/'results.json',results)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('fit','evaluate'))
    args = parser.parse_args()
    {'fit':fit,'evaluate':evaluate}[args.action]()
