"""Measure reachable draw changes from a single actual earlier action. No synthetic outcomes."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import cue27 as cue


def probe(seed):
    import reader
    from r024.strokes import strokes24
    from r027 import memory27 as net
    counts=Counter(draws=1)
    text,bpm=cue.CASES['steps']
    cfg=dict(text=text,bpm=bpm,key='C',meter='2/2',seed=seed,instrument='harpsichord',
             school='continuo',passes=3,finish='C3*4')
    try:
        p=reader.chains(**cfg,repeat=dict(trace=True))
    except reader.NoReading:
        counts['declines']+=1
        return counts,[]
    targets=[(v,r['event'],r['lag']) for v in p['voicelines'] for r in v.get('echo25',())]
    counts['eligible']=len(targets)
    if not targets:
        return counts,[]
    _,notes,tempo,bass,x=cue.read(p)
    signals=[]
    for v,j,d in targets:
        k=j-d
        modes=[]
        for mode in strokes24.MODES:
            if mode in ('off','redistribute'):
                continue
            try:
                strokes24._group(p,k,mode)
                modes.append(mode)
            except strokes24.Decline:
                pass
        if not modes:
            continue
        counts['legal_groups']+=1
        original=net.score(x[:j],d,'full')
        variant=[*x[:k],[-x[k][0],*x[k][1:]],*x[k+1:j]]
        opposite=net.score(variant,d,'full')
        a=cue.sample(seed,v,original)
        b=cue.sample(seed,v,opposite)
        if a==b and len(a)==1:
            continue
        counts['candidate_sites']+=1
        signals.append([k,j,d])
    if not signals:
        return counts,[]
    stats=Counter()
    pairs=list(cue.experiment('steps',seed,stats,Counter()))
    changed=[r for r in pairs if r['possible']]
    counts['stroke_pairs']=len(pairs)
    counts['possible_pairs']=len(changed)
    for r in changed:
        assert [r['cue'],r['target'],r['lag']] in signals
        r['certain']=not set(r['draws'][0])&set(r['draws'][1])
        counts['strict_certain']+=int(r['certain'] and r['strict'])
    return counts,[dict(seed=seed,candidates=signals,observed=changed,stats=stats)]


def main(n):
    counts=Counter()
    data=[]
    with ProcessPoolExecutor(max_workers=n,initializer=cue.start) as pool:
        for i,(stats,results) in enumerate(pool.map(probe,range(28001,28513),chunksize=2)):
            counts.update(stats)
            data.extend(results)
            if i%64==63:
                print(i+1,counts,flush=True)
    assert counts['draws']==512
    report=dict(player=cue.PLAYER.name,pin=cue.PIN,counts=counts,cases=data)
    (HERE/'extend.json').write_text(json.dumps(report,indent=1)+'\n')


if __name__=='__main__':
    main(int(sys.argv[1]) if len(sys.argv)>1 else 2)
