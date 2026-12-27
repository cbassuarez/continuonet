"""Runtime safety controls. Run after fitting, without any corpus or engine import."""
from copy import deepcopy
import json
from pathlib import Path

from phrases23 import predict, audit, GATE, WEIGHTS


def written(bass, key='Cm', meter=4):
    slots, t = [], 0.
    for i,(name,m,role,text,d,degree) in enumerate(bass):
        slots.append(dict(event=i,cycle=0,part=0,bass=name,b=m,role=role,text=text,
                          d=d,t=t,beat=t%meter,degrees=degree))
        t += d
    return dict(key=key,meter=meter,structure=slots)


C=('C3',48,'53','53',2,{3:3})
E=('Eb3',51,'53','53',2,{3:7})
F=('F2',41,'6','6',2,{3:8,6:2})
A=('Ab2',44,'6','6',2,{3:0,6:5})
AG=('Ab2',44,'7','763',2,{3:0,6:5,7:7})
G=('G2',43,'53','85n3',4,{3:11,5:2})
MINOR=('G2',43,'53','853',4,{3:10,5:2})


def check():
    result=json.loads(Path(__file__).with_name('checks.json').read_text())
    assert result['gate']==GATE and tuple(result['fits']['context'])==WEIGHTS
    outside=result['outside']
    assert not GATE['enabled'] and not GATE['precision']
    assert 3*outside['hits'] < 2*outside['offers']
    assert sum(len(r['context_short_delta']) for r in result['scores'].values()) == sum(GATE['groups'].values())
    assert not any(r['minor_hc'] for r in result['scores'].values())
    assert result['scores']['test']['semitone']==0
    for p,reason in [
        (written([C,F,A,G]),'terminal'),
        (written([C,F,A,G,C]),'direct-tonic'),
        (written([C,F,A,G,A]),'evaded-or-neighbor'),
        (written([C,F,A,G,MINOR]),'unresolved-repetition'),
        (written([C,F,('G#2',44,'6','6',2,{3:0,6:5}),G,E]),'spelling'),
        (written([C,F,A,('G2',43,'53','5n3',.5,{3:11}),E]),'short'),
        (written([C,F,A,('G2',43,'53','5',4,{5:2}),E]),'ambiguous-arrival'),
        (written([C,F,A,G,E],meter=5),'weak')]:
        r=audit(p)['rows'][0]
        assert r['reason']==reason and not r['proposed'] and r['probability'] is None,r
    assert audit(dict(written([C,F,A,G,E]),bass_inferred=True))['skip']=='inferred-bass'
    assert audit(written([C,F,A,G,E],key=-3))['skip']=='unknown-tonus'
    for p in [written([C,F,AG,G]),written([C,F,A,MINOR]),written([C,F,A,G,C]),
              written([C,F,A,G,A]),written([C,F,A,G,MINOR]),
              written([C,F,('G#2',44,'6','6',2,{3:0,6:5}),G,E]),
              written([C,F,('F#2',42,'6','6',2,{3:9,6:3}),G,E]),
              written([C,F,A,('G2',43,'53','5n3',.5,{3:11}),E]),
              written([C,F,AG,G,E],'Fm'),
              written([('G3',55,'6','6',2,{3:11,6:4}),('F#3',54,'53','#3',3,{3:10})],'Bm',3)]:
        assert not predict(p),audit(p)
    for approach in (A,AG):
        for goal,mark in ((G,'V'),(MINOR,'v')):
            p=written([C,F,approach,goal,E,F,C])
            original=deepcopy(p)
            report=audit(p)
            assert p==original
            assert report['landings']==predict(p)
            assert report['rows'][0]['degree']==mark
            assert report['rows'][0]['primary']=='Cm'
            assert predict(p)=={}
            assert report['rows'][0]['proposed']==(approach==A)
            assert report['rows'][0]['reason']==('held' if approach==A else 'below-half')
            p['actions']=[dict(m=77,on=1.,end=2.)]
            p['voicelines']=[{'choice':'future'}]
            p['seed']=841
            assert audit(p)==report
            assert audit(json.loads(json.dumps(p)))==report
            p['structure'][3]['cycle']=1
            assert audit(p)['rows'][0]['reason']=='cross-cycle'
    # A repetition and an explicit rest each differ from a contiguous, unaccented step.
    p=written([C,F,A,G,E],meter=5)
    p['structure'][4]['cycle']=1
    assert audit(p)['rows'][0]['reason']=='held'
    p['structure'][4].update(cycle=0,t=11.)
    assert audit(p)['rows'][0]['rest'] and audit(p)['rows'][0]['reason']=='held'
    print('Passed phrase scope, no mutation, quality, timing, return and terminal controls.')


if __name__=='__main__':
    check()
