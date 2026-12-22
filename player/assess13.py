"""Matched whole performances. Read back keys before counting passages."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import os,json
import numpy as np
import play,assess10,assess12,ear12,ear13,voice13

PROMPTS=assess10.PROMPTS
FIRST=210039
N=15
MODES={'inflected':{},'division':{},'no_scalar':dict(scalar=False),'old_shapes':dict(variety=False),
       'no_revival':dict(revival=False),'no_feather':dict(feather=False),'no_macro':dict(macro=False),'zero':dict(tune=np.zeros(len(voice13.AXES)))}
def render(c,k):
    return play.perform(**c,right='division' if k=='division' else 'inflected',rh_options=MODES[k])

def audit(p):
    raw=assess10.encode(p)
    test=assess10.validate(raw,p)
    assert not test['cadential_gaps']
    test.update(ear12.analyze(raw)['summary'])
    test.update(ear13.analyze(raw)['summary'])
    observed=[r for r in p['voicelines'] if r.get('steps')]
    test.update(gestures=len(observed),feathered=sum('feather'in r.get('timing',{})for r in observed))
    return dict(test)

def one(args):
    name,seed=args
    cfg=dict(PROMPTS[name],seed=seed)
    runs={};examples={}
    for mode in MODES:
        try:
            p=render(cfg,mode)
            runs[mode]=audit(p)
            if mode=='inflected':
                norm=p
                examples=Counter(r['inflection']for r in p['voicelines'] if 'inflection'in r)
            assert norm['bass']==p['bass']
        except Exception as err:
            raise RuntimeError((name,seed,mode,str(err)[:250])) from err
    probes={}
    # One preselected eligible gesture per performance per probe. A local
    # treatment cannot affect even a single preceding key-on or key-off.
    for k,option in enumerate(['block_scale','level','forget_speed','omit_cell']):
        def eligible(row):
            f=row.get('timing',{}).get('feather')
            if option=='block_scale':
                return row.get('type')=='diminution' and row['scalar_span']>=4
            if option=='omit_cell':return 'retrieved' in row
            if not f:return False
            return len(f['applied'])>=3 if option=='level' else f['previous'] is not None
        opts=[i for i,r in enumerate(norm['voicelines']) if eligible(r)]
        if not opts:continue
        i=int(np.random.default_rng([seed,998,k]).choice(opts))
        mask=i
        if option=='omit_cell':
            ref=norm['voicelines'][i]['retrieved'];mask=(i,ref['slot'],ref['rank'])
        q=play.perform(**cfg,rh_options={option:[mask]})
        audit(q)
        ctrl=assess12.ctrl(norm,q,i)
        a,b=[x['voicelines'][i] for x in (norm,q)]
        ctrl['same_motion']=a.get('keys')==b.get('keys') and a.get('rank')==b.get('rank')
        ctrl['step_at_end']=a['action']=='bind'
        probes[option]=ctrl
    return dict(name=name,seed=seed,runs=runs,probes=probes,labels=examples)

def main():
    cases=[(key,seed)for seed in range(FIRST,FIRST+N) for key in PROMPTS]
    records=[]
    with ProcessPoolExecutor(max_workers=int(os.environ.get('WORKERS','4'))) as pool:
        for rec in pool.map(one,cases):
            records.append(rec)
            if len(records)%12==0:print(len(records),flush=True)
    totals={};labels=Counter();contrasts={};probe={}
    for row in records:labels.update(row['labels'])
    for mode in MODES:
        v=Counter()
        for row in records:v.update(row['runs'][mode])
        totals[mode]=v
        print(mode,[v['ear_'+k]for k in ['right','scales','scale_long','scale_land','scale_bound','turns','alternations','suffixes','trajectories','arch']],flush=True)
    for option in ['block_scale','level','forget_speed','omit_cell']:
        subset=[r['probes'][option] for r in records if option in r['probes']]
        probe[option]=dict(n=len(subset),changed=sum(x['changed']for x in subset),timing=sum(x['rhythm']for x in subset),
           pitch_stable=sum(x['same_pitch_order'] and x['rhythm'] for x in subset),
           count_change=sum(x['count']for x in subset),same_motion=sum(x['same_motion']for x in subset))
    ids=np.random.default_rng(76580).integers(N,size=(5000,N))
    for key in ['ear_'+k for k in ('scales','scale_land','scale_inner','scale_bound','scale_long','scale_cross',
          'upper_bites','lower_bites','turns','alternations','suffixes','trajectories')]+['rhythm_replies','rhythm_returns']:
        rates={};draws={}
        for mode in MODES:
            def stats(name):return np.array([r['runs'][mode][name]for r in records]).reshape(N,-1).sum(1)
            u,d=stats(key),stats('ear_right')
            rates[mode]=float(1000*u.sum()/d.sum())
            draws[mode]=1000*u[ids].sum(1)/d[ids].sum(1)
        contrasts[key]=dict(rates=rates,intervals={k:np.quantile(draws['inflected']-v,[.025,.975]).tolist() for k,v in draws.items() if k!='inflected'})
    print(probe,flush=True)
    result=dict(first=FIRST,N=N,prompts=PROMPTS,totals=totals,labels=labels,controls=probe,
        per_1000_right_attacks=contrasts,methods=ear13.METHOD,records=records)
    Path('results/assess13.json').write_text(json.dumps(result,indent=1,allow_nan=False))
if __name__=='__main__':main()
