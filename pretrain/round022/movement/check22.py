"""Reconcile the frozen R022 fit, inference, and untouched trial player. No training."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import fit22 as f
from fit22 import HERE, ROOT, WEIGHTS, digest, m, np


def identities():
    fit = json.loads((HERE/'fit.json').read_text())
    results = json.loads((HERE/'results.json').read_text())
    assert digest(HERE/'fit.json') == results['fit_sha256']
    assert digest(HERE/'fit22.py') == fit['training_code']
    assert digest(HERE/'PLAN.md') == fit['plan']
    for file, value in fit['source']['train']['dependencies'].items():
        assert digest(ROOT/file) == value
    for arm, model in fit['models'].items():
        for name, file in model['files'].items():
            assert digest(WEIGHTS/name) == file['sha256']
        for key, q in np.load(WEIGHTS/(arm+'.int8.npz')).items():
            if key in ('W','b','decay','E','V'):
                assert q.dtype == np.int8 and abs(q).max() == 127
    return results


def boundary_checks():
    # Strictly half-open keys. Exactly five semitones counts as distant.
    score = [dict(b=48,d=2,pcs=[0,4,7],accent=True,connected=True)]*2
    assert m.posture(48,0,[(66,100_000,120_000),(65,120_000,121_000)]) == (65,)
    assert m.posture(48,0,[(66,0,130_000),(66,120_000,121_000)]) == ()
    for gap, after, expected in [(0,(60,64,67),'near'), (0,(65,72),'thin'),
                                  (44_999,(65,69,72),'full'), (45_000,(65,69,72),'breath'),
                                  (250_000,(65,72),'breath'), (250_001,(65,72),None)]:
        notes = [(k,0,1_000_000-gap) for k in (60,64,67)] + [(k,1_000_000,2_000_000) for k in after]
        actual,why=m.observe(*score,0,1_000_000,notes)
        if expected is None:
            assert why == 'rest'
        else:
            assert actual['choice'] == expected and actual['gap_ms'] == gap/1000.
    # A new attack over a finger still down cannot signify a complete breath.
    held = [(60,0,800_000),(64,0,1_500_000),(76,1_000_000,1_300_000)]
    actual,_ = m.observe(*score,0,1_000_000,held)
    assert actual['gap_ms'] == 0. and actual['choice'] == 'thin'


def backward(train):
    tiny = {k:train[k][:4,:16].copy() for k in ('x','y','w','older')}
    tiny['w'] /= tiny['w'].sum()
    weights = f.initialize(tiny['x'].shape[-1], f.prior(train), True)
    plain, g = f.loss_grad(weights,tiny,.003)
    blocks = []
    original = f.pack
    def capture(values):
        q, scale = f.quantize(values)
        rounded = original(values)
        assert q.dtype == np.int8 and np.array_equal(q*scale,rounded)
        blocks.append(values.shape)
        return rounded
    try:
        f.pack = capture
        observed, g8 = f.loss_grad(weights,tiny,.003,True)
    finally:
        f.pack = original
    assert observed == plain
    assert len(blocks) == 1+16+len(g)
    assert all(x == (4,f.WIDTH) for x in blocks[1:17])
    relative = {k:float(np.linalg.norm(g[k]-g8[k])/np.linalg.norm(g[k])) for k in g}
    assert all(0 < v < .10 for v in relative.values())
    return dict(blocks=len(blocks), relative_gradient_change=relative)


def verify_datasets(results):
    ds = {k:f.dataset(k) for k in f.SPLIT}
    assert not (set(ds['train']['work']) & (set(ds['dev']['work']) | set(ds['test']['work'])))
    report = {'backward':backward(f.transform(ds['train'], *f.normalization(ds['train'])))}
    for split,d in ds.items():
        largest = 0.
        for name in m.ARMS:
            for quantized in (False,True):
                w = m.load(name,quantized)
                data = f.transform(d,w['mean'],w['scale'])
                p = f.probabilities(w,data)[0]
                actual = np.sum(f.nll(p,d['y'])*d['w'])
                key = name+('_int8' if quantized else '')
                assert abs(actual-results[split][key]['nll']) < 1e-10
                # First take of each musician, every step, across all model arms and precisions.
                for i in np.unique(d['player'],return_index=True)[1]:
                    state = 0.
                    for j in range(len(p[i])):
                        probs, state = m.forward(w,d['x'][i,j],d['older'][i,j],state)
                        largest = max(largest,float(abs(p[i,j]-list(probs.values())).max()))
        assert largest < 1e-10
        recent,current = results[split]['recent'],results[split]['current']
        report[split] = dict(joins=int((d['w']>0).sum()), max_replay_error=largest,
                             improved_players=sum(loss < current['by_player'][k]
                                                  for k,loss in recent['by_player'].items()))
    return report


def playback(player):
    """Observe a fresh R021 performance without importing any training source."""
    script = r'''
import json, os, pathlib, sys
sys.path[:0] = [os.getcwd(),sys.argv[1]]
import reader, record, movement22 as m
out = {}
for name, key, text, passes in [('short','Cm','C3*2 F2:6*2 | Ab2:763*2 G2:85n3*2',1),
                                ('ground','C','C3*4 | F3*4 | G3*4 | C3*4',4)]:
    p=reader.continuo(text,key=key,meter=4,bpm=76,passes=passes,seed=71102,placement='free',
                      timing='micro',closing='key',instrument='harpsichord')
    before=reader.verified06(p)
    sec=record.clock(p)[1]
    reference=[]
    for bass, at, *_ in p['bass']:
        cut = round(sec(at)*1e6)+120000
        keys=sorted(n['m'] for n in p['actions'] if n['hand']=='R' and not n['bass'] and
                    n['m']>bass and round(sec(n['on'])*1e6)<=cut<round(sec(n['end'])*1e6))
        reference.append(tuple(keys))
    count = 0
    for model, quantized in [('recent',False),('current',True),('long',False),('back8',True)]:
        rows=m.trace(p,model,quantized)
        assert rows and rows==m.trace(p,model,quantized)
        for row in rows:
            i=row['i']
            assert (row['before'],row['after']) == tuple(reference[i-1:i+1])
            assert m.predict(p,i,model,quantized) == row['probs']
            # Hide every later attack, every actual target timing, and all later release lengths.
            cut = round(sec(p['bass'][i-1][1])*1e6)+120000
            clamp = p['bass'][i-1][1]+.125e6/p['trajectory'][i-1]['mpb']
            prefix = dict(p, trajectory=p['trajectory'][:i],
                          actions=[dict(n,end=min(n['end'],clamp)) for n in p['actions']
                                   if round(sec(n['on'])*1e6)<=cut])
            assert m.predict(prefix,i,model,quantized) == row['probs']
            count+=1
    info = dict(sha256=p['mr06']['sha256'],supported=len(rows), joins=len(p['bass'])-1,
                prefix_checks=count, keys=len(p['actions']))
    if passes > 1:
        # Hide only the completed first transition, preserving every later score, time and action.
        effects={}
        for model in ('recent','long'):
            original = m.trace(p,model,False)
            altered = m.trace(p,model,False,mask=(1,))
            assert [r['choice'] for r in original]==[r['choice'] for r in altered]
            effects[model]={r['i']:max(abs(q['probs'][k]-r['probs'][k]) for k in m.CLASSES)
                            for r,q in zip(original,altered)}
        assert not any(effects['recent'].values())
        assert min(i for i,v in effects['long'].items() if v) == 4
        assert effects['long'][10] > 1.e-7
        info['older_counterfactual'] = effects
    assert before==reader.verified06(p)
    out[name]=info
print(json.dumps(out))
'''
    with tempfile.TemporaryDirectory() as temp:
        bundle = Path(temp)
        shutil.copyfile(HERE/'movement22.py',bundle/'movement22.py')
        shutil.copytree(WEIGHTS,bundle/'weights')
        # The worker gets a copy of the inference bundle and the R021 runtime only.
        path = bundle/'player'
        shutil.copytree(player,path,ignore=shutil.ignore_patterns('.*','__pycache__'))
        result = subprocess.run([sys.executable,'-IB','-c',script,str(path)],cwd=bundle,
                                stdout=subprocess.PIPE,text=True,check=True,timeout=60)
        return json.loads(result.stdout)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',action='store_true')
    parser.add_argument('--trial',type=Path)
    parser.add_argument('--output',type=Path)
    args = parser.parse_args()
    r=identities()
    boundary_checks()
    report = {'frozen_artifacts':True,'boundary_checks':True}
    if args.data:
        report['data']=verify_datasets(r)
    if args.trial:
        report['playback']=playback(args.trial)
    if args.output:
        f.write(args.output,report)
    print(json.dumps(report,indent=2))
