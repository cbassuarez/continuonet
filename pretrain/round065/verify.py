"""Check parent and reader bytes, motion decisions, replay, worker and sampler evidence."""
from pathlib import Path
from hashlib import sha256
import gzip,json,sys,wave,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
def read(k):return json.loads((D/k).read_bytes())
def sha(f):return sha256(f.read_bytes()).hexdigest()
spec=read('candidate.json')
parent_spec=read('../round064/candidate.json')
player=L/spec['source']
seal,archive=spec['checkpoint'],spec['after_sha256']
assert __debug__ and sha(player.with_suffix('.zip'))==archive
assert sha(L.parent/'round064'/(parent_spec['source']+'.zip'))==spec['parent']==parent_spec['after_sha256']
with zipfile.ZipFile(player.with_suffix('.zip'))as z:
    for k in z.namelist():
        if not k.endswith('/'):assert z.read(k)==(player/k).read_bytes()
    manifest=json.loads(z.read('r065/manifest.json'))
    assert manifest['sha256']==seal and manifest['parent_zip']==spec['parent']
    for k,h in manifest['files'].items():assert sha(player/k)==h
    for k in ('hand/entry65.py','size/size65.py','size/onset65.json'):
        assert z.read('r065/'+Path(k).name)==(D/k).read_bytes()
trained=read('size/trained.json')
for k,h in trained['pins'].items():assert sha(D/'size'/k)==h
for key in ['written','live']:
    raw=gzip.decompress((L/'size'/(key+'.json.gz')).read_bytes())
    assert sha256(raw).hexdigest()==read('size/'+key+'.json')['counts']
scores=read('size/results.json')
assert scores['method']==sha(D/'size/evaluate65.py')and scores['source']==sha(D/'size/trained.json')
assert scores['choice']=='cold-onset'and scores['scoreChoice']=='pretrain-last'
assert read('size/onset65.json')==trained['transfer']['all']['cold']['onset']['byte']
for suf in ('','-q'):
    assert scores['performance']['cold-onset'+suf]['passed']
    assert not scores['performance']['cold-eight'+suf]['passed']
tr=read('size/transfer.json')
assert tr['plan']==sha(D/'size/TRANSFER.md') and tr['method']==sha(D/'size/transfer65.py')
for rec in tr['results'].values():
    for i in ['4','5']:
        for test in rec[i]['test'].values():assert test['relative']['ce']<test['unchanged']['ce']
sys.path.insert(0,str(D/'hand'))
import capture65
from collections import Counter
contact=read('hand/strokes.json')
neg=read('hand/integrity.json')
assert neg['archive']==contact['archive']==archive and len(neg['failed'])==9 and min(neg['failed'].values())>=71
totals=Counter()
changed=Counter()
seen=set()
for panel in capture65.keys:
    study=read('hand/'+panel+'.json')
    assert study['archive']==archive and study['parent']==spec['parent']and not study['problems']
    s=study['summary']
    totals.update(s)
    changed.update(study['changes'])
    assert s['before_roll']==s['roll']==len(study['rolls'])
    assert s['before_ending']==s['ending'] and s['before_link']==s['link']
    assert sum(x['groups']for x in study['rolls'])==s['verified']==s['groups']
    assert sum(len(x['entries'])for x in study['rolls'])==s['eligible']
    assert all(x['gaps'][0]>60 and x['gaps'][-1]<=236 and x['pairMin']>=146 for x in study['rolls'])
    assert not any(study['changes'][key]for key in ('registration','bass','lost_prior','lost_motion','lost_support'))
    assert all(x[1:]==[['motion'],['motion']]for x in study['warnings'])
    side=contact['panels'][panel]
    assert len(side['warnings'])==len(study['warnings'])==dict(ordinary=3,fresh=3,new=1).get(panel,0)
    for version in ('064','065'):
        rows=capture65.get(version,panel)
        assert len(rows)==s['calls']
        by={str(row['i'])+'-'+row['arm']:row for row in rows}
        assert len(by)==len(rows)
        for r in study['rolls']:
            assert by[r['job']]['raw']==r['old'if version=='064'else'midi']
        for key,digest in side['warnings'].items():
            hand=read('../round064/move/handoff064.json')['rows'][key]
            assert by[key]['raw']==hand['midi']==digest and hand['finger']==1 and hand['track']==1
        for key,c in side['rows'].items():
            assert by[key]['raw']==c['before' if version=='064' else 'midi']
            for x in c['contacts']:
                assert x['hold']>=32 and x['rise']>=0 and x['nextGap']>60
                assert len(x['pitches'])==len(set(x['fingers']))
    if panel.startswith('draw'):
        assert not seen.intersection(r['arm']for r in rows)
        seen.update(r['arm']for r in rows)
assert len(seen)==960
assert (totals['calls'],totals['roll'],totals['eligible'],totals['groups'])==(2352,526,784,41220)
assert (totals['got2'],totals['got3'],totals['heardChange'],totals['touched'])==(73,8,80,78)
assert contact['summary']['changedMidi']==totals['changed']==totals['touched']
assert contact['summary']['reduced']==contact['summary']['recovered']==2
assert neg['protected']['midi']==contact['panels']['draw3']['rows']['6-653406']['midi']
clock=read('clock065.json')
assert clock['checkpoint']==seal and max(clock['prefixRangeMs'])<2.5
for rows in (clock['rows'],clock['grouped']):
    assert len(rows)==len({(r['sig'],r['bpm'])for r in rows})==8
    assert all(r['status']=='played'and r['roll']['median']<100 for r in rows)
attacks=[r['cells'][0]['partners'][0] for r in clock['grouped']]
assert all(r['index']==8 and r['pitch']==72 for r in attacks)
assert max(r['ms'] for r in attacks)-min(r['ms'] for r in attacks)<.5
assert clock['ordinary']['wave']['trill']['median']<95
reg=read('regression.json')
assert reg['prior']==sha(L.parent/'round064/regression.jsonl')==sha(L/'regression.jsonl')
assert reg['archive']==archive and reg['summary']['identical']==len(reg['jobs'])==400
for r,line in zip(reg['jobs'],(L/'regression.jsonl').read_bytes().splitlines(),strict=True):
    assert r['same'] and not r['bad'] and r['midi']==json.loads(line)['midi']
accepted=read('accepted.json')
assert accepted['archive']==archive and accepted['native']==185 and accepted['bridge']==220
assert accepted['invalid']==read('../round064/accepted.json')['invalid']
takes,old,worker,routes,route,fresh=[read(x+'.json') for x in ('takes','before','worker','routes','route','fresh')]
assert takes['checkpoint']==routes['info']['checkpoint']==worker['checkpoint']==seal
assert old['checkpoint']==worker['previous']==routes['prior']==parent_spec['checkpoint']
assert routes['info']['ui']==read('../round064/routes.json')['info']['ui']
assert worker['session']==routes['info']['session']==route['session']==fresh['session']
assert routes['count']==402 and len(takes['cases'])==len(takes['promptParity'])==7
assert set(worker['cases'])==set(takes['cases'])==set(route['probes'])==set(takes['fragments'])
assert len(fresh['observed'])==7 and not fresh['errors']
for tag,r in worker['cases'].items():
    name=tag.removeprefix('source-r065-')
    example=takes['cases'][tag]
    assert r['midi']==example['sha256'] and r['prior']==old['cases'][tag]['sha256']
    assert (r['midi']==r['prior'])==(name=='control')
    assert len(example['entry']['keys'])==dict(control=1,dyad=2,gather=2).get(name,3)
    assert not example['performance']['explicit']
    assert all(takes['promptParity'][name][k]for k in ('sameMidi','sameHands'))
    shown=route['probes'][tag]
    assert shown['scheduledExactly'] and shown['drawn'] and shown['scheduled']>=shown['expectedThrough']
    for data,field in [(old,'prior'),(takes,'midi')]:
        folder=L/('takes-player-'+data['checkpoint'][:12])
        assert sha(folder/(tag+'.mid'))==r[field]
    again=fresh['observed'][name]
    assert again['hit'] in again['replies'] and again['fixed'] and again['identical'] and again['hit']['midi']==r['midi']
    if name in ('block','minor'):
        j,=example['joins']
        assert j['before']==[72,77,79] and j['after']==[71 if name=='block' else 70,74,79]
        assert (j['bass'],j['to'])==(44,43) and min(j['coverage'])>1800
links=json.loads((L/'links.json').read_bytes())
assert links['checkpoint']==seal and len(links['takes'])==402 and links['maxErrorMs']<=2.500001
assert all(links['takes'][k]==v for k,v in takes['fragments'].items())
audio=read('audio.json')
assert audio['checkpoint']==seal and len(audio['files'])==13
for k,r in audio['files'].items():
    path=L/(k+'.wav')
    assert sha(path)==r['sha256']
    with wave.open(str(path))as w:
        assert w.getnchannels()==2 and w.getframerate()==44100 and abs(w.getnframes()/44100-r['duration'])<.001
pairs=[w for w in audio['windows']if w.get('matched')]
assert len(pairs)==5 and all(w['target']['rms']>.03 and w['prior']['rms']<1e-5 for w in pairs)
assert audio['control']['rms']<1e-5
assert takes['promptParity']['control']['unrealized']['status']=='declined'
for w in pairs:
    tag='source-r065-'+w['name'].removesuffix('-entry')
    assert takes['cases'][tag]['entry']['keys']==w['keys']
    if w['name']in ('block-entry','dyad-entry'):assert w['sameLine']
receipt=dict(checkpoint=seal,archive=archive,session=worker['session'],files={
    str(f.relative_to(D)):sha(f) for f in sorted(D.rglob('*'))
    if f.is_file() and f.suffix in ('.py','.mjs','.json','.md','.txt')and f.name!='receipt.json'})
if '--check' not in sys.argv:
    out=D/'receipt.json'
    if out.exists():assert read('receipt.json')==receipt,'Inputs changed. Check before issuing another receipt.'
    else:out.write_text(json.dumps(receipt,indent=1)+'\n')
print(seal,len(receipt['files']),'source and evidence files verified')
