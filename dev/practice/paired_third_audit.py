"""Verify the exact two hands and count room exposure independently of ranking."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parents[1]/'pretrain/instrument_practice')]
from paired_third_check import OUT,PANEL,ARMS,inputs,digest,save
import balance_compare
from exchange_cases import estimate,aggregate,effects
import fade_transfer
import forecast


def check(base,trial,method):
    # The proposal pool uses the same room eligibility for all arms. The
    # extra timing choice is evaluated separately from the left-hand touch.
    arm=deepcopy(trial)
    for event in arm['events']:
        assert event['method']==('room' if event['status']=='pool' else method)
        event['method']=method
    issued=[v for v in arm['events'] if v['status']=='issued']
    expected=deepcopy(base)
    moved=False
    if issued and 'third' in issued[0]['offer']:
        moved=True
        assert method=='pair'
        o=issued[0]['offer']
        i=o['slot']
        assert i<base['stop'] and i!=base['sixth']
        t,m,g,prev=o['third']
        again=o['again']
        assert o['start']<=prev<t-g<t and prev<again-g<again<o['end']
        assert 0<abs(t-again)<=480 and m%12==base['roles']['third']
        at=lambda u:base['bass'][i]+(u-o['start'])/960*base['tempo'][i]*1e-6
        assert abs(at(t)-at(again))<=.4 and at(again)-at(prev)>=.485
        assert at(again-g)-at(prev)>=.20 and at(again)-at(again-g)>=.049
        assert any(n['hand']=='R' and n['m']!=m and n['tick']<=min(o['up'],again-g)
                   and n['end']>again for n in trial['contacts'])
        for field,key in (('contacts','m'),('fingers','pitch')):
            rows={n['tick']:n for n in expected[field] if n[key]==m and n['hand']=='R'}
            assert rows[prev]['end']==t-g and again not in rows
            assert rows[t]['end']>again and at(rows[t]['end'])-at(again)>=.22
            rows[prev]['end']=again-g
            rows[t]['tick']=again
            if field=='contacts':
                assert rows[t]['kind']=='place'
                rows[prev]['off']=at(again-g)
                rows[t]['on']=at(again)
            else:
                assert rows[t]['finger']==rows[prev]['finger']
                assert not any('transfer' in r for r in (rows[prev],rows[t]))
            for source in (expected,arm):
                source[field].sort(key=lambda n:(n['tick'],n['hand'],n[key]))
    r=fade_transfer.check(expected,arm,method)
    r['moved']=moved
    assert not r['failures'],(base['name'],r)
    return r


def compare(prefix):
    assert re.fullmatch('[0-9a-f]{12}',prefix)
    dest=OUT/prefix
    tests=inputs()
    runs={}
    for method in ARMS:
        rec=json.loads((dest/(method+'.json')).read_bytes())
        assert rec['panel']==PANEL and rec['session'].startswith(prefix) and rec['method']==method
        for row,t in zip(rec['rows'],tests,strict=True):
            assert all(row[k]==v for k,v in t.items())
            if 'error' not in row:
                assert row['verified']==len(row['contacts'])==len(row['fingers'])
                assert digest([[c[k] for k in ('m','on','off','tag')] for c in row['contacts']])==row['wireSHA256']
        runs[method]=rec
    assert len({r['resources'] for r in runs.values()})==1
    env,bank=balance_compare.mapped()
    report=dict(session=runs['off']['session'],bank=bank,panel=PANEL,
                units='seconds at midpoints, 25 ms bins on the full tonic span',arms={})
    for method,source in [('room','off'),('pair','off'),('pair','room')]:
        rows=[];samples=[]
        for b,control,trial in zip(runs['off']['rows'],runs[source]['rows'],runs[method]['rows'],strict=True):
            row=check(b,trial,method)
            rows.append(row)
            if 'error' in row or control['wireSHA256']==trial['wireSHA256']:continue
            target={'name':b['name'],'moved':row['moved']}
            for engine in ('room','dry'):
                with patch.object(forecast.room,'power',forecast.power):
                    target[engine]=effects(estimate(control,engine,env),estimate(trial,engine,env))
            samples.append(target)
        totals=aggregate(samples)
        counts=Counter(e['status'] for r in rows for e in r['events'])
        offers={k:sum(p.get(k,0) for r in rows for p in r['pools'])
                for k in ('count','eligible','pairs','acceptedPairs')}
        arm=method+'-vs-'+source
        print(arm,counts,offers,[s['name'] for s in samples],{k:v['net'] for k,v in totals.get('room',{}).items()})
        report['arms'][arm]=dict(stats=counts,offers=offers,rows=rows,changed=samples,totals=totals,
                                 failures=[r['name'] for r in rows if 'error' in r])
    save(dest/'audit.json',report)


if __name__=='__main__':compare(sys.argv[1])
