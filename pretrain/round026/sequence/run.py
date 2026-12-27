"""Evaluate the activity correction on complete streams and identified returns."""
from pathlib import Path
from statistics import median
from time import perf_counter
import json,sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from stream26 import matrices,old,ROOT
from gradient import step,train,checks,compress,expand,logistic,SEED

OUT=ROOT/'local/round026/sequence'


def timing(p,x):
    # Time one stream, including reset masks and the summary logit, without disk reads.
    one={k:x[k][:,:1] for k in ('x','w','y','valid','b')}
    run=lambda:step(p,one,learn=False)[1]
    run()
    times=[]
    for _ in range(21):
        start=perf_counter()
        run()
        times.append((perf_counter()-start)*1.e6/len(one['x']))
    return median(times)


def fields(rows,p):
    mask=np.array([r['matched'] for r in rows])
    matched=[r for r in rows if r['matched']]
    people=sorted({r['player'] for r in rows})
    by={}
    for person in people:
        indices=[i for i,r in enumerate(rows) if r['player']==person]
        by[person]=old.measure([rows[i] for i in indices],p[indices])['loss']
    return dict(all=old.measure(rows,p),matched=old.measure(matched,p[mask]),players=by)


def save(tag,p,bits=64):
    payload={}
    for name,a in p.items():
        if bits==64:
            payload[name]=a
        else:
            q,s=compress(a,bits)
            payload[name]=q
            payload[name+'_scale']=np.array(s)
    path=OUT/(tag+'.npz')
    np.savez(path,**payload)
    with np.load(path,allow_pickle=False) as archive:
        stored=sum(v.nbytes for v in archive.values())
        installed={k:(archive[k] if bits==64 else expand(archive[k],archive[k+'_scale'],bits,a.shape))
                   for k,a in p.items()}
    meta=dict(bits=bits,weights=sum(a.size for a in p.values()),stored=stored,
              expanded=sum(a.nbytes for a in installed.values()),container=path.stat().st_size)
    return installed,meta


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    baseline,panels=matrices()
    results=dict(derivatives=checks(),summary={k:v.tolist() for k,v in baseline.items()},
        observations={k:v['info'] for k,v in panels.items()},models={},scores={})
    models=results['models']
    tests=results['scores']
    predictors={}
    for width,mode,span,tag in [(4,'full',0,'small'),(16,'full',0,'full'),(64,'full',0,'large'),
            (16,'full',8,'detach8'),(16,'full',16,'detach16'),(16,'mixed',0,'mixed'),(16,'back8',0,'back8')]:
        p,fit=train(panels,width,mode,span)
        predictors[tag],info=save(tag,p)
        models[tag]=dict(fit,**info)
        print(tag,fit['step'],fit['curve'][fit['step']//5],flush=True)
    for bits in (8,4):
        tag='packed'+str(bits)
        predictors[tag],models[tag]=save(tag,predictors['full'],bits)
    for name,p in predictors.items():
        models[name]['us_per_step']=timing(p,panels['test'])
    for split,x in panels.items():
        rows=x['rows']
        raw=dict(x['scores'])
        for tag,p in predictors.items():
            raw[tag]=step(p,x,learn=False)[1][x['idx']]
        raw['reset4']=step(predictors['full'],x,learn=False,reset=4)[1][x['idx']]
        probs={k:logistic(v) for k,v in raw.items()}
        draw=np.random.default_rng(SEED).random(len(rows))
        report=tests[split]={}
        ref=probs['full']
        for tag,p in probs.items():
            info=fields(rows,p)
            info.update(modal=int(np.sum((ref>=.5)!=(p>=.5))),selected=int(np.sum((ref>draw)!=(p>draw))),
                        maximum=float(np.max(abs(p-ref))))
            report[tag]=info
        print(split,{k:round(float(v['all']['loss']),6) for k,v in report.items()},flush=True)
    gates=results['gates']={}
    for split in ('dev','test'):
        challenger=tests[split]['full']
        base=tests[split]['summary']
        wins=sum(v<base['players'][p] for p,v in challenger['players'].items())
        gates[split]=dict(all=challenger['all']['loss']<base['all']['loss'],
            matched=challenger['matched']['loss']<base['matched']['loss'],
            majority=wins>len(challenger['players'])/2)
    gates['test']['reset']=tests['test']['full']['all']['loss']<tests['test']['reset4']['all']['loss']
    results['passed']=all(all(v.values()) for v in gates.values())
    print(gates)
    old.save(HERE/'results.json',results)


if __name__=='__main__':
    main()
