"""Verify old membership, actual new labels and a strictly censored prefix."""
from math import isclose
import os
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from data import ROOT,HERE,write,json,join24,digest
from join24 import move

PACKAGE=ROOT/'local/round024/player-1aad0e02855e'
EXERCISE='C3*4 | F3*4 | G3*4 | C3*4 | D3*4 | F2*4 | G2*4 | C3*4'


def boundary():
    score=[dict(b=48,d=1,pcs=[0,4,7],accent=True,connected=True)]*2
    checks=[]
    for gap,keys,expected in [(44999,(65,72),'thin'),(45000,(65,72),'thin_breath'),
                              (250000,(65,72),'thin_breath'),(250001,(65,72),None),
                              (44999,(65,69,72),'full'),(45000,(65,69,72),'full_breath'),
                              (45000,(63,69),'near')]:
        contacts=[(k,0,1000000-gap) for k in (60,64,67)]+[(k,1000000,1500000) for k in keys]
        row,reason=move.observe(*score,0,1000000,contacts)
        outcome=join24.describe(row)
        if expected is None:
            assert outcome is None and reason=='rest'
        else:
            assert outcome['joint']==expected
            assert outcome['breath']==(gap>=45000)
        checks.append(dict(gap=gap,size=len(keys),label=expected))
    contacts=[(60,0,800000),(64,0,1500000),(76,1000000,1300000)]
    held,_=move.observe(*score,0,1000000,contacts)
    after=join24.describe(held)
    assert not after['breath'] and after['joint']=='thin' and after['gap_ms']==0
    assert join24.describe(dict(choice='unsupported')) is None
    assert join24.describe(None) is None
    assert join24.describe(dict(held,gap_ms=-.1)) is None
    try:
        join24.describe(dict(held,choice='breath'))
    except ValueError:
        pass
    else:
        raise AssertionError('Stale coarse label')
    return dict(boundary=checks,held=after)


def prefix(p,i):
    # Only the written goal may be visible. Hide every attack later than the
    # observation time, all later tempo, guide grips and contact endings.
    at=p['bass'][i-1][1]+.120*1e6/p['trajectory'][i-1]['mpb']
    cap=at+1/960
    return dict(bass=p['bass'][:i+1],
                structure=[{k:s[k] for k in ('event','part','b','beat','pcs')} for s in p['structure'] if s['event']<=i],
                actions=[dict(n,end=min(n['end'],cap)) for n in p['actions'] if n['on']<=at],
                trajectory=p['trajectory'][:i])


def replay(p,i):
    short=prefix(p,i)
    results={}
    for coarse in ('recent_float','current'):
        expected=move.predict(p,i,model=coarse.removesuffix('_float'),quantized=coarse!='recent_float')
        for mode in ('kept','pooled','fitted','calibrated'):
            pred=join24.predict(p,i,mode,coarse=coarse)
            assert pred==join24.predict(short,i,mode,coarse=coarse)
            if expected is None:
                assert pred is None
                continue
            assert all(v>0 for v in pred.values()) and isclose(sum(pred.values()),1.,abs_tol=1e-12)
            assert all(pred[k]==expected[k] for k in ('near','thin','full'))
            assert abs(pred['thin_breath']+pred['full_breath']-expected['breath'])<1e-15
            if mode=='kept':
                results[coarse]=pred
            if mode=='pooled':
                assert abs(pred['thin_breath']/expected['breath']-join24._data()['pooled'])<1e-12
    assert join24.predict(dict(short,actions=[]),i) is None
    return results


def main():
    if not __debug__:
        raise SystemExit('Enable assertions')
    os.chdir(PACKAGE)
    import reader,keyaudit
    from r022.travel import observation
    manifest=json.loads((PACKAGE/'r024/manifest.json').read_bytes())
    assert manifest['sha256']=='1aad0e02855e4326d4b712bb9f53666cf43f6bb239516e235f7cf9f5cc425627'
    assert all(digest(PACKAGE/k)==pin for k,pin in manifest['files'].items())
    assert digest(HERE/'join24.json')==json.loads((HERE/'results.json').read_bytes())['package']
    report=dict(player=manifest['sha256'],tests=boundary(),cases={})
    for instrument in ('harpsichord','organ'):
        offers={}
        pred=None
        for mode in ('near','shift','thin','breath'):
            cfg=dict(text=EXERCISE,key='C',seed=24034,instrument=instrument,meter=4,passes=1,
                     bpm=80,timing='micro',florid=0,study=dict(mode=mode,event=4))
            p=reader.round024(**cfg)
            midi=reader.verified24(p)
            q=reader.performance(p)
            scores=replay(p,4)
            if pred is not None:
                assert scores==pred
            pred=scores
            row=observation(p,4)
            observed=join24.describe(row)
            notes,tempo,ppq=keyaudit.decode(midi)
            assert ppq==960
            tick=keyaudit.clock(tempo)
            micros=lambda t:round(tick(t)/ppq)
            contacts=[(k,micros(a),micros(b)) for a,b,k,h in notes if h==2]
            a,b=[micros(q['events'][j]['tick']) for j in (3,4)]
            left,right=[dict(b=p['bass'][j][0],connected=True,accent=True) for j in (3,4)]
            reread,why=move.observe(left,right,a,b,contacts)
            assert not why and join24.describe(reread)==observed
            offers[mode]=dict(midi=q['midi'],selected=p['round024']['details']['selected'],
                              observed=observed,after=row['after'],before=row['before'])
            assert reader.verified24(p)==midi
            print(instrument,mode,observed)
        assert offers['thin']['observed']['joint']=='thin_breath'
        assert offers['shift']['observed']['joint']==offers['breath']['observed']['joint']=='full_breath'
        assert offers['near']['observed']['joint']=='near'
        report['cases'][instrument]=dict(probabilities=pred,offers=offers)
    write(HERE/'checks.json',report)


if __name__=='__main__':
    main()
