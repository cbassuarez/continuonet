"""Reconcile sealed ordinary responses, physical trials, staff and sampler checks."""
from pathlib import Path
from hashlib import sha256
import json,sys,zipfile
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LOCAL=ROOT/'local/round040'
sys.path.insert(0,str(HERE.parent))
from round025.receipt import digest,load

def read(name):return load(HERE/(name+'.json'))
def main(player):
    parent=read('../round039/receipt')['checkpoint']
    current=read('routes')
    info=current['info']
    assert current['prior']==parent['checkpoint'] and current['count']==194
    assert info['entry']=='reader.chains'
    for k in ('entry','wholeScoreLimit','ui','bridge','transportBridge'):
        assert info[k]==parent[k]
    checkpoint=info['checkpoint']
    archive=player.with_suffix('.zip')
    assert player.name==info['source'] and info['model']==digest(archive)
    meta=load(player/'r040/manifest.json')
    assert checkpoint==meta['sha256']==sha256(json.dumps(meta['files'],sort_keys=True).encode()).hexdigest()
    assert meta['parent_zip']==parent['model']
    with zipfile.ZipFile(archive) as z:
        assert json.loads(z.read('r040/manifest.json'))==meta
        assert len(z.namelist())==len(meta['files'])+1==info['members']
        for k,v in meta['files'].items():
            assert sha256(z.read(k)).hexdigest()==digest(player/k)==v
            if k.startswith('r040/'):assert digest(HERE/k[5:])==v
    for check in ('checks','accepted','parity'):
        a,b=[read(prefix+check) for prefix in ('../round039/','')]
        for r,build,base in ((a,parent,'../round039/'),(b,info,'')):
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
        if name.startswith('return-'):
            w=worker['cases'][name]
            assert (w['notes'],w['midi'],w['seed'])==(row['contacts'],row['sha256'],row['seed'])
    for a,b,slot,offset,span,instrument in takes['probes']:
        g,=[x for x in sound['gestures'] if (x['a'],x['b'])==(a,b)]
        assert g.get('instrument','harpsichord')==instrument
        assert g['pre']<1e-5 and g['peak']>max(.001,100*g['nullPeak'])
        assert g['start']<takes['changes'][b]['times'][1][0]<g['start']+span
        assert takes['changes'][b]['position']==slot
    trial=read('replay')
    candidates=read('hearing')
    assert trial['archive']==candidates['archive']==info['model']
    assert trial['method']==digest(HERE/'replay.py') and trial['rows']==digest(LOCAL/'installed.json')
    assert candidates['method']==digest(HERE/'hearing.py')
    assert candidates['fixed']==digest(HERE/'intent/fixed.csv')
    identity=lambda r:(r['panel'],r['index'],r['slot'],r['role'])
    assert {identity(r):r['midi'] for r in trial['changed']}=={
        identity(r):r['sha256'] for r in candidates['rows'] if 'sha256' in r}
    assert trial['summary']['requests']==384 and trial['summary']['changed']==17
    transfer=read('transfer/results')
    pins=transfer['pins']
    assert pins['candidate']==info['model'] and pins['archive']==parent['model']
    assert pins['lock']==digest(HERE/'LOCK.md') and pins['panel']==digest(HERE/'transfer/panel.json')
    assert pins['candidate_results']==digest(LOCAL/'transfer'/(info['source']+'.json'))
    test=transfer['overall']
    assert test['requests']==128 and test['played']==5 and test['unchanged']==123
    assert test['literal_ms']==3 and test['literal_ms_misses']==[7,18]
    assert test['unmarked_changes']==test['new_incomplete']==0
    assert sum(r['complete'] for r in transfer['by_phase'].values())==test['correct_joins']==295
    seen={(r.get('panel','round040'),r['index']):r for r in trial['changed']+transfer['changed']}
    for name,entry in takes['cases'].items():
        row=seen[f"round{entry['panel']:03}",entry['index']]
        assert entry['sha256']==row['midi' if name.startswith('return-') else 'reference']
    flow=read('continuity')
    assert flow['same'] and flow['cases']==len(seen)==22
    assert flow['script']==digest(HERE/'continuity.py')
    assert len({r['evidence'] for r in flow['players'].values()})==1
    guard=read('guard/results')
    assert guard['archive']==info['checkpoint'] and sum(guard['tamper'].values())==187
    assert guard['replayed']==8
    result=dict(checkpoint=info,comparisons=6,contacts=load(folder/'links.json')['notes'],historical_links=182,
                original_seed=read('accepted')['passed'],retry='same change as R039',prior=trial['summary'],
                transfer=test,strict_timing=False,continuity=flow['summary'],hearing=candidates['summary'],
                tamper=sum(guard['tamper'].values()),repeat=guard['replayed'])
    result['hashes']={k:digest(HERE/k) for k in ['PLAN.md','LOCK.md','build.py','return40.py','checks.json',
        'replay.py','replay.json','continuity.py','continuity.json','auditions.py','links.mjs','routes.mjs',
        'receipt.py','guard/results.json','transfer/results.json','intent/results.json','intent/fixed.json',
        'hearing.py','hearing.json','phrasing/results.json','accepted.json','parity.json','takes.json',
        'worker.json','routes.json','sound.json']}
    (HERE/'receipt.json').write_text(json.dumps(result,indent=1)+'\n')
    print(result['contacts'],test['played'],test['literal_ms'],result['continuity'])
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
