"""Reconcile sealed ordinary responses, physical trials, staff and sampler checks."""
from pathlib import Path
from hashlib import sha256
import json,sys,zipfile
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LOCAL=ROOT/'local/round041'
sys.path.insert(0,str(HERE.parent))
from round025.receipt import digest,load

def read(name):return load(HERE/(name+'.json'))
def main(player):
    parent=read('../round040/receipt')['checkpoint']
    current=read('routes')
    info=current['info']
    assert current['prior']==parent['checkpoint'] and current['count']==202
    assert info['entry']=='reader.chains'
    for k in ('entry','wholeScoreLimit','ui','bridge','transportBridge'):
        assert info[k]==parent[k]
    checkpoint=info['checkpoint']
    archive=player.with_suffix('.zip')
    assert player.name==info['source'] and info['model']==digest(archive)
    meta=load(player/'r041/manifest.json')
    assert checkpoint==meta['sha256']==sha256(json.dumps(meta['files'],sort_keys=True).encode()).hexdigest()
    assert meta['parent_zip']==parent['model']
    with zipfile.ZipFile(archive) as z:
        assert json.loads(z.read('r041/manifest.json'))==meta
        assert len(z.namelist())==len(meta['files'])+1==info['members']
        for k,v in meta['files'].items():
            assert sha256(z.read(k)).hexdigest()==digest(player/k)==v
            if k.startswith('r041/'):assert digest(HERE/k[5:])==v
    for check in ('checks','accepted','parity'):
        a,b=[read(prefix+check) for prefix in ('../round040/','')]
        for r,build,base in ((a,parent,'../round040/'),(b,info,'')):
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
    assert len(sound['gestures'])==len(worker['cases'])==len(takes['probes'])==4
    assert sorted(sound['codec'])==sorted(takes['cases']) and len(takes['cases'])==8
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
    prior=read('../round040/replay')
    trial=read('comparison')
    assert trial['archive']==info['model'] and trial['script']==digest(HERE/'comparison.py')
    assert trial['rows']==digest(LOCAL/'observed41.json')
    summary=trial['summary']
    assert (summary['requests'],summary['played'],summary['adjusted'])==(384,17,3)
    assert summary['min_joint']>=150 and summary['min_final']>=100
    assert {(r['panel'],r['index'],r['earlier']) for r in trial['changed']}=={
        (r['panel'],r['index'],r['midi']) for r in prior['changed']}
    transfer=read('transfer/results')
    pins=transfer['pins']
    assert pins['r041']==info['model'] and pins['player']==player.name
    assert pins['panel']==digest(HERE.parent/'round040/transfer/panel.json')
    assert pins['received']==digest(LOCAL/'transfer'/(player.name+'.json'))
    assert pins['audit']==digest(HERE/'transfer/check41.py') and pins['capture']==digest(HERE/'transfer/run41.py')
    test=transfer['overall']
    assert (test['requests'],test['played'],test['extra'])==(128,5,14)
    assert test['previous_selection_changed']==[] and test['timing_only_same_actions']==128
    assert test['complete']==111 and test['complete_joins']==295
    for row in transfer['changed']:
        assert row['settling_numerator']>=150*row['denominator_per_ms']
        assert row['return_numerator']>=100*row['denominator_per_ms']
        assert row['settled_ms']>=150 and row['final_ms']>=100
    seen={(r['panel'],r['index']):r for r in trial['changed']}
    refs={(r['panel'],r['index']):r['reference'] for r in prior['changed']}
    for r in transfer['changed']:
        seen['round040',r['index']]=r
        refs['round040',r['index']]=r['reference']
    for name,entry in takes['cases'].items():
        tag=(f"round{entry['panel']:03}",entry['index'])
        assert entry['sha256']==(seen[tag]['midi'] if name.startswith('return-') else refs[tag])
    flow=read('continuity')
    assert flow['same'] and flow['cases']==len(seen)==22 and flow['archive']==info['model']
    assert flow['script']==digest(HERE/'continuity.py')
    assert flow['reference']==digest(HERE.parent/'round040/continuity.json')
    assert flow['evidence']==digest(LOCAL/('transport-'+player.name+'.json'))
    guard=read('guard/results')
    assert guard['archive']==info['model'] and sum(guard['tamper'].values())==112
    assert guard['script']==digest(HERE/'guard/check.py') and len(guard['repeated'])==5
    import wave
    excerpts=read('excerpts')
    assert excerpts['checkpoint']==checkpoint and len(excerpts['windows'])==5
    for name, clip in excerpts['files'].items():
        path=LOCAL/(name+'.wav')
        assert digest(path)==clip['sha256']
        with wave.open(str(path)) as audio:
            assert audio.getnchannels()==audio.getsampwidth()==2 and audio.getframerate()==44100
            assert abs(audio.getnframes()/44100-clip['duration'])<.00051
    for pair in excerpts['windows']:
        assert pair['plain']<pair['recovered']<pair['lift']
        assert pair['pre']<.0001 and pair['during']>.001
        if pair['name'].startswith('r040-'):
            original=read('../round040/takes')['cases']['return-'+pair['name']]
            row=seen[f"round{original['panel']:03}",original['index']]
            assert row['midi']==original['sha256']
    result=dict(checkpoint=info,comparisons=4,contacts=load(folder/'links.json')['notes'],historical_links=194,
                original_seed=read('accepted')['passed'],retry='same change as R040',exposed=summary,
                transfer=test,strict_timing=True,continuity=flow['summary'],
                tamper=sum(guard['tamper'].values()),repeat=len(guard['repeated']))
    files=['PLAN.md','build.py','listen41.py','checks.json','comparison.py','comparison.json','continuity.py',
           'continuity.json','auditions.py','links.mjs','routes.mjs','receipt.py','guard/results.json',
           'transfer/results.json','accepted.json','parity.json','takes.json','worker.json','routes.json','sound.json','excerpts.json','excerpts.mjs']
    result['hashes']={k:digest(HERE/k) for k in files}
    (HERE/'receipt.json').write_text(json.dumps(result,indent=1)+'\n')
    print(result['contacts'],summary,test['played'],result['continuity'])
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
