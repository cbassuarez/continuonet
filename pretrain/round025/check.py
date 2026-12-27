"""Check real integrated interventions against the frozen before and after MIDI pairs."""
import json
import os
from collections import Counter
from pathlib import Path
import sys
from hashlib import sha256
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'round024'))
from check_compound import SHORT,confirm


def read(name):
    return json.loads((HERE/name).read_bytes())


def returns():
    import reader,play
    from r025.returns import echo25
    examples=read('returns/echo_results.json')['prompts']
    results=Counter()
    sealed=read('returns/echo_checks.json')['strict']
    original=play.perform
    for row in sealed:
        cfg=dict(examples[row['case']],seed=row['seed'],repeat=row['request'])
        p=reader.chains(**cfg)
        expected={k:v for k,v in row.items() if k not in ('seed','case','request')}
        decision=p['round024']['echo25']
        assert decision['comparison']==expected and play.perform is original
        assert reader.performance(p)['midi']==row['candidate' if row['passed'] else 'source']
        if not row['passed']:
            assert decision['status']=='declined'
            results['withheld']+=1
        elif row['changed']:
            results['changed']+=1
        else:
            results['unchanged']+=1
        decision['comparison']['passed']=not row['passed']
        try:
            reader.verified25(p)
        except ValueError:
            results['tamper']+=1
        else:
            raise AssertionError('Unsealed return evidence')
    cfg=dict(examples['steps'],seed=25133)
    requests=[dict(repeat={'event':11,'lag':8},opening={}),dict(repeat={'lag':4,'event':11}),
            dict(repeat={'lag':8,'event':11},clauses=[8]),dict(opening={'hide':8}),dict(opening={},upper='meter'),
            dict(upper='missing'),dict(anticipate='yes'),dict(repeat={'lag':8,'event':36})]
    for bad in requests:
        try:
            reader.chains(**cfg,**bad)
        except ValueError as err:
            assert type(err)==ValueError
            results['invalid']+=1
        else:
            raise AssertionError(bad)
    class Interrupted(Exception): pass
    try:
        with patch.object(echo25,'compare',side_effect=Interrupted):
            reader.chains(**cfg,repeat=dict(event=11,lag=8))
    except Interrupted:
        pass
    else:
        raise AssertionError('Missing cancellation')
    assert play.perform is original and echo25._active.get() is None
    p=reader.chains(**cfg)
    assert not any('echo25' in v for v in p['voicelines'])
    assert reader.performance(p)['midi']==read('returns/echo_checks.json')['hidden']['sha256']
    return results


def development():
    for key,body in SHORT.items():
        for seed in range(25631,25639):
            for degree in ('V','v'):
                third='853' if degree=='v' else '85n3' if key=='Cm' else '85#3'
                for inst in ('harpsichord','organ'):
                    yield dict(key=key,seed=seed,instrument=inst,bpm=76 if seed%2 else 106,
                        meter='2/4',school='diruta' if seed%4<2 else 'santamaria',
                        timing='micro',florid=1,text=body+third+'*2'),degree


def arrivals():
    import reader
    fixed=read('anticipate/frozen.json')['dev']
    d={(r['name'],r['seed'],r['degree'],r['instrument']):r for r in fixed}
    stress=read('stress/results.json')['results']
    new=read('stress/frozen.json')['requests']
    def stress_panel():
        for req,row in zip(new,stress,strict=True):
            cfg=req['cfg']
            assert req['name']==row['name'] and row['degree']==req['degree'] and row['seed']==cfg['seed']
            yield cfg,req['degree'],row
    def short_panel():
        for cfg,q in development():
            match=d.get((cfg['key'],cfg['seed'],q,cfg['instrument']))
            yield cfg,q,match
    info={}
    for group,panel in [('short',short_panel()),('stress',stress_panel())]:
        count=info[group]=Counter()
        for cfg,quality,row in panel:
            p=reader.chains(**cfg)
            t=p['round024']
            digest=reader.performance(p)['midi']
            faults=confirm(p,quality)
            assert faults==(row['faults'] if row else [])
            if row:
                assert digest==row['result']
            hit=t.get('anticipate25')
            assert bool(hit)==bool(row and row['changed'])
            if hit:
                assert hit['source']==row.get('original',row.get('source'))
                assert hit['selected'] and hit['orders'] and hit['pinned']==row['pinned']
                count['corrected']+=1
                count['pinned']+=hit['pinned']
            count['played']+=1
            count['exact']+=int(not faults)
            if count['played']%32==0:
                print(group,count,flush=True)
    return info


def main(path):
    os.chdir(path)
    sys.path.insert(0,str(path))
    import reader
    assert reader.chains is reader.continuo is reader.round025 is reader.round024 is reader.round023
    report=dict(model=path.name,archive=sha256(path.with_suffix('.zip').read_bytes()).hexdigest(),
                returns=returns(),arrivals=arrivals())
    print(report)
    (HERE/'checks.json').write_text(json.dumps(report,indent=1)+'\n')


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve())
