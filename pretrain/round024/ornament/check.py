"""Saved evidence and pure Python inference without the archive or a player."""
from hashlib import sha256
import json
from pathlib import Path
import ornament24 as model

HERE=Path(__file__).resolve().parent


def check():
    metrics=json.loads((HERE/'metrics.json').read_text())
    plan=(HERE/'PLAN.md').read_bytes()
    assert metrics['plan']==sha256(plan.split(b'\n## Additional incumbent check')[0]).hexdigest()
    assert metrics['amended']==sha256(plan).hexdigest()
    assert metrics['weights']==sha256((HERE/'weights.json').read_bytes()).hexdigest()
    assert set(model.load())==set(model.HEADS)
    assert max(metrics['gradients'].values())<1.e-7
    assert {name for name,v in metrics['gate'].items() if v}=={'active','voice'}
    for name in ('test','op04','op09','crim'):
        r=metrics['metrics'][name]['voice']
        assert r['nats']['r022_independent']<r['nats']['cal']
    assert model.target([79,79],[0,1],False)==(0,None,None,None,None,None)
    assert model.target([72,72,71],[0,.5,1],True)==(1,0,1,0,None,1)
    assert model.target([72,74,72,71],[0,.125,.75,1],False)==(1,1,0,1,1,0)
    f=(44,43,77,74,2,2,4,2)
    c=(44,43,72,71,2,2,4,2)
    assert abs(model.choose(f,c)+model.choose(c,f)-1)<1.e-12
    assert model.choose(f,f)==.5
    assert model.independent(0,0) is None and model.independent(1,1) is None
    assert abs(model.independent(.8,.2)-16/17)<1.e-12
    for fn in [lambda:model.choose(f,(*c[:-1],1)), lambda:model.predict((*f[:4],0,2,4,2)),
               lambda:model.target([72,72,71],[0,1,1],True)]:
        try:
            fn()
        except ValueError:
            continue
        raise AssertionError('Invalid context did not decline')
    evidence=json.loads((HERE/'contrasts.json').read_text())
    assert evidence['score']['replicated']==[]
    for name in ('op01','op03','op04'):
        assert not evidence['score'][name]['counts'].get('HC-m')
    emitted=json.loads((HERE/'emitted.json').read_text())
    assert len(emitted['cases'])==16 and emitted['unique_midi']==13
    assert set(n for n,r in emitted['cases'].items() if r.get('matches_previous_panel') is False)=={
        'shift','thin','breath'}
    for name in ('major','minor'):
        rows=emitted['approaches'][name]
        assert rows[1]['probabilities']=={k:round(v,6) for k,v in model.predict(f).items()}
        assert rows[1]['observed']['labels']==[1,1,0,1,0,0]
        assert rows[2]['observed']['held'] and rows[2]['probabilities']['active']>.9
        assert rows[3]['trained']<.5 and rows[4]['trained']<.5
    print('Passed saved fit, conditional labels, pair symmetry, evidence, heard turns and held G.')


if __name__=='__main__':
    check()
