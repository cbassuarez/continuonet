"""One keyboard proposal, equal double stops, one trial hand per choice."""
from copy import deepcopy
import gzip
import json
from pathlib import Path
from random import Random
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from second_panel import mount, CACHE
ROOT=HERE.parents[1]
STUDY=ROOT/'pretrain/instrument_practice'
OUT=ROOT/'local/instrument_practice/second'
# Four original little bass studies. Vary nominal length independently of speed.
STUDIES=(
    ('even',4,'C',68,'air','C3 F3 E3 A2 D3 G2 C3 A2 F3 D3 G2 C3 E3 A2 D3 G2',1),
    ('triple',3,'G',78,'sarabande','G2 C3 D3 B2 E3 A2 D3 G2 A2 D3 G2 B2 C3 A2 D3 G2',1.5),
    ('compound','6/8','F',94,'gigue','F3 C3 D3 Bb2 C3 F3 G3 C3 A2 D3 G2 C3 D3 G2 C3 F3',1.5),
    ('broad',4,'D',110,'air','D3 G2 A2 D3 F#3 B2 E3 A2 B2 G2 A2 D3 G2 E3 A2 D3',2),
)

def requests():
    for name,meter,key,bpm,style,notes,d in STUDIES:
        width=4 if meter==4 else 3
        line=notes.split()
        n=int(width/d)
        text=' | '.join(' '.join(f'{x}:53*{d}' for x in line[j:j+n]) for j in range(0,len(line),n))
        for seed in range(72190,72210):
            yield name,dict(key=key,text=text,meter=meter,bpm=bpm,style=style,timing='micro',
                       seed=seed,school='diruta',closing='italian',passes=1,tries=4,
                       instrument='viol',florid=1,silent=[])

def compare(api,name,c,source,native):
    sc=api['second_course']
    strings=api['string_player']
    fit=json.loads((STUDY/'second_fit.json').read_text())
    incoming=fit['currentOnly']
    rng=Random(c['seed']+701)
    def score_current(w,x):
        return sum(a*b for a,b in zip(incoming,x))
    def longer(w,x):
        return 1/x[6]
    def random_order(w,x):
        return rng.random()
    def unchanged(w,x):
        return 0.
    def read(ranker):
        stats={}
        order=sc.Plan.swaps
        def observe(plan,item):
            proposals=order(plan,item)
            stats['offers']=len(proposals)
            return proposals
        result=deepcopy(source)
        with patch.object(sc,'rank',ranker),patch.object(sc.Plan,'swaps',observe):
            strings.project(c,result,'viol',{},bow_rhythm=True,interior=api['inside_return'].refine,second=sc.project)
        grips=result['trace']['grips']
        stats.update(cost=sc.cost(grips),delayMs=sum(g['delay_s']*1000 for g in grips),
                     doubles=sum(len(g['shape'])==2 for g in grips),
                     exchanges=[g['second']['pair'] for g in grips if g.get('second',{}).get('action')=='add'],
                     sha=result['sha256'])
        return stats
    stages={'hold':unchanged,'current':score_current,'longer':longer,'random':random_order,'next':sc.rank}
    runs={k:read(r) for k,r in stages.items()}
    assert len({r['doubles'] for r in runs.values()})==1
    assert all(r['cost']<=runs['hold']['cost']+1e-9 and len(r['exchanges'])<=1 for r in runs.values())
    if native is not None:
        assert native['sha256']==runs['next']['sha'] and native['bass']==source['bass']
    return dict(name=name,seed=c['seed'],proposal=source['sha256'],runs=runs)

def main():
    api,pin=mount(False)
    from bow_harmony_test import run
    tests=[]; failures=[]
    for name,c in requests():
        try:
            emitted,source=run(api,c)
        except AssertionError as exc:
            if not exc.args: raise
            failures.append(dict(name=name,seed=c['seed'],error=str(exc)))
            continue
        tests.append(compare(api,name,c,source,emitted))
        if c['seed']==72209:print(name,len(tests),len(failures),flush=True)
    with gzip.open(CACHE/'trial.jsonl.gz') as f:
        catalog=[compare(api,r['name'],r['spec'],r['source'],None) for r in map(json.loads,f)
                 if r['mode'] in ('catalog','forms')]
    def summary(data):
        rows={}
        for k in ('hold','current','longer','random','next'):
            specs=[x['runs'] for x in data]
            rows[k]=dict(offered=sum(bool(r[k]['offers']) for r in specs),
                         accepted=sum(bool(r[k]['exchanges']) for r in specs),
                         gain=sum(r['hold']['cost']-r[k]['cost'] for r in specs),
                         savedMs=sum(r['hold']['delayMs']-r[k]['delayMs'] for r in specs))
        return rows
    info=dict(session=pin['session'],new=summary(tests),catalog=summary(catalog),cases=tests,
              archived=catalog,failures=failures)
    path=OUT/f"motion-{pin['session'][:12]}.json"
    path.write_text(json.dumps(info,indent=1)+'\n')
    print(path,info['new'],info['catalog'],failures[:3])
    assert len(tests)+len(failures)==80 and len(catalog)==56

if __name__=='__main__':
    main()
