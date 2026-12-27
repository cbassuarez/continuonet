"""Verify the compact development report and optionally replay local packed arrays."""
import argparse
import hashlib
import json

import numpy as np

from run import HERE, OUT, SPLIT, SEEDS, SOURCE, WIDTHS, digest, inventory, take


def integer_reference(x, packed, quantized):
    """Use wide integer accumulators to check the int32 implementation."""
    def project(q, scale, key):
        factors = packed['s'+key].astype(float)
        w = packed[key].astype(np.int64)
        if quantized:
            values = np.clip(np.rint(q/scale),-127,127).astype(np.int64)
            return (values@w)*factors*scale
        return q@(w*factors)
    h = np.tanh(project(x, np.float32(4/127), 'w')+packed['b'])
    # Match the training implementation's float32 nonlinearity before rounding hidden units.
    if quantized:
        h32 = np.tanh((np.rint(x/np.float32(4/127)).astype(np.int64) @
                       packed['w'].astype(np.int64)).astype(np.float32)*
                      np.float32(4/127)*packed['sw']+packed['b'])
        np.testing.assert_allclose(h,h32,atol=2e-6)
        h = h32
    return project(h,np.float32(1/127),'v')+packed['c']


def probs(logits):
    p = np.exp(logits-logits.max(axis=1,keepdims=True))
    return p/p.sum(axis=1,keepdims=True)


def replay(report):
    split=json.loads(SPLIT.read_text())
    ids={k for k,v in split.items() if v=='dev'}
    rows,_=inventory(SOURCE/'rows.jsonl',ids)
    ds=take(rows,sorted(ids))
    x,y,by=ds.x[ds.down],ds.y[ds.down],ds.ids[ds.down]
    weight=1/np.bincount(by)[by]/len(set(by))
    def loss(p):
        return -np.log(p[np.arange(len(p)),y])@weight
    for tag,r in report['runs'].items():
        if r['works']!=247:
            continue
        with np.load(OUT/(tag+'.npz'),allow_pickle=False) as fp:
            w,b,v,c=t=[fp[k] for k in fp.files]
        assert hashlib.sha256(b''.join(a.tobytes() for a in t)).hexdigest()==r['hash']
        with np.load(OUT/(tag+'-int8.npz'),allow_pickle=False) as q:
            packed={k:q[k] for k in q.files}
        assert packed['w'].dtype==packed['v'].dtype==np.int8
        baseline=probs(np.tanh(x@w+b)@v+c)
        assert abs(loss(baseline)-r['loss'])<2e-6
        for method in ('w8','w8a8'):
            out=np.vstack([probs(integer_reference(x[j:j+128],packed,method=='w8a8'))
                           for j in range(0,len(x),128)])
            assert int(sum(out.argmax(1)!=baseline.argmax(1)))==r[method]['disagreements']
            assert abs(loss(out)-loss(baseline)-r[method]['delta'])<2e-6
            assert abs(np.abs(out-baseline).mean()-r[method]['mean_abs'])<2e-6
        print('Replayed',tag)


def main():
    opts=argparse.ArgumentParser()
    opts.add_argument('--replay',action='store_true')
    args=opts.parse_args()
    report=json.loads((HERE/'results.json').read_text())
    work=json.loads((HERE/'work-loss.json').read_text())
    split=json.loads(SPLIT.read_text())
    assert report['plan']==digest(HERE/'PLAN.md')
    assert report['split']==digest(SPLIT)
    for name,h in report['code'].items():
        assert h==digest((HERE if name=='run.py' else HERE.parent/'cadence')/name)
    assert len(report['runs'])==len(work)==24
    for tag,r in report['runs'].items():
        seed=str(r['seed'])
        assert set(report['order'][seed])=={k for k,v in split.items() if v=='train'}
        assert all(split[k]=='dev' for k in work[tag])
        assert abs(sum(work[tag].values())/len(work[tag])-r['loss'])<1e-6
        assert r['params']==r['hidden']*46+3
        for stage,last in [('pre',12),('adapt',10)]:
            assert [x['epoch'] for x in r[stage]['history']]==[1,3,6,last]
            if r['control']=='duplicate':
                full=report['runs'][seed+'-247-20-base'][stage]
                assert r[stage]['windows_per_epoch']==full['n']
                assert r[stage]['history'][-1]['steps']==full['history'][-1]['steps']
        if r['works']==247:
            for method in ('w8','w8a8'):
                s=r[method]
                assert s['passed']==(s['delta']<=.005 and s['mean_abs']<=.005 and
                                     s['disagreements']<=s['n']*.01)
    print('Verified all 24 fits, work splits and duplicate budgets.')
    if args.replay:
        replay(report)


if __name__=='__main__':
    main()
