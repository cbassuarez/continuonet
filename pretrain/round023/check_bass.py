"""Assess committed bass fractions without changing the selected model or its sampler."""
import argparse
import json
import os
from pathlib import Path
import sys
from hashlib import sha256
from statistics import mean

from controlled import examples, HERE, LOCAL

ARMS = ('lottery', 'ranked')
RAW = LOCAL/'round023/bass-performance.json'


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def collect(player):
    os.chdir(player)
    sys.path.insert(0,str(player))
    import keyaudit, reader
    from collections import defaultdict
    previous = json.loads((LOCAL/'round023'/('ranking-'+player.name+'.json')).read_bytes())
    expected = [[row[b]['sha256'] for b in ARMS] for row in previous if row.get('moved')]
    data = json.loads((HERE/'practice/playback.json').read_bytes())
    expected += [[row['arms'][b]['sha256'] for b in ARMS] for row in data['results']]
    cases = []
    for (group,name,cfg,identity), pair in zip(examples(player),expected,strict=True):
        assert identity==pair[0]
        case = dict(group=group,name=name,instrument=cfg['instrument'],school=cfg['school'],seed=cfg['seed'])
        for branch, sha in zip(ARMS,pair,strict=True):
            p=reader.round023(**cfg,distribution=branch)
            assert p['round023']['sha256']==sha
            notes, tempo, ppq=keyaudit.decode(reader.verified23(p))
            sec=keyaudit.clock(tempo)
            attacks=[(a,u,m) for a,u,m,h in notes if h==0]
            slots=defaultdict(list)
            for i,s in enumerate(p['structure']):
                slots[s['event']].append(i)
            assert [(a,m) for a,_,m in attacks]==[(round(t*ppq),m) for m,t,*_ in p['bass']]
            events=[]
            for j,((start,end,key),(following,_,next_key)) in enumerate(zip(attacks,attacks[1:])):
                span=sum(p['structure'][i]['d'] for i in slots[j])
                assert round(span*ppq)==following-start
                gap=sec(following)-sec(start)
                length=sec(end)-sec(start)
                slot=slots[j][0]
                row=dict(event=j,slot=slot,bass=key,next_bass=next_key,written=span,
                         beat=p['structure'][slot]['beat'],meter=cfg['meter'],
                         gate=min(1.,length/gap),duration_ms=length/(ppq*1000),
                         release_ms=sec(end)/(ppq*1000),movement=int(p['trajectory'][j]['action']),
                         omitted=slot in p['round023']['omit'])
                events.append(row)
            case[branch]=dict(sha256=sha,events=events)
        cases.append(case)
    assert len(cases)==46
    RAW.write_text(json.dumps(dict(model=player.name,cases=cases),indent=1)+'\n')
    print('matched',len(cases),'nonterminal bass anchors',sum(len(c['lottery']['events']) for c in cases))


def score(player):
    from bass import bass23
    observations=json.loads(RAW.read_bytes())
    assert observations['model']==player.name
    pairs=[]
    for case in observations['cases']:
        history={arm:[] for arm in ARMS}
        for a,b in zip(*(case[k]['events'] for k in ARMS),strict=True):
            feature={k:a[k] for k in ('written','beat','meter','bass','next_bass')}
            assert all(b[k]==v for k,v in feature.items())
            row={k:v for k,v in case.items() if k not in ARMS}
            row.update(event=a['event'],slot=a['slot'],delta=b['gate']-a['gate'],
                       duration_ms=b['duration_ms']-a['duration_ms'],
                       release_ms=b['release_ms']-a['release_ms'],**feature)
            for arm, t in zip(ARMS,(a,b)):
                h=history[arm]
                pred=bass23.predict(**feature,history=h)
                v=bass23.evaluate(t['gate'],pred)
                row[arm]=dict(gate=t['gate'],prior=h[-4:],expected=pred['mean'],bin=v['bin'],
                              probability=v['prob'],short=pred['probabilities'][0],omitted=t['omitted'],
                              motion=t['movement'])
                # Only the last four completed contacts are available.
                assert pred==bass23.predict(**feature,history=h[-4:])
                h.append(t['gate'])
                row['support']=pred['support']
            pairs.append(row)
    def counts(rows):
        keep=[r for r in rows if r['support']['exact']]
        def arm_counts(arm):
            return dict(short=sum(r[arm]['bin']==0 for r in rows),
                        expected_short=sum(r[arm]['short'] for r in rows),
                        mean_gate=mean(r[arm]['gate'] for r in rows),
                        mean_expected=mean(r[arm]['expected'] for r in rows))
        return dict(pairs=len(rows),supported=len(keep),
            outside={k:sum(not r['support'][k+'_in_range'] for r in rows) for k in ('duration','interval','bass')},
            moved_quarter=sum(abs(r['delta'])>=.25 for r in rows),
            crossed_bin=sum(r['lottery']['bin']!=r['ranked']['bin'] for r in rows),
            same_omission_moved_quarter=sum(abs(r['delta'])>=.25 and
                r['lottery']['omitted'] and r['ranked']['omitted'] for r in rows),
            arms={arm:arm_counts(arm) for arm in ARMS})
    report=dict(model=player.name,weights=digest(HERE/'bass/bass23.json'),readings=digest(RAW),
                predictor=pred['arm'],passed=pred['passed'])
    for inst in ('harpsichord','organ'):
        report[inst]=counts([r for r in pairs if r['instrument']==inst])
    focus=[r for r in pairs if r['name']=='return' and r['instrument']=='harpsichord' and
           r['school']=='continuo' and r['slot'] in (5,13)]
    assert len(focus)==2 and all(r['bass']==53 and r['next_bass']==52 for r in focus)
    assert all(r[k]['omitted'] for r in focus for k in ARMS)
    print(json.dumps(report,indent=1))
    (LOCAL/'round023/bass-replay.json').write_text(json.dumps(pairs,indent=1)+'\n')
    (HERE/'bass_replay.json').write_text(json.dumps(dict(**report,focus=focus),indent=2)+'\n')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('player',type=Path)
    cli.add_argument('--collect',action='store_true')
    args=cli.parse_args()
    (collect if args.collect else score)(args.player.resolve())
