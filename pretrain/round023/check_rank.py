"""Matched whole-musician comparisons under a fixed ornament budget."""
import argparse
from collections import Counter
import json
from pathlib import Path
import os
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
LOCAL = HERE.parents[1]/'local'
BANK = LOCAL/'round022/coverage/5c20f7b46386-71102.json'
LEVELS = [0,.25,.5,.75,1]
ARMS = ['lottery','ranked']


def indexing():
    from r023.placement import allocate
    import r023.placement as planner
    prompts = [
       ('C3*4 | A2*2 D3:6*2 | G3:4-3*4',4,3,'C3:53*4',5,1),
       ('A2*1.5 C3*1.5 | E3:54-5#3*3','6/8',2,'A2*3',4,1),
       ('|: G2*1 C3*2 | D3:6*1 G2*2 :|',3,1,None,4,0),
       ('F2*2 C3*4 | G2*1 G3:64-53*5','3/2',3,'C3:54-53*6',5,2)]
    checks = moved = 0
    for text,meter,passes,finish,each,ending in prompts:
        n = (2 if text.startswith('|:') else passes)*each
        size = n + ending
        light = [1]+([each] if ending else [])
        must = set(range(1,n,each))|({n} if ending else set())|{2}
        for seed in range(128):
            config=dict(seed=seed,meter=meter,passes=passes,finish=finish)
            def pick(d,level):
                mask,detail = allocate(text,None,config,level,light,[2],d)
                assert set(detail['fixed']) == must and size == detail['slots']
                assert detail['budget'] == size-len(mask)
                return set(mask)
            draws=np.random.default_rng([seed,5]).random(size)
            prev=set(range(size))
            for level in LEVELS:
                old, ranked = [pick(d,level) for d in ARMS]
                assert old == must | {i for i,u in enumerate(draws) if u >= level}
                assert must <= ranked <= prev and len(ranked)==len(old)
                prev=ranked
                checks+=1
                moved+=ranked!=old
                saved = planner.predict
                try:
                    planner.predict=lambda slots,*args: [1.1]*len(slots)
                    assert old==pick('ranked',level)
                finally:
                    planner.predict=saved
    return dict(prompts=len(prompts),seeds=128,levels=LEVELS,checks=checks,moved=moved)


def perform(cfg, arm, tries):
    import reader
    reasons=[]
    for k in range(tries):
        conf = dict(cfg, seed=cfg['seed']+k)
        try:
            p = reader.chains(**conf, distribution=arm)
        except reader.NoReading as error:
            reasons.append(error.args[-1][-1]['stage'])
            continue
        reader.verified23(p)
        trace=p['round023']
        assert not trace['verified']['misses'] and trace['verified']['bass']
        assert trace['allocation']['distribution']==arm
        assert not trace['interior']['landings']
        return p, reasons
    return None, reasons


def observe(p):
    import keyaudit, reader
    notes,tempo,_=keyaudit.decode(reader.verified23(p))
    right=[n for n in notes if n[-1]==2]
    left=[n for n in notes if n[-1]!=2]
    kinds=Counter(n['kind'] for n in p['actions'] if n['hand']=='R' and n['i'] in p['round023']['omit'])
    assert not set(kinds) - {'place','spread','resolution'}, kinds
    decorated=[(n['i'],n['m'],round(n['on']*960),n['kind']) for n in p['actions']
               if n['hand']=='R' and n['kind'] not in ('place','spread','resolution')]
    return dict(right=right,left=left,tempo=tempo,registration=p['registration'],activity=decorated)


def compare(row):
    cfg = dict(row['config'])
    for name in ('hands','silent'):
        cfg.pop(name,None)
    tries = cfg.pop('tries')
    record = dict(prompt=row['name'],phase=row['phase'],instrument=cfg['instrument'],
                  school=cfg['school'],amount=cfg['florid'])
    readings = []
    for arm in ARMS:
        p, declines = perform(cfg,arm,tries)
        record[arm]=dict(declines=declines)
        if p:
            t=p['round023']
            record[arm].update(seed=p['seed'],sha256=t['sha256'],budget=t['allocation']['budget'])
        readings.append(p)
    a,b = readings
    if a and b and a['seed']==b['seed']:
        x,y = [observe(p) for p in readings]
        ta,tb = a['round023'],b['round023']
        assert ta['allocation']['budget'] == tb['allocation']['budget']
        assert ta['allocation']['fixed'] == tb['allocation']['fixed']
        moved = len(tb['allocation']['added'])
        diff = {k:x[k]!=y[k] for k in x}
        record.update(moved=moved, changed=ta['sha256']!=tb['sha256'], diff=diff)
        if not moved:
            assert not record['changed'] and not any(diff.values())
        if cfg['florid'] in (0,1):
            assert not moved
    return record


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package',type=Path)
    player=parser.parse_args().package.resolve()
    os.chdir(player)
    sys.path.insert(0,str(player))
    report = dict(player=player.name,mask=indexing())
    rows=[]
    data=json.loads(BANK.read_text())
    for source in data['results']:
        rows.append(compare(source))
        if len(rows)%20==0:
            print(len(rows),flush=True)
    pairs=[r for r in rows if 'moved' in r]
    report.update(requests=len(rows),pairs=len(pairs),
        exhausted={arm:sum('seed' not in r[arm] for r in rows) for arm in ARMS},
        declines={arm:sum(len(r[arm]['declines']) for r in rows) for arm in ARMS},
        moved=sum(r['moved']>0 for r in pairs),changed=sum(r['changed'] for r in pairs),
        differences={k:sum(r['diff'][k] for r in pairs) for k in pairs[0]['diff']})
    (LOCAL/'round023'/('ranking-'+player.name+'.json')).write_text(json.dumps(rows,indent=2)+'\n')
    (HERE/'ranking.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report)


if __name__=='__main__':
    main()
