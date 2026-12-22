"""Matched rollouts. Evaluate the key stream before reading player traces."""
import json,hashlib,sys
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import play,assess10,assess15,ear20,sound19,panel19,figures

def prompts():
    d={k[4:]:v for k,v in json.load(open('inputs/regression19.json')).items()}
    d.update(sixths=panel19.exercise(),short=dict(key='Dm',text='53 6 53 54 5#3 53',bass='D3 F3 G3 A2 A2 D3',bpm=58,seed=1110),
             minor=dict(key='Am',text='A3:53*3 | G3:6 F3:6 E3:6 | D3:6 E3:6 F3:6 | E3:#3*3',passes=6,finish='A2:53*3',bpm=94,seed=29771))
    return d
def configs(name,c,mode):
    opts=dict(c.get('rh_options',{}))
    if mode=='v19':return dict(c,right='continuo')
    if mode=='static':opts.update(context20='static',clock20='static')
    if mode=='recent':opts.update(context20='recent',clock20='recent')
    if mode=='clock':opts.update(context20='off')
    return dict(c,rh_options=opts)
def evaluate(job):
    name,c,mode=job;cfg=configs(name,c,mode)
    z=dict(name=name,seed=c['seed'],mode=mode)
    try:
        p=play.perform(**cfg)
        data=assess10.encode(p)
        n=(len(p['bass'])-bool(c.get('finish')))//c.get('passes',1) if c.get('passes',1)>1 else None
        report=ear20.analyze(data,n)
        stats=assess15.audit(p,p['right'])['stats']
        checks={k:stats[k]for k in ('assignments','hard','weak','missing','cadential_gaps','hammer_pairs','under_145ms','reset_under_48ms','no_fingering','midi_fifths')}
        if name=='sixths':
            ns,tm,q=sound19.keyaudit.decode(data);z['alerts']=sound19.inspect(ns,q)['alerts']
        v=p['voicelines'];y=Counter(r.get('family')for r in v if r.get('fork'))
        obs=[r['heard20']for r in v if r.get('heard20')]
        z.update(midi=hashlib.sha256(data).hexdigest(),measured=report['summary'],audit=checks,diagnostic=dict(practice=dict(y),
            witnessed=sum(len(r['beats']) for r in obs),choice_opportunities=sum('entry_probs'in r for r in v),
            exits=dict(Counter(r['fork']['chosen']for r in v if 'fork'in r)),
            decisions=sum(len(r.get('continuation20',[]))for r in v)),examples=[e for e in report['examples'] if e.get('floor_plateau')or e.get('five_isolated')])
    except Exception as ex:
        import traceback
        z.update(failure=traceback.format_exc()[-680:])
    return z
def main(tag):
    if tag=='anchors':cases=prompts();modes=['v19','static','full'];seeds=[None]
    elif tag=='transfer':
        from fresh19 import cases
        modes=['v19','full'];seeds=range(32700,32708)
    else:raise ValueError(tag)
    jobs=[(name,c if seed==None else dict(c,seed=seed,instrument='organ'if seed%4==0 else 'harpsichord'),mode)for name,c in cases.items()for seed in seeds for mode in modes]
    with ProcessPoolExecutor(max_workers=5)as pool:rows=list(pool.map(evaluate,jobs))
    failures=[r for r in rows if 'failure'in r];print('failures',len(failures),failures[:1])
    summary={}
    for mode in modes:
        stats=Counter()
        for r in rows:
            if r['mode']==mode and 'failure'not in r:
                stats.update(r['measured']);stats.update(r['audit'])
                stats.update(passed=1,alerts=len(r.get('alerts',[])))
        summary[mode]=dict(stats);print(mode,summary[mode],flush=True)
    Path('results/'+tag+'20.json').write_text(json.dumps(dict(summary=summary,rows=rows),indent=1))
if __name__=='__main__':main(sys.argv[1])
