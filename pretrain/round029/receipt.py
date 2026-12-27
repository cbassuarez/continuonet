"""Reconcile the archive, both held controls, native joins and actual live jobs."""
from pathlib import Path
from hashlib import sha256
import json,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from round025.receipt import verify,load,digest

def main(player):
    def read(name):return load(HERE/(name+'.json'))
    bank=read('takes')
    result=verify(player,HERE,worker_count=bank['workerCount'])
    previous=read('../round028/takes')
    assert {k:bank['cases'][k] for k in previous['cases']}==previous['cases']
    assert len(bank['cases'])==117 and result['saved']==117
    assert read('worker')['cases']==read('../round028/worker')['cases']
    route=read('route')
    assert route['session']==result['checkpoint']['session'] and len(route['probes'])==17
    for name in set(bank['cases'])-set(previous['cases']):
        t=bank['cases'][name]
        assert len(t['parts'])==3 and t['contacts']==t['audit']['events']
        assert t['audit']['max_error_s']<1e-8
        played=route['probes'][name]
        assert (played['round'],played['local'],played['shownBass'])==(2,3,43)
        assert abs(played['bass']-t['parts'][1]['arrival'])<.002501
    seal=player.name[7:]
    last=read('audit/'+seal+'-history')
    assert not last['issues'] and len(last['fixtures'])==30
    replay=read('audit/'+seal)['all']['joined']
    assert replay['counts']['no_written_faults_and_verified']==38
    assert replay['motions']['all']==replay['motions']['exact']==39
    result['earlier']=replay
    live=read('live')
    assert live['session']==route['session']
    capture=load(player.parent/'live.json')
    assert capture['passed'] and digest(player.parent/'live.json')==live['capture']
    for name,r in live['cases'].items():
        a=capture['checks'][name]
        assert a['passed'] and a['samplerError']<1e-8 and r['max_error_s']<1e-8
        assert r['rms_floor']>.001 and r['max_lag']<.4 and r['events']==len(a['scheduled'])
        assert r['midi']==digest(player.parent/(name+'-worker.mid'))
    result['live']={k:{x:y for x,y in r.items() if x not in ('url','stages')} for k,r in live['cases'].items()}
    result['panels']={}
    for source,output in (('frozen','chains'),('confirm','confirm-results'),('verify','verify-results')):
        a=read(output)
        assert a['checkpoint']==result['checkpoint']['checkpoint']
        assert a['archive']==result['checkpoint']['model'] and a['frozen']==digest(HERE/(source+'.json'))
        for board in ('harpsichord','organ'):
            arms=a['groups'][board]
            assert arms['planned']['complete']>arms['fingers']['complete']>=arms['direct']['complete']
        for r in a['rows']:
            assert all(not any(t.get('faults',[])) for t in r['planned'])
        result['panels'][source]=dict(totals=a['groups']['all'],durations=read('overlap')['results'][source]['summary'])
    rival=read('rival/results')
    assert rival['pins']['archive']==a['archive'] and rival['pins']['panel']==a['frozen']
    result['sameIncoming']=rival['matched']['same_incoming']
    assert result['sameIncoming']['planner']['accepted']==60 and result['sameIncoming']['rival']['accepted']==28
    result['inputs']={f:digest(HERE/f) for f in ('takes.json','worker.json','live.json','parity.json','checks.json',
        'route.json','sound.json','overlap.json','chains.json','confirm-results.json','verify-results.json',
        'contact/results.json','rival/results.json','prepare/results.json','../../dev/sequence.py','../../dev/serve.py')}
    (HERE/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    print(seal,result['saved'],result['contacts'],result['worker'],result['contrasts'])
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
