"""Verify meter contrasts, real player trace preservation, and frozen experiment identities."""
import argparse
import copy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import meter22 as m

HERE = Path(__file__).resolve().parent


def sixteenths(meter):
    n,d = map(int,meter.split('/'))
    return [m.pulse(n,d,j*.25) for j in range(int(16*n/d))]


def positions():
    result = {}
    for sig,beats in {'3/4':[0,4,8], '6/8':[0,6], '3/2':[0,8,16], '12/8':[0,6,12,18],
                      '4/4':[0,4,8,12], '2/2':[0,8], '3/8':[0,2,4], '9/8':[0,6,12],
                      '6/4':[0,12]}.items():
        rows = sixteenths(sig)
        assert [j for j,r in enumerate(rows) if r['strength'] in ('downbeat','pulse','secondary')] == beats
        assert sum(r['accent'] for r in rows)==1
        result[sig]=dict(pulse_q=rows[0]['pulse_q'],group=rows[0]['group'],pulse_sixteenths=beats)
    assert sixteenths('3/4')[6]['strength']=='subdivision'
    assert sixteenths('6/8')[6]['strength']=='pulse'
    assert sixteenths('2/2')[8]['strength']=='pulse'
    assert sixteenths('4/4')[8]['strength']=='secondary'
    assert m.signature({'meter':3})==(3,4,'quarter_count')
    try:
        m.signature({'meter':4,'time_signature':[6,8]})
    except ValueError:
        pass
    else:
        raise AssertionError('Unresolved period mismatch')
    return result


def endings():
    bass=[[48 if j%4==0 else 43,j,1,1] for j in range(8)]
    p=dict(meter=4,bass=bass,structure=[dict(event=j,part=0,t=j,cycle=j//4,beat=j%4) for j in range(8)])
    r = m.describe(p)
    assert [q['phase'] for q in r]==['continuing','preparation','approach','arrival']*2
    assert [q['ending'] for q in r]==['inside']+['turnaround']*3+['inside']+['stop']*3
    assert not any(q['kind'] for q in r)
    p['cadential']=dict(cadences=[dict(arrival=4,kind='authentic',level='turnaround')])
    r=m.describe(p)
    assert r[3]['ending']==r[3]['boundary_after']=='turnaround'
    assert r[3]['phase']=='approach' and r[4]['phase']=='arrival'
    assert r[3]['to_goal_q']==1 and r[4]['cycle']==1 and r[7]['ending']=='stop'
    # Multiple figure slots over the same written bass. A later resolving slot has its own offset.
    p['structure'].insert(2,dict(event=1,part=1,t=1.5,cycle=0,beat=1.5))
    p['cadential']=dict(cadences=[dict(arrival=2,kind='local',level='internal'),
                                 dict(arrival=5,kind='authentic',level='turnaround')])
    base = copy.deepcopy(p)
    r=m.describe(p)
    assert p==base and len(r)==8 and r[1]['ending']=='inside' and r[1]['kind']=='local'
    assert r[1]['to_goal_q']==.5 and r[1]['goal_part']==1 and r[4]['kind']=='authentic'
    assert m.describe(p | {'actions':[{'m':99}], 'trajectory':[]})==r
    json.dumps(r,allow_nan=False)
    return True


def real_player(trial):
    code = r'''
import sys,os,json
sys.path[:0]=[os.getcwd(),sys.argv[1]]
import reader, meter22 as m
result={}
for sig in ('3/4','6/8','3/2','12/8','2/2'):
    n,d=map(int,sig.split('/'))
    half=n*2/d
    text=f'C3*{half} F3*{half} | G3*{half} C3*{half}'
    p=reader.continuo(text,key='C',meter=sig,bpm=76,instrument='harpsichord',passes=2,seed=71102,
                      placement='free',timing='micro',closing='key')
    before=reader.verified06(p)
    rows=m.describe(p)
    assert len(rows)==8 and all(r['meter']==sig for r in rows)
    assert rows[3]['boundary_after']=='turnaround' and rows[7]['boundary_after']=='stop'
    assert rows[3]['ending']=='turnaround' and rows[7]['ending']=='stop'
    assert rows[2]['phase']=='approach' and rows[6]['phase']=='approach'
    assert rows[1]['phase']=='preparation' and rows[5]['phase']=='preparation'
    assert before==reader.verified06(p)
    result[sig]={'sha256':p['mr06']['sha256'],'at_half_bar':rows[1]['strength'],
                 'pulse_q':rows[1]['pulse_q'],'first':rows[3]['ending'],'second':rows[7]['ending']}
print(json.dumps(result,allow_nan=False))
'''
    job=subprocess.run([sys.executable,'-IB','-c',code,str(HERE)],cwd=trial,
                       stdout=subprocess.PIPE,text=True,check=True,timeout=90)
    return json.loads(job.stdout)


def experiment(datasets):
    fit=json.loads((HERE/'fit.json').read_text())
    res=json.loads((HERE/'results.json').read_text())
    h=lambda path:sha256((HERE/path).read_bytes()).hexdigest()
    assert res['fit_sha256']==h('fit.json') and fit['code']==h('fit_meter.py')
    assert fit['plan_sha256']==h('PLAN.md')
    refs = fit['source'] | {'test':res['test_source']}
    groups=set()
    for source in refs.values():
        assert groups.isdisjoint(source['groups'])
        groups.update(source['groups'])
        assert all(h(HERE.parents[2]/name)==sha for name,sha in source['code'].items())
    if datasets:
        import fit_meter as f
        for split in refs:
            d=f.data(split)
            assert d['audit']==refs[split]
            for name,model in fit['models'].items():
                z=f.predict(model,d)
                loss=float(d['w']@f.logloss(z,d))
                assert abs(loss-res[split][name]['all']['nll'])<1.e-10
    return dict(groups=len(groups),observations=sum(x['observations'] for x in refs.values()),
                replayed=bool(datasets))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',action='store_true')
    parser.add_argument('--trial',type=Path)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    report=dict(pulses=positions(),endings=endings(),experiment=experiment(args.data))
    if args.trial:
        report['playback']=real_player(args.trial)
    if args.output:
        args.output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))
