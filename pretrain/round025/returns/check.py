"""Causality, calibration and portability checks for the frozen distribution."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
from subprocess import check_output
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent


def isolated():
    """Recheck the portable runtime without repository, NumPy or source data."""
    sys.path.insert(0,str(Path.cwd()))
    import returns25 as r
    marks = [(70,199.),(51,500.),(49,700.),(73,800.)]
    assert not r.activity(48,1000.,marks)
    assert r.activity(48,1000.,marks+[(52,200.)])
    assert not r.activity(40,500.,[(62,144.9)])
    assert r.activity(40,500.,[(62,145.)])
    assert not r.activity(40,500.,[(47,146.)])
    assert not r.activity(40,100.,[(65,75.)])
    assert not r.activity(60,800.,[(65,-1.),(64,900.)])
    assert r.activity(60,800.,[(65,639.99)])
    assert not r.activity(60,800.,[(65,640.)])
    assert r.written(1.,1.5,'6/8')!=r.written(1.,1.5,3)
    assert r.written(1.,0,'4/4')==r.written(1.,0,4)
    def case(flag,gap):
        return r.predict(2.,0.,4,[0,1,0,0],flag,gap,event=24)
    examples=[]
    for lag in (8,16):
        plain,active,hidden = [case(v,lag) for v in (0,1,None)]
        assert all(row['source_event']==24-lag for row in (plain,active,hidden))
        assert active['recent_flags']==plain['recent_flags']==hidden['recent_flags']
        assert plain['full']<hidden['full']<active['full']
        assert active['recent']==plain['recent']==hidden['full']==hidden['recent']
        assert active['old']==1 and plain['old']==0 and hidden['old'] is None
        assert all(not row['enabled'] for row in (active,plain,hidden))
        assert hidden['delta_logit']==0. and active['support']['pairs']>0
        assert active==case(1,lag) and active==json.loads(json.dumps(active,allow_nan=False))
        active['support']['pairs']=-1
        assert case(1,lag)['support']['pairs']>0
        examples.append(dict(lag=lag,source_event=hidden['source_event'],plain=plain['full'],
                             active=active['full'],hidden=hidden['full']))
    for bad in (([0],1,7,24),([0],1,65,90),([1],1,8,7),([],1,8,24),([0,1,1,0,0],0,8,24),
                ([0,2],1,8,24),([1],-1,8,24)):
        recent,old,lag,event=bad
        try:
            r.predict(1.,0,4,recent,old,lag,event=event)
        except ValueError:
            continue
        raise AssertionError('Invalid history accepted')
    assert not any(m in sys.modules for m in ('numpy','align','player','observations'))
    return examples


def check():
    from fit import HERE,ROOT,OUT,measure,predictions,save,comparison
    from observations import performed, written, verify
    import returns25 as model
    import numpy as np
    verify()
    report = json.loads((HERE/'measurements.json').read_bytes())
    for name,d in report['hashes'].items():
        assert sha256((ROOT/name).read_bytes()).hexdigest()==d,name
    saved = json.loads((OUT/'rows.json').read_bytes())
    rows,denom=performed()
    for name,raw in [('performed',rows),('staff',written())]:
        training=set()
        for split in ('train','dev','test'):
            clean=[r for r in raw if r['split']==split]
            assert saved[name][split]==clean
            sources={r['work'] for r in clean}
            assert not sources&training
            training.update(sources)
            assert all(8<=r['event']-r['source_event']==r['lag']<=64 for r in clean)
            assert all(len(r['recent'])==4 for r in clean)
    for row in rows:
        assert row['other_take']!=row['take']
        if row['wrong_event'] is not None:
            assert row['wrong_event']!=row['source_event'] and row['event']-row['wrong_event']>=8
    params = report['played']['fit']
    def runtime(r):
        return model.predict(r['duration'],r['beat'],r['meter'],r['recent'],r['old'],r['lag'],event=r['event'])
    for r in rows:
        altered=dict(r,y=1-r['y'],rate=1-r['rate'],other=1,wrong=1)
        assert runtime(r)==runtime(altered)
    with TemporaryDirectory(dir=OUT) as folder:
        for name in ('returns25.py','returns25.json'):
            shutil.copyfile(HERE/name,Path(folder)/name)
        output = check_output([sys.executable,'-IB',str(HERE/'check.py'),'--inside'],cwd=folder)
    # Post-fit diagnostics only. Keep the fitted slope and deployment gates frozen.
    extra={}
    for split in ('dev','test'):
        data=saved['performed'][split]
        pred=predictions(data,params)
        only_players={k:comparison([r for r in data if r['player']!=k],params,True)['gain']
                      for k in sorted(set(r['player'] for r in data))}
        only_positions={k:comparison([r for r in data if r['event']!=k],params,True)['gain']
                        for k in sorted(set(r['event'] for r in data))}
        # Rival at fixed weights. Replace the old cue by the observed base
        # rate of all previous flags except the selected and four recent ones.
        off,on=[predictions([dict(r,old=v) for r in data],params)['full'] for v in (0,1)]
        rate=np.array([r['rate'] for r in data])
        carry=off*(1-rate)+on*rate
        _,index=zip(*[(r['event'],i) for i,r in enumerate(data) if r['other']!=r['old']
                      and r['other'] is not None])
        different=[data[i] for i in index]
        # Unavailable to the player. Explanatory negative control on whether
        # a different take of the same work predicts the cue just as well.
        control=comparison(different,params)['controls']['other_take']
        extra[split]=dict(rate_mix=measure(data,carry),full=measure(data,pred['full']),
                 deleting_one_player=only_players,
                 deleting_one_position=[min(only_positions.values()),max(only_positions.values())],
                 differing_alternate_take=control)
    save(HERE/'checks.json',dict(records=len(rows),examples=json.loads(output),stress=extra))
    print('Passed',len(rows),'observations. Isolated output',output.decode().strip())


if __name__=='__main__':
    if sys.argv[1:]==['--inside']:
        print(json.dumps(isolated(),allow_nan=False))
    else:
        sys.path.insert(0,str(HERE))
        check()
