"""Evaluate sealed R038 route scores on the frozen observations. No fitting or redrawing."""
from collections import defaultdict
import json
import math
from pathlib import Path
import statistics
import sys
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parent))
from summarize import observations
from study import HERE,LOCAL,digest,checked,encode

METHOD=HERE.parent/'learning'
PINS={
    'controls38.py':'0a9544086eb281ba5f7f9518b9399eceff71955aadf4f4201495261dd4c646b1',
    'controls38.json':'240e6e23a08f118e8dd46718c122930b48aa1333c3b961ae9febe198329f9894',
    'rank38.py':'13c12fc83497367806e9332a25290e57ff526b684321d023e92c3e649f9cd5c6',
    'rank38.json':'0e366456ff98eda9062751280f10394c21feb0d8ce6dd7edc08534db2aaa9a78',
}
HEADS=('original','free','pooled','route','hand_rule','no_fingers','shuffled','float','byte')
OBS='cb394c12595588bad926d89f9aed65bf8bd461766565f8f7c4db4235d445b50a'


def predict():
    for k,h in PINS.items():checked(METHOD/k,h)
    sys.path.insert(0,str(METHOD))
    import controls38,rank38
    tasks,rows,pins=observations()
    assert pins['observations']==OBS
    sites=[]
    for job,row in zip(tasks,rows,strict=True):
        for r in row['slots']:
            if r['clause']=='terminal':continue
            options=[]
            for a in r.get('attempts',()):
                if 'proposal' not in a:continue
                # rank38.features reads only concurrent right-hand assignments and the opening bounds.
                args=({'fingering':{'assignments':row['upper']}},SimpleNamespace(**r['grip']),
                      a['role'],a['sign'],a['proposal'])
                value=controls38.predict(*args)
                for name in ['float','byte']:
                    result=rank38.predict(*args,quantized=name=='byte')
                    assert abs(value[name]-result)<1e-12
                    value[name]=result
                options.append(dict(route=(a['role'],a['sign']),scores=dict(original=0,**value),
                                    ok=int(a.get('adjacent',False)),midi=a.get('midi')))
            sites.append(dict(index=row['index'],slot=r['slot'],clause=r['clause'],shape=row['design'],
                              instrument=row['instrument'],degree=row['degree'],key=row['key'],
                              seed=row['seed'],options=options,
                              exact_C='Ab2:763' in job['cfg']['text']))
    return sites


def outcome(sites,head):
    evidence=[]
    for site in sites:
        opts=sorted(site['options'],key=lambda a:-a['scores'][head])
        hit=next((j for j,a in enumerate(opts) if a['ok']),None)
        evidence.append(dict(index=site['index'],slot=site['slot'],shape=site['shape'],
                             first=opts[0]['route'] if opts else None,
                             first_hit=hit==0,calls=len(opts) if hit is None else hit+1,
                             chosen=None if hit is None else opts[hit]['route'],
                             midi=None if hit is None else opts[hit]['midi']))
    return evidence


def mean(rows):
    return statistics.fmean(rows) if rows else None


def decisions(rows):
    considered=[r for r in rows if r['first'] is not None]
    shape=defaultdict(list)
    for r in considered:shape[r['shape']].append(r['first_hit'])
    return dict(first=sum(r['first_hit'] for r in rows),
                shape_first=mean([mean(v) for v in shape.values()]),
                calls=sum(r['calls'] for r in rows),
                per_written=mean([r['calls'] for r in rows]),
                per_proposed=mean([r['calls'] for r in considered]),
                no_success_calls=sum(r['calls'] for r in rows if r['chosen'] is None))


def losses(sites,head):
    values=defaultdict(list)
    for r in sites:
        for a in r['options']:
            p=min(1-1e-10,max(1e-10,a['scores'][head]))
            y=a['ok']
            values[r['shape']].append([p,y,-math.log(p if y else 1-p),(p-y)**2])
    result={}
    for i,key in enumerate(('predicted','observed','logloss','brier')):
        result[key]=mean([mean([r[i] for r in rows]) for rows in values.values()])
    return result


def summary(sites):
    out={head:outcome(sites,head) for head in HEADS}
    return dict(sites=len(sites),proposed=sum(bool(s['options']) for s in sites),
                success=sum(r['chosen'] is not None for r in out['original']),
                routes=sum(len(s['options']) for s in sites),
                ranking={k:decisions(rows) for k,rows in out.items()},
                losses={k:losses(sites,k) for k in HEADS[2:]},
                first_changed=sum(a['first']!=b['first'] for a,b in zip(out['float'],out['byte'])),
                played_changed=sum(a['chosen']!=b['chosen'] for a,b in zip(out['float'],out['byte'])),
                max_probability_change=max((abs(o['scores']['float']-o['scores']['byte'])
                                     for s in sites for o in s['options']),default=0))


def pairing(sites):
    found=defaultdict(dict)
    for site,result in zip(sites,outcome(sites,'byte'),strict=True):
        if site['exact_C'] and result['chosen'] is not None:
            k=site['instrument'],site['shape'],site['seed'],site['slot']
            found[k][site['degree']]=result
    pairs=[]
    for k,row in found.items():
        if sorted(row)!=['V','v']:continue
        instrument,design,seed,slot=k
        pairs.append(dict(instrument=instrument,design=design,seed=seed,slot=slot,
                          same=row['V']['chosen']==row['v']['chosen'],**row))
    return sorted(pairs,key=lambda p:(not p['same'],p['V']['index'],p['slot']))


def save(path,doc):
    raw=(json.dumps(doc,indent=1,allow_nan=False)+'\n').encode()
    if path.exists():assert path.read_bytes()==raw
    else:path.write_bytes(raw)


def main():
    sites=predict()
    assert len(sites)==192
    overall=summary(sites)
    by_shape={}
    for design in sorted(set(s['shape'] for s in sites)):
        d=summary([s for s in sites if s['shape']==design])
        by_shape[design]=dict(sites=d['sites'],proposed=d['proposed'],success=d['success'],
            order={k:[r['first'],r['calls']] for k,r in d['ranking'].items() if k in ('original','free','float','byte')})
    pairs=pairing(sites)
    save(LOCAL/'predictions.json',dict(sites=sites,decisions=outcome(sites,'byte'),pairs=pairs))
    pins=dict(PINS,observations=OBS,evaluation=digest(Path(__file__).read_bytes()),
              predictions=digest((LOCAL/'predictions.json').read_bytes()))
    save(HERE/'ranking.json',dict(pins=pins,overall=overall,by_shape=by_shape,
         first_pair={name:next((r for r in pairs if r['instrument']==name),None)
                     for name in ('harpsichord','organ')}))
    print(overall['ranking'])


if __name__=='__main__':
    main()
