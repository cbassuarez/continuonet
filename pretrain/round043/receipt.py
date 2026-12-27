"""Check R043 or R044 against its parent, the measured performances and the real sampler."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,sys,wave,zipfile

ROOT=Path(__file__).resolve().parents[2]
def sha(data):return sha256(data).hexdigest()
def digest(path):return sha(path.read_bytes())
def read(path):return json.loads(path.read_bytes())

def main(player):
    local=player.parent
    assert local.name in ('round043','round044')
    number=int(local.name[-3:])
    d=ROOT/'pretrain'/local.name
    module='r%03d'%number
    def load(f):return read(d/(f+'.json'))
    routes=load('routes')
    info=routes['info']
    key=info['checkpoint']
    prior='round%03d'%(number-1)
    previous=d.parent/prior/'receipt.json'
    old=read(previous)['checkpoint']
    assert all(info[k]==old[k] for k in ('ui','entry','bridge','transportBridge','wholeScoreLimit','release'))
    assert routes['prior']==old['checkpoint'] and routes['count']==(218 if number==43 else 224)
    assert player.name==info['source'] and info['entry']=='reader.chains'
    manifest=module+'/manifest.json'
    meta=read(player/manifest)
    assert meta['parent_zip']==old['model']
    assert meta['sha256']==key==sha(json.dumps(meta['files'],sort_keys=True).encode())
    archive=player.with_suffix('.zip')
    checks=load('checks')
    passed=load('accepted')
    assert digest(archive)==info['model']==checks['archive']==passed['player']['archive']
    assert passed['passed'] and passed['player']['model']==key
    assert sum(p['played'] for p in checks['panels'].values())==397
    with zipfile.ZipFile(archive) as z:
        assert set(z.namelist())==set(meta['files'])|{manifest}
        assert z.read(manifest)==(player/manifest).read_bytes()
        assert all(sha(z.read(f))==digest(player/f)==h for f,h in meta['files'].items())
    source='rehearse43.py' if number==43 else 'back44.py'
    assert digest(player/module/source)==digest(d/source)
    assert digest(player/'r027/state.bin')==digest(local.parent/prior/old['source']/'r027/state.bin')
    worker,takes,audio,route=[load(f) for f in ['worker','takes','excerpts','route']]
    assert key==worker['checkpoint']==takes['checkpoint']==audio['checkpoint']
    assert route['session']==info['session']==worker['session']
    assert set(route['probes'])==set(takes['cases'])
    assert len(audio['windows'])==len(worker['cases'])==takes['workerCount']==(4 if number==43 else 3)
    assert set(worker['cases'])==set(takes['changes'])
    for tag,row in takes['cases'].items():
        probe=route['probes'][tag]
        assert probe['total']==row['contacts']
        assert probe['scheduled']>=probe['expectedThrough'] and probe['drawn']>0
        assert digest(local/('takes-'+player.name)/(tag+'.mid'))==row['sha256']
        if tag in worker['cases']:
            assert row['sha256']==worker['cases'][tag]['midi']
            assert abs(takes['changes'][tag]['join']-probe['bass'])<.01
    for item,pair in zip(audio['windows'],takes['memoryPairs'],strict=True):
        assert pair['name']==item['name'] and item['during']>.001
        assert item['plain']<item['planned']<item['arrival']
        a,b=[takes['cases'][t] for t in pair['ids']]
        assert a['seed']==b['seed'] and a['sha256']!=b['sha256']
        if number==44:
            assert a['sha256'] in b['back']['discarded']
            assert not a['motions'] and b['motions'][0][0]=='cantizans'
    for name,row in audio['files'].items():
        path=local/(name+'.wav')
        assert digest(path)==row['sha256']
        with wave.open(str(path)) as w:
            assert w.getnchannels()==2 and w.getframerate()==audio['sr']==44100
            assert abs(w.getnframes()/44100-row['duration'])<=.000501
    label='guard/'+key[:12]
    assert load(label+'-isolation')['seal']==key
    transfer='transfer/'+player.name
    extra={}
    if number==43:
        assert passed['retry_results']==digest(d/'parity.json')
        assert not load('parity')['passed']
        stats=load('compare')['summary']
        assert stats['archive']==info['model'] and stats['misses']==[19,0]
        guard=load(label+'-all')
        assert guard['seal']==key and guard['jobs']==85 and not guard['errors']
        paired=load(transfer+'-paired')
        assert paired['new']['archive']==info['model'] and paired['before']['complete']==227
        totals=paired['after']
    else:
        assert passed['reference']==digest(d.parent/prior/'accepted.json')
        cross=load('cross')
        assert cross['archive']==info['model'] and cross['record']==digest(local/(player.name+'.jsonl'))
        stats=cross['summary']
        assert stats['40']['faults']==12 and stats['42']['faults']==0
        assert [r['index'] for r in cross['changed'] if r['faults']]==[10,14,41,44,47,77]
        audit=load(label+'-directions')
        assert audit['seal']==key and not audit['errors']
        delta=load(label+'-changes')
        assert delta['strict']==digest(d/(label+'-replay.json'))
        assert delta['exact']==49 and [r['seed'] for r in delta['changed']]==[420113,420130]
        paired=load(transfer)
        totals=paired['totals'][-1]
        cad=paired['cadences']
        assert cad['recovered']==6 and cad['absent']==cad['additions']==0
        assert sum(cad['counts'][-1].values())==116
        exp=load('support/exposure')
        assert exp['changed']==paired['vs43']['changed']
        assert exp['after']['register_tied']['at_least_80']==215
        fresh=load('unseen/results')
        pins=fresh['pins']
        assert pins['archives'][local.name+'/'+player.name]==info['model']
        assert pins['frozen']==digest(d/'unseen/frozen.json')
        assert pins['driver']==digest(d/'unseen/run.py')
        assert pins['analysis']==digest(d/'unseen/results.py')
        for src,h in zip(pins['archives'],pins['captures'],strict=True):
            assert digest(local/'unseen'/(Path(src).name+'.json'))==h
        assert fresh['r042']['complete']==66 and fresh['r044']['complete']==80
        assert fresh['r044']['played']==fresh['r044']['clean']==fresh['r044']['whole']==32
        motion=fresh['motion_comparison']
        assert motion['kept']==34 and motion['lost']==motion['added']==0
        extra['unseen']=dict(motions=motion,joins=fresh['r044']['complete'],
                             requests=fresh['r044']['played'],prior=fresh['r042']['complete'])
        post=load('unseen/posthoc')
        confirmation=load('directions')
        assert confirmation['primary']==post['primary']==digest(d/'unseen/results.json')
        assert confirmation['contrast']==digest(d/'unseen/posthoc.json')
        assert confirmation['archive']==info['model'] and post['archive']==old['model']
        assert post['capture']==digest(local/'unseen/posthoc-r043.json')
        assert post['method']==digest(d/'unseen/specificity.py')
        rejected=[r for r in confirmation['rows'] if r['back44']]
        assert [r['index'] for r in rejected]==[4,6,24,25]
        extra['unseen']['restored']=sum(len(r['back44']['directions']) for r in rejected)
        assert extra['unseen']['restored']==7
        raw=local.parent/'round022/figures'/info['session'][:12]/'results.json'
        figs=read(raw)
        assert figs['manifest']==info and not figs['errors']
        assert len(set(r['fig'] for r in figs['results']))==len(figs['results'])==36
        assert all(not r.get('error') for r in figs['results'])
        extra.update(figures=Counter(r['group'] for r in figs['results']),figure_report=digest(raw))
    assert totals['whole']==96 and totals['complete']==totals['due']==240
    recording='continuonet-'+('sevenths' if number==43 else 'endings')
    result=dict(checkpoint=info,prior=old['checkpoint'],parent_receipt=digest(previous),
                links=routes['count'],reader='reader.chains',exercises=stats,paired=totals,
                hashes={str(p.relative_to(d)):digest(p) for p in sorted(d.rglob('*')) if p.is_file() and
                        p.name!='receipt.json' and '__pycache__' not in p.parts},
                audio=audio['files'][recording],**extra)
    (d/'receipt.json').write_text(json.dumps(result,indent=1)+'\n')
    print(key,routes['count'],totals['complete'],result['audio']['duration'])
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
