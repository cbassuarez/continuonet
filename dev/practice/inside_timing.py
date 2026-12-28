"""Separate duration opportunities, conditional position and actual bowed contacts.

Run with the inside trial flags, after inside_catalog.py plain. Use --verify
to compare to the complete separately issued trial file at the same pin.
"""
import argparse
from collections import Counter
from copy import deepcopy
import gzip
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from passage_audit import LOCAL, STUDY, load
from inside_catalog import capture
from viol_time_panel import SEEDS

OUT=LOCAL/'inside'
CAT=OUT/'catalog'


def level_tests(ir):
    # Same shape, independent inclusive grids. No attack can cross the bow,
    # even when a very long written host has many supported sub-windows.
    from inside_physics import prepare
    totals=[]
    accepted_by_window={}
    for q, seconds, style in [(2,4,'air'),(4,2,'air'),(4,4,'air'),(4,8,'air'),
                               (8,4,'air'),(8,8,'air'),(8,8,'sicilienne')]:
        plain, _, args=prepare('C','4/4',q,seconds)
        args.update(style=style)
        previous=set()
        for amount in (0,.25,.5,.75,1):
            args.update(amount=amount)
            accepted=set()
            for seed in range(96200,96712):
                notes,info,hand=ir.refine(*plain,**args,seed=seed)
                assert hand==plain[2] and info['strokes']==plain[1]['strokes']
                if 'interior' in info:
                    accepted.add(seed)
                    assert len(notes)==len(plain[0])+1
                else:
                    assert notes==plain[0]
            assert previous.issubset(accepted)
            accepted_by_window[q,seconds,style,amount]=accepted
            previous=accepted
            totals.append(dict(q=q,seconds=seconds,style=style,amount=amount,accepted=len(accepted)))
        print(q,seconds,style,[x['accepted'] for x in totals[-5:]])
    for level in (.25,.5,.75,1):
        # Hold the physical shape and supporting tones fixed. In particular
        # the slower four-quarter host used to lose every opportunity.
        def air(q,seconds):
            return accepted_by_window[q,seconds,'air',level]
        assert not air(2,4) and not air(4,2)
        assert air(4,4) < air(4,8) < air(8,8)
        assert air(4,4) < air(8,4) < air(8,8)
        assert accepted_by_window[8,8,'sicilienne',level] < air(8,8)
    return totals


def live(api):
    base=dict(key='C',instrument='viol',timing='micro',school='diruta',style='air',
              closing='italian',passes=1,tries=4,florid=1,silent=[])
    rows={}
    for meter,bar,tempo,ending in [(4,4,60,'G2:7*2 C3*2'),('6/8',3,64,'G2:7*1.5 C3*1.5')]:
        for q,bpm in [(bar,tempo*2),(bar,tempo),(bar,tempo//2),(2*bar,tempo*2),(2*bar,tempo)]:
            group=[]
            for seed in SEEDS:
                c=dict(base,seed=seed,meter=meter,bpm=bpm,text=f'C3:53*{q} | '+ending)
                rec=capture(api,c)
                r=rec['result']
                g=r['trace']['grips'][0]
                assert r['seed']==seed and g['written']==48 and g['event']==0
                group.append(dict(seed=seed,seconds=r['bass'][1],double=len(g['shape'])==2,
                                  prior=bool(g['division']),interior=g.get('interior'),sha256=r['sha256']))
            print(meter,q,bpm,round(mean(x['seconds'] for x in group),3),
                  sum(x['double'] for x in group),sum(bool(x['interior']) for x in group),flush=True)
            rows[f'{meter}-{q}-{bpm}']=group
    return rows


def impressions(r):
    return [(g['event'],g['interior']['offset'],g['interior']['choices'],g['interior']['back'])
            for g in r['trace']['grips'] if g.get('interior')]


def ablate(api,meta,verify):
    from inside_return import model,refine
    import inside_return as ir
    strings=api['string_player']
    fit=json.loads((STUDY/'inside_fit.json').read_text())
    assert sha256((STUDY/'inside_phase.py').read_bytes()).hexdigest()==fit['design']
    weights,support=model()
    assert weights==fit['models']['phase'] and fit['decision']
    comparison=[]
    counts=Counter()
    if verify:
        assert json.loads((CAT/'trial.json').read_text())['session']==meta['session']
    with gzip.open(CAT/(('trial' if verify else 'plain')+'.jsonl.gz'),'rt') as f:
        for raw in f:
            row=json.loads(raw)
            spec=row['spec']
            assert 'continuation' not in spec
            result={}
            for kind in ('phase','relative','constant','shuffle'):
                current=deepcopy(row['source'])
                with patch.object(ir,'model',return_value=(fit['models'][kind],support)):
                    hand=strings.project(spec,current,'viol',{},bow_rhythm=True,interior=refine)
                assert json.loads(json.dumps(hand))==row['hand']
                if kind=='phase' and verify:
                    assert current['sha256']==row['result']['sha256']
                result[kind]=current
            counts['rows']+=1
            for kind,r in result.items():
                assert r['bass']==result['phase']['bass']
                assert len(r['notes'])==len(result['phase']['notes'])
                assert [t[0] for t in impressions(r)]==[t[0] for t in impressions(result['phase'])]
            if not impressions(result['phase']):
                assert len({r['sha256'] for r in result.values()})==1
                continue
            counts['received']+=1
            diff={k:r['sha256']!=result['phase']['sha256'] for k,r in result.items()}
            counts.update({k:int(v) for k,v in diff.items()})
            counts['realChoice']+=int(any(t[2]>1 for t in impressions(result['phase'])))
            comparison.append(dict(name=row['name'],mode=row['mode'],seed=spec['seed'],amount=spec['florid'],
                                   changed=diff,positions={k:impressions(r) for k,r in result.items()}))
    assert counts['rows']==230
    print('Positions',counts,flush=True)
    return dict(counts=dict(counts),examples=comparison,verified=verify)


def main():
    assert __debug__
    parser=argparse.ArgumentParser()
    parser.add_argument('--verify',action='store_true')
    args=parser.parse_args()
    api,meta=load(None)
    levels=level_tests(api['inside_return'])
    comparison=ablate(api,meta,args.verify)
    rows=live(api)
    dest=OUT/('timing-'+meta['session'][:12]+'.json')
    dest.write_text(json.dumps(dict(**meta,levels=levels,comparison=comparison,rows=rows),indent=1)+'\n')
    print(dest)


if __name__=='__main__':
    main()
