"""Signed weight grids, deterministic straight-through training, actual byte round trips."""
from pathlib import Path
from hashlib import sha256
import json,sys,resource
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'round026/sequence'))
import run
import gradient as g
from run import old
OUT=run.ROOT/'local/round027/precision'
SHAPES={k:v.shape for k,v in g.initialize(16).items()}
SETTINGS=('8','4','U4')


def width(grid,k):
    return 4 if grid=='4' or grid=='U4' and k=='U' else 8


def dump(net,grid):
    raw=[]
    for k,shape in SHAPES.items():
        assert net[k].shape==shape
        q,s=g.compress(net[k],width(grid,k))
        raw.extend([np.float64(s).astype('<f8').tobytes(),q.tobytes()])
    return b''.join(raw)


def load(raw,grid):
    i=0
    net={}
    for k,shape in SHAPES.items():
        scale=np.frombuffer(raw,'<f8',1,i)[0]
        assert scale>0 and np.isfinite(scale)
        i+=8
        bits=width(grid,k)
        count=int(np.prod(shape)*bits//8)
        q=np.frombuffer(raw,'i1' if bits==8 else 'u1',count,i)
        net[k]=g.expand(q.reshape(shape) if bits==8 else q,scale,bits,shape)
        i+=count
    assert i==len(raw)
    return net


def train(panels,grid,mode):
    p=g.initialize(16)
    m={k:np.zeros_like(a) for k,a in p.items()}
    v={k:np.zeros_like(a) for k,a in p.items()}
    best=(float('inf'),None,None)
    curve=[]
    for i in range(101):
        raw=dump(p,grid)
        discrete=load(raw,grid)
        if i%5==0:
            dev=g.step(discrete,panels['dev'],learn=False)[0]
            curve.append([i,g.step(discrete,panels['train'],learn=False)[0],dev])
            if dev<best[0]:
                best=dev,i,raw
        if i==100:
            break
        # Apply the gradient at the rounded parameters to the floating master.
        _,grad,_=g.step(discrete,panels['train'],mode=mode)
        for k,d in grad.items():
            m[k]=.9*m[k]+.1*d
            v[k]=.999*v[k]+.001*d*d
            p[k]-=.02*(m[k]/(1-.9**(i+1)))/(np.sqrt(v[k]/(1-.999**(i+1)))+1e-8)
    return best[2],dict(step=best[1],curve=curve,mode=mode)


def reference():
    with np.load(run.OUT/'full.npz') as f:
        return {k:f[k] for k in SHAPES}


def models(report):
    out={'full':reference()}
    for name,row in report['models'].items():
        if name=='full':
            continue
        raw=(OUT/name).read_bytes()
        assert sha256(raw).hexdigest()==row['sha256']
        out[name]=load(raw,row['grid'])
    return out


def main():
    OUT.mkdir(exist_ok=True,parents=True)
    params,panels=run.matrices()
    old_report=json.loads((run.HERE/'results.json').read_bytes())
    assert {k:p['info'] for k,p in panels.items()}==old_report['observations']
    ref=reference()
    trained,fit=g.train(panels,16,'full',0)
    for k in ref:
        np.testing.assert_allclose(trained[k],ref[k],atol=1e-11,rtol=1e-11)
    rows={'full':dict(bytes=sum(a.nbytes for a in ref.values()),step=fit['step'])}
    report=dict(seed=g.SEED,observations=old_report['observations'],models=rows,scores={})
    for grid in SETTINGS:
        for method in ['post','aware']+(['back'] if grid=='8' else []):
            name=method+grid
            if method=='post':
                raw,meta=dump(ref,grid),dict(step=fit['step'])
            else:
                raw,meta=train(panels,grid,'back8' if method=='back' else 'full')
            rows[name]=dict(grid=grid,sha256=sha256(raw).hexdigest(),bytes=len(raw),**meta)
            (OUT/name).write_bytes(raw)
            print(name,meta['step'],len(raw),flush=True)
    nets=models(report)
    for name,net in nets.items():
        rows[name].update(expanded=sum(a.nbytes for a in net.values()),us_per_step=run.timing(net,panels['test']))
    for split,panel in panels.items():
        data=report['scores'][split]={}
        rng=np.random.default_rng(g.SEED).random(len(panel['rows']))
        for name,net in nets.items():
            pred=g.logistic(g.step(net,panel,learn=False)[1][panel['idx']])
            if name=='full':
                reference_pred=pred
            summary=data[name]=run.fields(panel['rows'],pred)
            summary.update(modal=int(np.sum((reference_pred>=.5)!=(pred>=.5))),
                selected=int(np.sum((reference_pred>rng)!=(pred>rng))),
                maximum=float(np.max(abs(pred-reference_pred))))
        for name,tag in [('full','full'),('post8','packed8'),('post4','packed4')]:
            assert abs(data[name]['all']['loss']-old_report['scores'][split][tag]['all']['loss'])<1e-10
        print(split,{k:[round(v['all']['loss'],5),v['selected']] for k,v in data.items()})
    report['peak_process_mib']=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(1048576 if sys.platform=='darwin' else 1024),2)
    old.save(HERE/'results.json',report)


if __name__=='__main__':
    main()
