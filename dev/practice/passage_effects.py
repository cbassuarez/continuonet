"""Isolate interval and pulse estimates on final contacts and test new drawings.

.venv/bin/python -IB dev/practice/passage_effects.py
Use --fresh to draw another panel. The default replays the original draws.
"""
from contextlib import nullcontext
import json
from pathlib import Path
from random import SystemRandom
from statistics import median
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from passage_audit import LOCAL, audit, cases, load


def window(r, count):
    end=r['bass'][count]
    return [(x['m'],x['tick']) for x in r['contacts'] if x['on']<end and x['hand']=='R']


def main():
    if not __debug__:raise RuntimeError('Use assertions')
    path=LOCAL/'passage_seeds.json'
    fresh='--fresh' in sys.argv
    if fresh or not path.exists():
        seeds=SystemRandom().sample(range(100000,999999),8)
        if not fresh:path.write_text(json.dumps(seeds)+'\n')
    else:seeds=json.loads(path.read_text())
    tests=cases()
    policy,meta=load(117,use_passaggi=True)
    control=dict(policy)
    del control['_audit_policy']
    import passaggi
    # These interventions preserve the drawing procedure. Dropping the
    # phase selects the parent cell, removing direction uses its histogram.
    hist={'':passaggi.weights()['']}
    meter={k:v for k,v in passaggi.cells().items() if k.count('|')==2}
    rows=[]
    for seed in seeds:
        for name,(base,n) in tests.items():
            spec=dict(base,seed=seed,florid=1,tries=1)
            row=dict(name=name,seed=seed,errors={},results={})
            rows.append(row)
            take={}
            for tag,player,change in (
                ('native',control,nullcontext()),
                ('full',policy,nullcontext()),
                ('histogram',policy,patch.object(passaggi,'weights',return_value=hist)),
                ('meter_only',policy,patch.object(passaggi,'cells',return_value=meter))):
                try:
                    with change:r=audit(player,spec,n)
                    assert r['played']==seed
                    take[tag]=r
                    host=r['events'][3] if name=='changing' else r['window']
                    row['results'][tag]=dict(sha=r['sha256'],verified=r['verified'],
                       attacks=host['attacks'],gap=host['longestAttackGap'],phrase=host['longestConnected'])
                except (AssertionError,ValueError) as ex:
                    row['errors'][tag]=repr(ex)
            if 'full' in take:
                actual=window(take['full'],n)
                for tag,r in take.items():
                    events=window(r,n)
                    row['results'][tag].update(sameLH=r['left']==take['full']['left'],
                         sameRight=actual==events,samePitches=[x[0] for x in actual]==[x[0] for x in events])
            print(name,seed,row['errors'],flush=True)
    summary={}
    for name in tests:
        group=[r['results'] for r in rows if r['name']==name and not r['errors']]
        if not group:continue
        summary[name]=dict(pairs=len(group),**{
            tag:dict(pitchChanged=sum(not x[tag]['samePitches'] for x in group),
                     scheduleChanged=sum(not x[tag]['sameRight'] for x in group),
                     changedLH=sum(not x[tag]['sameLH'] for x in group),
                     connected=sum(x[tag]['phrase']>0 for x in group),
                     attacks=median(x[tag]['attacks'] for x in group),
                     gap=round(median(x[tag]['gap'] for x in group),3))
            for tag in group[0]})
    out=LOCAL/('passage_effects'+('-'+str(seeds[0]) if fresh else '')+'.json')
    out.write_text(json.dumps(dict(**meta,seeds=seeds,rows=rows,summary=summary),indent=1)+'\n')
    print(out,summary,flush=True)
    if any(x['errors'] for x in rows):raise SystemExit(1)


if __name__=='__main__':main()
