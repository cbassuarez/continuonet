"""Verify the archive chain, the measured memory test, and the scheduled listening examples."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,zipfile,wave

def sha(raw):return sha256(raw).hexdigest()
def digest(f):return sha(f.read_bytes())
def read(p):return json.loads(p.read_bytes())

def confirm(D,n,changes,album,pairs):
    L=D.parents[1]/'local'/D.name
    previous=D.parent/f'round{n-1:03d}'/'receipt.json'
    old=read(previous)['checkpoint']
    def load(name):return read(D/(name+'.json'))
    routes=load('routes')
    info=routes['info']
    key=info['checkpoint']
    player=L/info['source']
    assert routes['prior']==old['checkpoint'] and player.name=='player-'+key[:12]
    assert info['entry']=='reader.chains'
    for k in ('ui','entry','bridge','transportBridge','wholeScoreLimit','release'):assert old[k]==info[k]
    archive=player.with_suffix('.zip')
    assert digest(archive)==info['model']==load('checks')['archive']==load('accepted')['player']['archive']
    assert load('accepted')['passed'] and load('accepted')['reference']==digest(previous.parent/'accepted.json')
    assert sum(v['played'] for v in load('checks')['panels'].values())==397
    manifest=f'r{n:03d}/manifest.json'
    meta=read(player/manifest)
    assert meta['parent_zip']==old['model'] and meta['sha256']==key==sha(json.dumps(meta['files'],sort_keys=True).encode())
    with zipfile.ZipFile(archive) as z:
        assert set(z.namelist())==set(meta['files'])|{manifest}
        assert z.read(manifest)==(player/manifest).read_bytes()
        for f,h in meta['files'].items():assert sha(z.read(f))==digest(player/f)==h
    prior=read(L.parent/previous.parent.name/old['source']/f'r{n-1:03d}/manifest.json')['files']
    assert {f for f in meta['files'] if meta['files'][f]!=prior.get(f)}==set(changes)
    assert set(prior)<=set(meta['files'])
    for file in changes:
        src=D/Path(file).name
        if src.exists():assert digest(src)==digest(player/file)
    ret=load('returns')
    assert ret['checkpoint']==key and len(ret['pairs'])==6
    old_trials=read(previous.parent/'returns.json')['pairs']
    assert set(ret['pairs'])==set(old_trials)
    differences=[]
    for name,row in ret['pairs'].items():
        assert row['status']=='explicit'
        first=old_trials[name]
        for j,(midi,matched,token) in enumerate(zip(row['played'],row['matched'],row['token'],strict=True)):
            if matched and token:
                assert midi==first['played'][j]
            else:
                delta=row['timing'][str(j)]
                assert not matched and not token
                assert midi==delta['target'] and first['played'][j]==delta['source']
                assert delta['old'][0]==delta['new'][0]
                differences.append((name,j))
        assert row['same_hand'] and row['changed'] and row['old_difference']==[1]
        assert row['history']==[False]+[True]*(len(row['history'])-1)
        assert row['ablated'][0]==row['ablated'][1]
    assert len(differences)==3 and sum(len(r['matched']) for r in ret['pairs'].values())==44
    links=read(L/'links.json')
    assert routes['count']==len(links['takes'])==old_count(previous)+pairs*2
    for tag,v in read(L.parent/previous.parent.name/'links.json')['takes'].items():assert links['takes'][tag]==v
    worker,takes,audio,route=[load(f) for f in ('worker','takes','excerpts','route')]
    assert key==links['checkpoint']==worker['checkpoint']==takes['checkpoint']==audio['checkpoint']
    assert route['session']==info['session']==worker['session']
    assert set(worker['cases'])==set(route['probes'])==set(takes['cases'])==set(takes['fragments'])
    assert takes['workerCount']==len(worker['cases'])==2*pairs and len(audio['windows'])==pairs
    for tag,record in takes['cases'].items():
        probe=route['probes'][tag]
        assert probe['drawn']>0 and probe['scheduled']>=probe['expectedThrough']
        assert probe['total']==record['contacts']==worker['cases'][tag]['notes']
        assert links['takes'][tag]==takes['fragments'][tag]
        assert digest(L/('takes-'+player.name)/(tag+'.mid'))==record['sha256']==worker['cases'][tag]['midi']
    for pair,item in zip(takes['memoryPairs'],audio['windows'],strict=True):
        a,b=pair['ids']
        assert pair['name']==item['name'] and item['pre']<.001 and item['during']>.01
        assert item['plain']<item['planned']<=item['stroke']<item['arrival']
        assert takes['cases'][a]['sha256']!=takes['cases'][b]['sha256']
        assert takes['cases'][a]['seed']==takes['cases'][b]['seed']
        assert abs(takes['changes'][b]['start']-route['probes'][b]['bass'])<.003
        assert route['probes'][a]['bass']==route['probes'][b]['bass']
    for label,entry in audio['files'].items():
        path=L/(label+'.wav')
        assert digest(path)==entry['sha256']
        with wave.open(str(path)) as w:
            assert w.getnchannels()==2 and audio['sr']==w.getframerate()==44100
            assert abs(entry['duration']-w.getnframes()/44100)<=.000501
    raw=L.parent/'round022/figures'/info['session'][:12]/'results.json'
    figs=read(raw)
    assert figs['manifest']==info and not figs['errors']
    assert len(set(r['fig'] for r in figs['results']))==len(figs['results'])==36
    assert all(not r.get('error') for r in figs['results'])
    return dict(checkpoint=info,prior=old['checkpoint'],parent_receipt=digest(previous),
        links=routes['count'],reader=info['entry'],returns=len(ret['pairs']),
        figures=Counter(r['group'] for r in figs['results']),figure_report=digest(raw),
        audio=audio['files'][album],
        hashes={str(f.relative_to(D)):digest(f) for f in sorted(D.rglob('*'))
                if f.is_file() and f.name!='receipt.json' and '__pycache__' not in f.parts})

def old_count(previous):return read(previous)['links']

def save(D,result):
    (D/'receipt.json').write_text(json.dumps(result,indent=1)+'\n')
    print(result['checkpoint']['checkpoint'],result['links'],result['audio']['duration'])
