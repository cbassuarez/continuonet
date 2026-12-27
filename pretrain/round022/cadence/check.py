"""Recheck the stored fit and actual MIDI. Run --player only with the private trial."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

from policy import (HERE, LABELS, MODES, contour, inspect, opportunities,
                    predict, select, target, weights)
from probe import ROOT, TRIAL, run

OUT = ROOT/'local/round022/cadence'


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False,
                               default=lambda x:x.tolist())+'\n')


def verification():
    result = json.loads((HERE/'checks.json').read_text())
    assert result['plan'] == digest(HERE/'PLAN.md')
    assert result['weights'] == digest(HERE/'weights.json')
    assert result['fit'] == digest(HERE/'fit.py')
    assert result['gradient']['max_abs_error'] < 1.e-7
    assert result['selection']['held_pass'] and result['selection']['adaptation_beats_frozen']
    assert result['selection']['dev_selected'] == weights()['selected']
    assert tuple(weights()['labels']) == LABELS
    assert contour([60,60]) == 0 and contour([60,61,62]) == 1 and contour([60,61,60]) == 2
    x = [[44,43,72,71,2,2,4,2],[44,43,77,74,2,2,4,2]]
    assert (predict(x,'clock')[0]==predict(x,'clock')[1]).all()
    assert max(abs(predict(x)[0]-predict(x)[1])) > .1
    a = dict(b=44,bass='Ab2',role='7',degrees={7:7,6:5,3:0},cycle=0)
    b = dict(b=43,bass='G2',role='53',degrees={3:11},event=3,cycle=0,part=0)
    assert target('Cm',a,b,True)['degree']=='V'
    assert target('Cm',a,dict(b,degrees={3:10}),True)['degree']=='v'
    assert target('Cm',a,b,False) is None
    assert target('Cm',a,b,False,'V')['clause']=='marked'
    assert target('Cm',a,b,True,'pass') is None
    assert target('Cm',dict(a,bass='G#2'),b,True) is None
    assert target('Cm',dict(a,b=56,bass='Ab3'),b,True) is None
    assert target('Cm',a,dict(b,cycle=1),True) is None
    assert target('Cm',a,dict(b,part=1),True) is None
    assert target('Fm',a,b,True) is None
    assert target('Cm',dict(a,b=42,bass='F#2'),b,True) is None
    try:
        target('Cm',a,b,True,'v')
    except ValueError:
        pass
    else:
        raise AssertionError('Conflicting third silently accepted')
    work = json.loads((HERE/'work-loss.json').read_text())['test']
    held = result['test']['descending']
    assert len(work)==held['works'] and sum(r['n'] for r in work.values())==held['n']
    for k, mean in held['nats'].items():
        assert abs(sum(r['nats'][k] for r in work.values())/len(work) - mean) < 1e-6
    print('Passed saved fit, gradient, work summaries, trigger and conflicting third checks.')


def config(text, key='Cm', seed=71102, meter=4, passes=1):
    return dict(text=text,key=key,seed=seed,meter=meter,passes=passes,bpm=76,
                timing='micro',closing='key',instrument='harpsichord')


def cases():
    for degree, figure in [('major-','85n3'),('minor-','853')]:
        for seed in range(71102,71114):
            yield degree+str(seed), config('C3*2 F2:6*2 | Ab2:763*2 G2:'+figure+'*2',seed=seed), None, True
    # A short hemiola and independent placement controls from the S01 casebook.
    yield 'sixth312',config('E3:53*2 F#3:#3*2 G3:6*2 | F#3:#3*3','Bm',meter=3),None,True
    yield 'other-key',config('D3*2 G2:6*2 | Bb2:763*2 A2:85#3*2','Dm'),None,True
    yield 'repeated',config('C3*2 F2:6*2 | Ab2:763*2 G2:85n3*2',passes=2),None,True
    yield 'explicit',config('C3*2 F2:6*2 | Ab2:763*2 G2:853*2 | C3*4'),{3:'v'},True
    yield 'unmarked',config('C3*2 F2:6*2 | Ab2:763*2 G2:853*2 | C3*4'),None,False
    yield 'pass',config('C3*2 F2:6*2 | Ab2:763*2 G2:85n3*2'),{3:'pass'},False
    yield 'tonic',config('C3*2 F2:6*2 | G2:5n3*2 C3:53*2'),None,False
    yield 'ascending',config('C3*2 F2:6*2 | F#2:6*2 G2:853*2'),None,False
    yield 'suspended',config('C3:53*2 Ab2:7-6*2 | G2:85n3*4'), None, True


def playback():
    OUT.mkdir(parents=True,exist_ok=True)
    results, totals = [], Counter()
    for tag, config0, landmarks, expected in cases():
        arms, group = {}, {}
        for mode in MODES:
            try:
                p = run(config0,mode,landmarks)
            except ValueError as exc:
                group[mode] = dict(native_failure=str(exc)[:300])
                totals[mode+'_fail'] += 1
                continue
            import legacy06, keyaudit, substitution15
            raw = legacy06.encode(p)
            notes, tempo, division = decoded = keyaudit.decode(raw)
            assert keyaudit.scan(*decoded)['passed']
            assert substitution15.verify(*decoded,p['fingering']['assignments'])
            h = sha256(raw).hexdigest()
            trace = p['r022_cadence']
            offered = any(a['head']=='entry' for a in trace['offered'])
            assert h==p['mr06']['sha256'] and trace['changed']==(h!=trace['reference'])
            assert bool(trace['approaches']) == expected, (tag, trace['approaches'])
            assert not trace['changed'] or expected
            if not expected:
                assert not trace['offered'] and not trace['errors']
            if mode=='first':
                assert not trace['changed']
            else:
                assert trace['reference']==group['first']['midi'], tag
            if trace['changed']:
                assert all(not r['faults'] for r in trace['approaches'])
                assert not trace['errors']
            totals[mode+'_success'] += 1
            totals[mode+'_offered'] += int(offered)
            totals[mode+'_changed'] += int(trace['changed'])
            totals[mode+'_declined'] += bool(trace['errors'])
            lines = [[x['rank'],x['shape'],x['interior']] for row in trace['approaches']
                     for x in row['lines'] if x['interior']]
            group[mode] = dict(midi=h,events=len(notes),offered=offered,changed=trace['changed'],
                               errors=trace['errors'],gestures=lines,
                               faults=[f for r in trace['approaches'] for f in r['faults']])
            arms[mode] = p
            if tag in ('major-71102','minor-71102','sixth312','repeated'):
                (OUT/f'{tag}-{mode}.mid').write_bytes(raw)
                save(OUT/f'{tag}-{mode}.json',p)
        if len(arms)==4:
            for mode in MODES:
                chosen, report = select(list(arms.values()),mode,landmarks)
                assert chosen is list(arms.values())[report['index']]
            if group['learned']['midi'] != group['clock']['midi']:
                totals['learned_differs_clock'] += 1
            if expected:
                base, learned = arms['first'],arms['learned']
                if tag in ('major-71102','minor-71102'):
                    assert learned['r022_cadence']['changed']
                    # Preserve the written bass, time map, prior playing and all held contacts.
                    from pretrain.round022.cadence.worker import compare
                    assert not compare(base,learned)[0]
                    r = inspect(learned)[0]
                    assert r['degree']==('V' if tag.startswith('major') else 'v')
                    assert r['primary']=='Cm' and r['local_pc']==7
                    # A pitch-class match at a different octave cannot count as a sustained key.
                    affected = [n for n in learned['actions'] if n['hand']=='R' and
                                n['m']%12==7 and n['on']<6<n['end']]
                    assert len(affected)==1
                    mutant = dict(learned,actions=[dict(n,end=6) if n is affected[0] else n
                                                   for n in learned['actions']])
                    assert 'held seventh' in inspect(mutant)[0]['faults']
                    try:
                        legacy06.encode(mutant)
                    except (AssertionError,ValueError):
                        pass
                    else:
                        raise AssertionError('Changed MIDI accepted')
        results.append(dict(tag=tag, config=config0, marked=landmarks, expected=expected, results=group))
        print(tag,[(mode, value.get('changed'), value.get('errors') or value.get('native_failure','')[:80])
                   for mode,value in group.items()],flush=True)
    report = dict(rows=results, counters=dict(totals), weights=digest(HERE/'weights.json'),
                  reference={n:digest(TRIAL/n) for n in ('reader.py','play.py','legacy06.py','mr06/perform.py',
                                                          'mr06/voice20.py','mr06/mr09.py')},
                  code={n:digest(HERE/n) for n in ('worker.py','policy.py','check.py','probe.py')})
    save(HERE/'playback.json',report)
    print(totals)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--player',action='store_true')
    args = parser.parse_args()
    verification()
    if args.player:
        playback()
