"""Small-network scaling study using only the two designated development folds."""
import hashlib
import json
import math
from pathlib import Path
import re
import sys
from collections import Counter, defaultdict

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SOURCE = ROOT/'local/specials/cadence-data'
SPLIT = ROOT/'pretrain/specials/work-splits.json'
OUT = ROOT/'local/round022/scale'
sys.path.insert(0, str(HERE.parent/'cadence'))
from fit import Dataset, gradient, contour, digest, save, gradient_check
from policy import forward

SEEDS = (2301, 2302)
WIDTHS = (20, 200, 2000)
FRACTIONS = (3, 25, 247)
BATCH = 384


def inventory(path, allowed):
    indexed, inc = defaultdict(list), hashlib.sha256()
    find = re.compile(r'"work"\s*:\s*("(?:[^"\\]|\\.)*")')
    for raw in path.open():
        # Filter on the group identifier before decoding the rest of the record.
        work = json.loads(find.search(raw).group(1))
        if work not in allowed:
            continue
        r = json.loads(raw)
        assert r['work']==work
        inc.update(raw.encode())
        if r['meter'] is None or r['beat'] is None:
            continue
        a,b = r['bass']
        down = b-a == -1 and r['bass_steps'] == -1
        for i,(x,y) in enumerate(r['upper']):
            if not r['continuous'][i] or x <= a or y <= b:
                continue
            indexed[work].append((work, [a,b,x,y,*r['dur'],r['meter'],r['beat']],
                                  contour(r['path'][i]),down,False,False))
    return indexed,inc.hexdigest()


def take(index, works):
    d = Dataset([r for w in works for r in index[w]])
    d.x = d.x.astype(np.float32)
    d.trainwt = d.trainwt.astype(np.float32)
    assert set(d.names)==set(works)
    return d


def init(width,seed,typ=np.float32):
    rng=np.random.default_rng(seed)
    return [v.astype(typ) for v in (rng.normal(size=(42,width))/math.sqrt(42),np.zeros(width),
                                   rng.normal(size=(width,3))/math.sqrt(width),np.zeros(3))]


def diffcheck(train):
    errors = gradient_check(train)
    # Run the identical microbatch in both arithmetic types, with identical starting values.
    params = init(20, 2026)
    loss, g = gradient(params, train.x[:17], train.y[:17], train.trainwt[:17])
    f, gf = gradient([t.astype(float) for t in params], train.x[:17].astype(float),
                     train.y[:17],train.trainwt[:17].astype(float))
    err = max(float(np.abs(a-b).max()) for a,b in zip(g,gf))
    assert err < 1e-6 and abs(loss-f)<1.e-6 and all(t.dtype==np.float32 for t in g)
    return dict(errors,gradient32_max_error=err)


def loss(d, prob, descending=False):
    mask=d.down if descending else np.ones(len(prob),bool)
    if not mask.any():
        return None
    ids=d.ids[mask]
    n=np.bincount(ids)
    values=-np.log(np.maximum(prob[mask,d.y[mask]],1.e-30))
    total=np.bincount(ids,weights=values)
    bywork=total/np.maximum(1,n)
    return dict(n=len(ids),mean=float(bywork[n>0].mean()),
                bywork={str(d.names[j]):round(float(bywork[j]),8) for j in np.flatnonzero(n)})


def predict(d, fn):
    return np.concatenate([fn(d.x[start:start+BATCH]) for start in range(0,len(d.y),BATCH)])


def scaled(g,axis=None):
    scale=np.maximum(np.max(np.abs(g),axis=axis)/np.float32(127),np.float32(1e-12))
    q = np.rint(g/scale).clip(-127,127).astype(np.int8)
    return q, scale.astype(np.float32)


def train(theta, d, dev, seed, width, epochs, rate, size, backward):
    lr = rate/math.sqrt(width/20)
    rng = np.random.default_rng(seed)
    mu, var, residual = ([np.zeros_like(v) for v in theta] for _ in range(3))
    history = []
    steps, count, retained, power, err = 0,0,0,0.,0.
    for epoch in range(1,epochs+1):
        perm = np.empty(size,dtype=int)
        for start in range(0,size,len(d.y)):
            n=min(size-start,len(d.y))
            perm[start:start+n]=rng.permutation(len(d.y))[:n]
        # A duplicate control draws the same number of windows, mixed across repetitions.
        if size>len(d.y):
            rng.shuffle(perm)
        for start in range(0, size, BATCH):
            j = perm[start:start+BATCH]
            _, grads = gradient(theta, d.x[j], d.y[j], d.trainwt[j])
            steps+=1
            for t,g,m,v,r in zip(theta,grads,mu,var,residual):
                if backward:
                    u = g+r
                    q,scale = scaled(u)
                    g = q.astype(np.float32)*scale
                    r[:] = u-g
                    power += float(np.sum(u*u))
                    err += float(np.sum(r*r))
                    count += q.size
                    retained += int(np.count_nonzero(q))
                m[:] = .9*m+.1*g
                v[:] = .999*v+.001*g*g
                t -= lr*(m/(1-.9**steps)/(np.sqrt(v/(1-.999**steps))+1e-8)+.002*t)
        if epoch in (1,3,6,epochs):
            line = dict(epoch=epoch,steps=steps)
            for key,group in (('train',d),('dev',dev)):
                probs=predict(group,lambda x: forward(theta,x)[0])
                assert np.isfinite(probs).all()
                line[key]=round(loss(group,probs)['mean'],7)
                if epochs==10:
                    val=loss(group,probs,True)
                    line[key+'_descending']=round(val['mean'],7) if val else None
            history.append(line)
    result = dict(lr=lr,n=len(d.y),windows_per_epoch=size,history=history)
    if backward:
        result.update(relative_roundtrip_l2=math.sqrt(err/power),fraction_nonzero=retained/count)
    return result


def compare(d, p, q, ref):
    alt = loss(d,q,True)
    a,b = p[d.down],q[d.down]
    gap = np.abs(a-b)
    deltas=np.array([alt['bywork'][k]-v for k,v in ref['bywork'].items()])
    stats=dict(delta=alt['mean']-ref['mean'],
               mean_abs=float(gap.mean()),max_abs=float(gap.max()),p95=float(np.quantile(gap,.95)),
               disagreements=int(sum(a.argmax(1)!=b.argmax(1))),n=len(a),
               groups_better=int(sum(deltas<0)),groups_worse=int(sum(deltas>0)),
               worst_group=float(deltas.max()))
    stats['passed'] = bool(stats['delta']<=.005 and stats['mean_abs']<=.005 and
                           stats['disagreements'] <= .01*len(a))
    return stats


def encode_int8(theta):
    w,b,v,c=theta
    qw,sw=scaled(w,axis=0)
    qv,sv=scaled(v,axis=0)
    return dict(w=qw,b=b,v=qv,c=c,sw=sw,sv=sv)


def infer_int8(par,x,integer):
    def dot(a,scale,name):
        w=par[name]
        if integer:
            # Fixed feature clip ±4 or fixed tanh bound ±1. Never calibrate to validation rows.
            q=np.rint(a/scale).clip(-127,127).astype(np.int8)
            assert q.shape[1]*127*127 < 2**31
            acc = q.astype(np.int32) @ w.astype(np.int32)
            assert acc.dtype==np.int32
            return acc.astype(np.float32)*scale*par['s'+name]
        return a @ (w.astype(np.float32)*par['s'+name])
    h=np.tanh(dot(x,np.float32(4/127),'w')+par['b'])
    logits=dot(h,np.float32(1/127),'v')+par['c']
    p=np.exp(logits-logits.max(axis=1,keepdims=True))
    return p/p.sum(axis=1,keepdims=True)


def run(seed, groups, width, tr, dev, budget, control, workloss):
    tag=f'{seed}-{groups}-{width}-{control}'
    theta=init(width,seed)
    n=sum(t.size for t in theta)
    result = dict(seed=seed,works=groups,hidden=width,params=n,control=control)
    for name, epochs, lr in [('pre',12,.006),('adapt',10,.0025)]:
        d = tr[name]
        size=budget[name] if control=='duplicate' else len(d.y)
        result[name]=train(theta,d,dev[name],seed,width,epochs,lr,size,control=='grad8')
    target=dev['adapt']
    p=predict(target,lambda x: forward(theta,x)[0])
    ref=loss(target,p,True)
    last=result['adapt']['history'][-1]
    result['loss']=round(ref['mean'],7)
    result['gap']=round(result['loss'] - last['train_descending'],7)
    workloss[tag]=ref['bywork']
    result['hash']=hashlib.sha256(b''.join(t.tobytes() for t in theta)).hexdigest()
    if groups==247:
        fp=OUT/(tag+'.npz')
        np.savez(fp, *theta)
        with np.load(fp,allow_pickle=False) as f:
            restored=[f[k] for k in f.files]
        np.testing.assert_array_equal(p,predict(target,lambda x:forward(restored,x)[0]))
        fp8=OUT/(tag+'-int8.npz')
        np.savez(fp8, **encode_int8(theta))
        with np.load(fp8,allow_pickle=False) as f:
            packed={k:f[k] for k in f.files}
        result['bytes']=dict(fp32=n*4,w8=sum(v.nbytes for v in packed.values()),
                             file_fp32=fp.stat().st_size,file_w8=fp8.stat().st_size)
        for method,integer in (('w8',False),('w8a8',True)):
            q=predict(target,lambda x:infer_int8(packed,x,integer))
            result[method]=compare(target,p,q,ref)
    print(tag,result['loss'],result['gap'],flush=True)
    return tag,result


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    split=json.loads(SPLIT.read_text())
    training={k for k,v in split.items() if v=='train'}
    development={k for k,v in split.items() if v=='dev'}
    assert not training.intersection(development) and len(training)==247
    inv,identity={},{}
    for stage,file in [('pre','other.jsonl'),('adapt','rows.jsonl')]:
        inv[stage], identity[stage]=inventory(SOURCE/file,training|development)
    dev={key:take(ix,sorted(development)) for key,ix in inv.items()}
    report=dict(sources=identity, split=digest(SPLIT), plan=digest(HERE/'PLAN.md'),
                numpy=np.__version__, dev={k:d.summary for k,d in dev.items()},
                code={p.name:digest(p) for p in (HERE/'run.py',HERE.parent/'cadence/fit.py',
                                                  HERE.parent/'cadence/policy.py')},
                order={}, runs={})
    budget={key:sum(len(ix[w]) for w in training) for key,ix in inv.items()}
    assert budget=={'pre':94470,'adapt':26805}
    bywork={}
    for seed in SEEDS:
        groups=sorted(training,key=lambda w:hashlib.sha256((str(seed)+'/'+w).encode()).digest())
        report['order'][seed]=groups
        for n in FRACTIONS:
            tr={key:take(ix,groups[:n]) for key,ix in inv.items()}
            if 'gradients' not in report:
                report['gradients']=diffcheck(tr['pre'])
            arms=[(w,'base') for w in WIDTHS] + [(20,'duplicate' if n<247 else 'grad8')]
            for width,control in arms:
                tag,result=run(seed,n,width,tr,dev,budget,control,bywork)
                report['runs'][tag]=result
                save(OUT/'progress.json',report)
    decisions={}
    for width in WIDTHS:
        for seed in SEEDS:
            now=f'{seed}-247-{width}-base'
            base=f'{seed}-247-20-base'
            r,b=report['runs'][now],report['runs'][base]
            delta = {k:round(v-bywork[base][k],8) for k,v in bywork[now].items()}
            r['relative_small'] = dict(loss=r['loss']-b['loss'], gap=r['gap']-b['gap'],
                better=sum(x<0 for x in delta.values()),worse=sum(x>0 for x in delta.values()),
                worst=max(delta,key=delta.get),best=min(delta,key=delta.get))
        pair=[report['runs'][f'{seed}-247-{width}-base'] for seed in SEEDS]
        if width!=20:
            decisions[f'width_{width}']=all(r['relative_small']['loss']<0 and
                                           r['relative_small']['gap']<=.03 for r in pair)
        for method in ('w8','w8a8'):
            decisions[method+'_'+str(width)]=all(r[method]['passed'] for r in pair)
    decisions['grad8']=all(report['runs'][f'{s}-247-20-grad8']['loss'] -
                           report['runs'][f'{s}-247-20-base']['loss'] <= .005 for s in SEEDS)
    report['decisions']=decisions
    save(HERE/'results.json',report)
    save(HERE/'work-loss.json',bywork,True)
    print(decisions)


if __name__=='__main__':
    main()
