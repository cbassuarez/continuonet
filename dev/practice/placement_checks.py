"""Counterfactual placement, withdrawal and slower stable bass checks."""
from copy import deepcopy
from hashlib import sha256
from unittest.mock import patch
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from placement_panel import audit, pair, DEST, exercises, preview


def check_logic(api):
    route=api['placement']
    source=audit.STUDY/'cell_timing.json'
    report=json.loads((audit.STUDY/'cell_timing_report.json').read_bytes())
    table=route.open120.cells()
    assert sha256(source.read_bytes()).hexdigest()==report['weights']
    assert table==json.loads(source.read_bytes()) and report['phase_eligible']
    def choices(meter,start,left,total=960):
        return [x for x,_ in route.placements(table,meter,start,total,left)]
    four=(4,4)
    assert not choices(four,960,720)                 # preserve a beat-aligned dotted eighth
    assert choices(four,480,720)==[480]            # displacement changes the evidence
    assert choices(four,720,480)==[240]            # place the return on beat two
    assert not choices(four,2880,480)              # next bar is outside this inference
    assert not choices((3,2),480,720)
    assert not choices((12,8),480,720)
    assert choices((6,8),0,480,1440)==[960]
    assert choices((6,8),960,960,1440)==[480]
    print('score support and phase controls verified',flush=True)


def rollback(api):
    route=api['placement']
    config=next(exercises())
    accepted=[]
    real=route.preserves
    def inspect(x,y,move):
        assert real(x,y,move)
        z=deepcopy(y)
        z['trajectory'][0]['mpb']+=1
        assert not real(x,z,move)
        z=deepcopy(y)
        z['fingering']['assignments'][-1]['finger']=0
        assert not real(x,z,move)
        accepted.append(move)
        return False
    with patch.object(route,'preserves',inspect):
        assert not pair(api,config)['changed']
    assert len(accepted)==1
    print('finger, clock and refusal controls verified',flush=True)
    for k,v in [('light',[1]),('hands',[[1,0,1,'solo']]),('silent',[1]),('instrument','organ')]:
        cfg={**config,k:v}
        native=api['reader'].chains
        with patch.object(api['reader'],'chains',native.__wrapped__):
            x=json.loads(api['realize'](json.dumps(cfg)))
        with patch.object(route,'proposals',side_effect=AssertionError('masked placement')):
            y=json.loads(api['realize'](json.dumps(cfg)))
        assert 'error' not in x and x==y,(k,x.get('error'))
        print('unchanged',k,flush=True)


def slower(api,out):
    results=[]
    for seed in range(73512,73528):
        for spec in list(exercises())[:2]:
            c=dict(spec,seed=seed,florid=.75,bpm=38 if spec['meter']==4 else 72)
            try:
                r=pair(api,c)
            except ValueError as exc:
                r=dict(cfg=c,status='unavailable',error=str(exc))
            print(seed,c['meter'],r['status'],r.get('logs',[])[-1:] if r.get('changed') else r.get('error',''),flush=True)
            results.append(r)
            (out/'slower.json').write_text(json.dumps(results,allow_nan=False)+'\n')


if __name__=='__main__':
    assert __debug__ and preview.PLACEMENT
    api,meta=audit.load(None)
    check_logic(api)
    rollback(api)
    out=DEST/meta['session'][:12]
    out.mkdir(exist_ok=True,parents=True)
    slower(api,out)
