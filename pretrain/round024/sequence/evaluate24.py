"""Replay one set of verified physical offers under changed movement probabilities."""
from collections import Counter
from hashlib import sha256
import argparse
import json
from pathlib import Path
import os
import sys
from time import perf_counter_ns
from unittest.mock import patch
import numpy as np
from train24 import HERE, OUT, ROOT, load, old, m


def predict(params,sample):
    x=old.transform(sample,params['mean'],params['scale'])
    return old.probabilities(params,x)[0]


def score(data,p,reference,local):
    w=data['w']
    y=data['y']
    loss=old.nll(p,y)
    truth=np.eye(4)[y]
    modal=p.argmax(-1)
    peak=p.max(axis=-1)
    ece=0.
    for i in range(10):
        ix=(np.minimum((10*peak).astype(int),9)==i)
        ece+=abs((w[ix]*(peak[ix]-(modal[ix]==y[ix]))).sum())
    per={}
    for who in np.unique(data['player']):
        subset=data['player']==who
        per[str(who)]=float(np.sum(w[subset]*(loss[subset]-local[subset]))/w[subset].sum())
    return dict(nll=float((w*loss).sum()),brier=float((w[...,None]*(truth-p)**2).sum()),
                ece=float(ece),by_player=per,
                changed=int(((w>0)&(modal!=reference.argmax(axis=-1))).sum()),
                breath=float((w*p[:,:,2]).sum()))


def bench(model,data):
    chain=list(zip(data['x'][0],data['older'][0]))
    observed=[]
    for k in range(11):
        h=0.
        start=perf_counter_ns()
        for x,older in chain:
            _,h=m.forward(model,x,older,h)
        observed.append((perf_counter_ns()-start)/len(chain)/1e3)
    return round(float(np.median(observed[2:])),2)


def read():
    report=json.loads((HERE/'fit.json').read_bytes())
    variants={'recent':m.load('recent',False)}
    for tag,row in report['models'].items():
        path=HERE/(tag+'.npz')
        assert old.digest(path)==row['sha']
        variants[tag]=load(path)[0]
    return variants


def measure(variants):
    scores={}
    for split in ('dev','test'):
        data=old.dataset(split)
        values={k:predict(v,data) for k,v in variants.items()}
        losses=old.nll(values['recent'],data['y'])
        r={k:score(data,v,values['full'],losses) for k,v in values.items()}
        for name,v in variants.items():
            r[name]['time_per_step_us']=bench(v,data)
            r[name]['resident_bytes']=sum(a.nbytes for a in v.values())
        print(split,{k:round(x['nll'],6) for k,x in r.items()},flush=True)
        scores[split]=r
    for name in ('full_4','full_8','mixed_32','aware_8','back8'):
        for panel in scores.values():
            panel[name]['loss_gate']=bool(panel[name]['nll']-panel['full']['nll']<=.001)
    return scores


def distribution(params,performance,event):
    h=0.
    for j,x,older,_,_ in m.from_player(performance,stop_before=event):
        scores,h=m.forward(params,x,older,h)
        if j==event:
            return scores
    return None


def physical(player,variants):
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader
    import r022.runtime as runtime
    rows=[]
    for seed in range(24031,24043):
        for instrument in ('harpsichord','organ'):
            for amount in (1,0):
                cfg=dict(text='C3*4 | F3*4 | G3*4 | C3*4 | D3*4 | F2*4 | G2*4 | C3*4',
                         meter=4,key='C',seed=seed,bpm=80,timing='micro',instrument=instrument,
                         closing='key',florid=amount,school='continuo',study=dict(mode='choose',event=4))
                row=dict(seed=seed,instrument=instrument,florid=amount)
                rows.append(row)
                try:
                    p=reader.round024(**cfg)
                except reader.NoReading as error:
                    row['rejected']=str(error)[:140]
                    continue
                detail=p['round024']['details']
                reference=sha256(reader.verified24(p)).hexdigest()
                row.update(reference=reference,selected=detail['selected'])
                if len(detail.get('conditional',{}))<2:
                    row['fixed']=True
                    continue
                base=reader.chains(**dict(cfg,study=dict(mode='near',event=4)))
                candidates=list(detail['conditional'])
                row['offers']=candidates
                row['variants']={}
                for name,params in variants.items():
                    probs=distribution(params,base,4)
                    if name=='recent':
                        assert max(abs(prob-detail['probabilities'][k]) for k,prob in probs.items())<1e-10
                    mass=np.array([probs[x] for x in candidates])
                    choice=np.random.default_rng([seed,4,2201]).choice(len(candidates),p=mass/mass.sum())
                    label=candidates[choice]
                    before=detail['actual']['choice']
                    record=dict(choice=label,changed=label!=before)
                    row['variants'][name]=record
                    if label==before:
                        continue
                    def supply(source,event,**kw):
                        assert event==4
                        return distribution(params,source,event)
                    with patch.object(runtime.move,'predict',supply):
                        q=reader.chains(**cfg)
                    assert q['round024']['details']['actual']['choice']==label
                    assert q['bass']==p['bass'] and q['registration']==p['registration']
                    doc=reader.performance(q)
                    assert not doc['summary']['physical']['unresolved_exact']
                    record.update(midi=sha256(reader.verified24(q)).hexdigest(),
                                  fingers=p['fingering']['assignments']!=q['fingering']['assignments'],
                                  protected=p['cadential']!=q['cadential'] or p['mr09']!=q['mr09'])
                    assert record['midi']!=reference
        print('seed',seed,flush=True)
    old.write(OUT/'physical.json',rows)
    live=[r for r in rows if 'variants' in r]
    return dict(player=player.name,requests=len(rows),unavailable=sum('fixed' in r for r in rows),
        declined=sum('rejected' in r for r in rows),multiple=len(live),
        changed={k:sum(r['variants'][k]['changed'] for r in live) for k in variants},
        protected=[r for r in live if any(v.get('protected') for v in r['variants'].values())],
        offers_sha=old.digest(OUT/'physical.json'))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('player',type=Path)
    args=cli.parse_args()
    variants=read()
    metrics=measure(variants)
    old.write(HERE/'metrics.json',metrics)
    results=physical(args.player.resolve(),variants)
    old.write(HERE/'physical.json',results)
    print(results)
