"""Reconcile native and browser playback with the reader and all negative controls."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
import sys,json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.receipt import verify,load,digest
from round025.receipt import LOCAL


def main(player):
    def read(n):return load(HERE/(n+'.json'))
    t,r,c,s,g,edited=[read(f) for f in ('takes','results','continuity','listen/results','guards','edits/results')]
    summary=verify(player,HERE,worker_count=t['workerCount'])
    info=summary['checkpoint']
    uid=info['checkpoint']
    # Keep the two triplicate reports. Only the predeclared repeated pair can
    # differ in the consolidated panel, with the same unrounded thresholds.
    sound,first,isolated,retest=map(read,('sound','first-sampler','noise','listen/repeat'))
    assert sound['retest']==retest and retest['passed'] and info['session']==retest['session']
    assert retest['schedule']=='ABBABAAB'*4 and retest['prefixContacts']==83
    pulse=retest['pulse']
    assert pulse['a']=='history-pulse-short' and pulse['b']=='history-pulse-full'
    assert len(pulse['rawPre'])==16 and len(pulse['sameA'])==len(pulse['sameB'])==15
    assert all(uid==p['checkpoint'] for p in (retest,first,isolated))
    assert sound['contrasts']==isolated['contrasts']
    assert sorted(sound['codec'])==sorted(first['codec'])==sorted(isolated['codec'])
    assert len(sound['gestures'])==len(first['gestures'])==len(isolated['gestures'])==52
    def ok(row):return row['pre']<1e-5 and row['peak']>.001 and row['peak']>100*row['nullPeak']
    for a,b,actual in zip(first['gestures'],isolated['gestures'],sound['gestures'],strict=True):
        assert all(a[k]==b[k]==actual[k] for k in ('a','b','start','span'))
        if a['a']==pulse['a']:
            assert [a,b]==retest['original'] and actual==pulse
        else:
            assert b==actual and ok(a)
        assert ok(actual)
    summary['repeat']=dict(pair=[pulse['a'],pulse['b']],raw_pre=[r['pre'] for r in retest['original']],
        pre=pulse['pre'],peak=pulse['peak'],replay=max(pulse['sameA']+pulse['sameB']))
    assert s['passed'] and info['session']==s['session']
    assert uid==t['checkpoint']==s['checkpoint']==g['checkpoint']==r['checkpoint']==edited['pins']['player']
    assert r['archive']==info['model']==c['archive']
    assert len(g['concurrent'])==15 and len(g['refused'])==16
    assert len(edited['fixes'])==5 and edited['max_drift_s']<1e-8
    assert info['transportBridge']==edited['pins']['bridge']
    assert read('worker')['cases']==read('../round029/worker')['cases']
    for name,case in read('../round029/takes')['cases'].items():
        new=t['cases'][name]
        assert case['sha256']==new['sha256'] and case.get('schedule')==new.get('schedule')
    for f in ('PLAN.md','stream.py','cues/pairs.json','cues/controls.json'):
        assert digest(HERE/f)+'  pretrain/round030/'+f in (HERE/'screen.sha256').read_text().splitlines()
    panel={8:Counter(),16:Counter()}
    for test in r['panels']:
        capture=player.parent/(test['key']+'.json')
        assert digest(capture)==test['sha256']
        raw=load(capture)
        assert raw['source']==digest(HERE/'stream.py') and raw['plan']==digest(HERE/'PLAN.md')
        assert test['counts']==Counter(row['status'] for row in raw['rows'])
        if test['key'].endswith('cue'):
            assert [row['seed'] for row in raw['rows']]==list(range(320001,320097))
            panel[test['lag']].update(test['counts'])
    assert all(sum(v.values())==768 for v in panel.values())
    matches={row['name']:row for row in r['targets'] if row['status']=='distinct'}
    assert len(matches)==len(t['memoryPairs'])==len(s['pairs'])==6
    assert Counter(row['status'] for row in r['targets'])==r['statuses']
    assert len(t['cases'])==129
    actual=read('route')
    assert actual['session']==s['session']
    assert set(actual['probes'])==set(s['cases'])=={k for p in s['pairs'] for k in p['ids']}
    for pair in s['pairs']:
        title=pair['name']
        x=matches[title]
        assert pair['passed'] and x['ids']==pair['ids']
        assert pair['contacts']['flags']==[0,1]
        assert set(x['controls'])=={'cue-muted','recent','prior-muted','timing'}
        assert all(v['status']=='offered' for v in x['controls'].values())
        for label in ('targetSound','cueSound'):
            test=pair[label]
            assert test['prefix']<1.e-5 and test['peak']>.001 and test['peak']>100*test['control']
            assert all(u>.0001 for u in test['rms'])
        for tag in x['ids']:
            route=actual['probes'][tag]
            assert route['round']==1+x['lag']//4 and route['local']==1
            assert route['total']==t['cases'][tag]['contacts']
            assert route['drawn'] and route['scheduled']>=route['expectedThrough']
            assert abs(route['bass']-x['arrival_s'])<=.002501
    live=read('live')
    assert live['session']==s['session'] and live['capture']==digest(player.parent/'live.json')
    assert load(player.parent/'live.json')['passed']
    for name,case in live['cases'].items():
        assert case['rms_floor']>.001 and case['max_lag']<.4 and case['max_error_s']<1.e-8
        assert case['midi']==digest(player.parent/(name+'-worker.mid'))
    summary.update(statuses=r['statuses'],counts=panel,continuous=c['panels'],routes=sorted(actual['probes']),
        edited=dict(accepted=edited['accepted'],refused=len(edited['declined']),restored=len(edited['fixes'])),
        live={k:{f:x for f,x in v.items() if f not in ('url','stages')} for k,v in live['cases'].items()},
        sources={k:digest(HERE/(k+'.json')) for k in ('guards','takes','live','listen/results','route','results',
            'continuity','edits/results','checks','worker','parity','sound','first-sampler','noise','listen/repeat',
            'cues/pairs','cues/controls','power/gates','power/acord','power/post')})
    (HERE/'receipt.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(player.name,summary['saved'],summary['contacts'],summary['statuses'])
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
