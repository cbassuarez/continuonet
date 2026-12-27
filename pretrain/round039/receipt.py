"""Reconcile sealed ordinary responses, physical trials, staff and sampler checks."""
from pathlib import Path
from hashlib import sha256
import json,sys,zipfile
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LOCAL=ROOT/'local/round039'
sys.path.insert(0,str(HERE.parent))
from round025.receipt import digest,load

def read(name):return load(HERE/(name+'.json'))
def main(player):
    parent=read('../round038/receipt')['checkpoint']
    current=read('routes')
    info=current['info']
    assert current['prior']==parent['checkpoint'] and current['count']==182
    assert info['entry']=='reader.chains'
    for k in ('entry','wholeScoreLimit','ui','bridge','transportBridge'):
        assert info[k]==parent[k]
    checkpoint=info['checkpoint']
    archive=player.with_suffix('.zip')
    assert player.name==info['source'] and info['model']==digest(archive)
    meta=load(player/'r039/manifest.json')
    assert checkpoint==meta['sha256']==sha256(json.dumps(meta['files'],sort_keys=True).encode()).hexdigest()
    assert meta['parent_zip']==parent['model']
    with zipfile.ZipFile(archive) as z:
        assert json.loads(z.read('r039/manifest.json'))==meta
        assert len(z.namelist())==len(meta['files'])+1==info['members']
        for k,v in meta['files'].items():
            assert sha256(z.read(k)).hexdigest()==digest(player/k)==v
            if k.startswith('r039/'):assert digest(HERE/k[5:])==v
    for check in ('checks','accepted','parity'):
        a,b=[read(prefix+check) for prefix in ('../round038/','')]
        for r,build,base in ((a,parent,'../round038/'),(b,info,'')):
            if check=='checks':
                assert r.pop('model')==build['source'] and r.pop('archive')==build['model']
            else:
                assert r.pop('player')['archive']==build['model']
                if check=='accepted':
                    assert r['passed'] and r.pop('retry_results')==digest(HERE/(base+'parity.json'))
                else:
                    assert not r['passed']
                    err,=r['direct']['failures']
                    assert err['index']==129
                    err['issues'][-1]['changed_ledger_fields'].sort()
        assert a==b
    replay=read('replay')
    assert all(digest(LOCAL/('replay-'+k+'.json'))==v for k,v in replay['pins'].items())
    assert len(replay['changed'])==8
    assert sum(r['requests'] for r in replay['summary'].values())==288
    assert sum(r['trial']-r['ordinary'] for r in replay['summary'].values())==9
    guard=read('guard/results')
    assert guard['candidate']==player.name and guard['summary']['declined_tests']==54
    assert guard['summary']['corrected']==6
    transfer=read('transfer/results')
    assert not transfer['errors'] and len(transfer['changed'])==9
    assert transfer['pins']['round039/'+player.name]['archive']==info['model']
    assert transfer['pins']['panel']==digest(HERE/'transfer/panel.json')
    test=transfer['overall']
    assert (test['old']['all_correct'],test['new']['all_correct'])==(66,75)
    assert (test['old']['correct'],test['new']['correct'])==(243,256)
    restore=read('transfer/restore')['counts']
    assert restore['attacks']==[940,851,859] and restore['played']==4
    flow=read('continuity')
    assert flow['cases']==17 and flow['same']
    for name,entry in flow['players'].items():
        assert digest(LOCAL/('transport-'+name+'.json'))==entry['evidence']
    activity=read('activity/results')['overall']
    assert activity['requests']==len(transfer['changed'])+len(replay['changed'])
    played=activity['whole']['reading_changes']
    assert (played['old']['right'],played['new']['right'])==(1664,1515)
    for k,amount in [('first_arrival',64),('later_clean_arrival',24),('later_failed_arrival',12)]:
        assert activity['slots'][k]['new']['nonbasic']==0
        assert activity['slots'][k]['old']['nonbasic']==amount
    selection=read('selection/results')
    assert selection['model']==info['model'] and selection['script']==digest(HERE/'selection/measure.py')
    assert selection['summary']['first']['lost']==4 and selection['summary']['faults']['lost']==1
    folder=LOCAL/('takes-'+player.name)
    takes=read('takes')
    sound=read('sound')
    worker=read('worker')
    assert worker['session']==info['session']
    for content in (worker,sound,takes,load(folder/'links.json'),load(LOCAL/'links.json')):
        assert content['checkpoint']==checkpoint
    assert sound['method']=='serial triplicates'
    assert len(sound['gestures'])==len(worker['cases'])==len(takes['probes'])==6
    assert sorted(sound['codec'])==sorted(takes['cases']) and len(takes['cases'])==12
    for name,row in takes['cases'].items():
        assert row['sha256']==digest(folder/(name+'.mid'))
        if name.endswith('-after'):
            w=worker['cases'][name]
            assert (w['notes'],w['midi'],w['seed'])==(row['contacts'],row['sha256'],row['seed'])
    for a,b,slot,offset,span,instrument in takes['probes']:
        g,=[x for x in sound['gestures'] if (x['a'],x['b'])==(a,b)]
        assert g.get('instrument','harpsichord')==instrument
        assert g['pre']<1e-5 and g['peak']>max(.001,100*g['nullPeak'])
        assert g['start']<takes['changes'][b]['times'][2]<g['start']+span
        assert takes['changes'][b]['position']==slot
    result=dict(checkpoint=info,comparisons=6,contacts=load(folder/'links.json')['notes'],historical_links=170,
                original_seed=read('accepted')['passed'],retry='same change as R038',prior=replay['summary'],
                transfer=test,restoration=restore,continuity=flow['summary'],guards=guard['summary'])
    result['activity']=played
    result['fewer_reservations']=selection['summary']
    result['hashes']={k:digest(HERE/k) for k in ['PLAN.md','trial.py','hold39.py','build.py','pilot.json',
        'replay.py','replay.json','continuity.py','continuity.json','auditions.py','links.mjs','routes.mjs',
        'receipt.py','guard/results.json','transfer/results.json','transfer/restore.json','checks.json',
        'selection/results.json','activity/results.json','failures/results.json','octave/results.json','accepted.json','parity.json','takes.json','worker.json','routes.json','sound.json']}
    (HERE/'receipt.json').write_text(json.dumps(result,indent=1)+'\n')
    print(result['contacts'],test['new']['all_correct'],result['continuity'])
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
