"""Withhold one read, holding the earlier performance fixed, once per eligible test.
Chosen by source only. An unchanged destination counts as no effect.
"""
from collections import Counter
from pathlib import Path
import json,numpy as np
import assess10,play,keyaudit

def clip(notes,start,stop):
    return sorted((max(a,start),min(b,stop),m,h) for a,b,m,h in notes if b>start and a<stop)
def compare(p,q,target):
    cut=p['structure'][target]
    a=round(cut['t']*960);b=round((cut['t']+cut['d'])*960)
    n,t,_=keyaudit.decode(assess10.encode(p));nn,tt,_=keyaudit.decode(assess10.encode(q))
    prefix=clip(n,0,a)
    assert prefix==clip(nn,0,a)
    assert [(u,v) for u,v in t if u<=a]==[(u,v) for u,v in tt if u<=a]
    x=clip(n,a,b);y=clip(nn,a,b)
    lh=lambda w:[r for r in w if r[3]!=2]
    rhs=lambda w:[r for r in w if r[3]==2]
    assert lh(x)==lh(y)
    pitches=lambda w:sorted(v[2] for v in rhs(w))
    # Compare the same window, not how the two controls diverge thereafter.
    return dict(target=target,start=a,stop=b,prefix_attacks=len(prefix),changed=rhs(x)!=rhs(y),
        changed_pitches=pitches(x)!=pitches(y),changed_grip=p['structure'][target]['voicing']!=q['structure'][target]['voicing'])
def probe():
    totals={};rows=[]
    for mode in ('neighbor','remote','endpoint'):
        out=Counter()
        for name,config in assess10.PROMPTS.items():
            for seed in range(86370,86390):
                cfg=dict(config,seed=seed)
                p=play.perform(**cfg)
                for i,v in enumerate(p['voicelines']):
                    if i==0 or i+1==len(p['structure']):continue
                    if mode=='endpoint':
                        last=p['voicelines'][i-1]['voices'][2]
                        if 'forecast' not in v or len(last)<3:continue
                        setting={'endpoint':[i]}
                    else:
                        if 'source' not in v:continue
                        j,r=v['source']
                        lag=p['structure'][i]['cycle']-p['structure'][j]['cycle']
                        if mode=='neighbor' and i-j!=1:continue
                        if mode=='remote' and lag<3:continue
                        setting={'conceal':[[i,j]]}
                    q=play.perform(**cfg,rh_options=setting)
                    entry=compare(p,q,i)
                    rows.append(dict(name=name,seed=seed,mode=mode,**entry))
                    out.update({'eligible':1,**{k:int(v) for k,v in entry.items() if k.startswith('changed')}})
                    break
        totals[mode]=dict(out)
        print(mode,out,flush=True)
    Path('results/intervention10.json').write_text(json.dumps(dict(
        meaning='First eligible read per piece per intervention. Identical played prefix, tempo through read and current bass. Compare actual right-hand MIDI only over the destination segment. Pitch changes use the multiset, including sustained keys. Grip changes require a different structural voicing. Neighbor is the preceding segment. Remote is a source three or more passes earlier. Endpoint reduces the previous upper path to its final pitch only for the fitted accompaniment forecast.',
        summary=totals,probes=rows),indent=1))
if __name__=='__main__':probe()
