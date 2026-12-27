"""Check parent and reader bytes, motion decisions, replay, worker and sampler evidence."""
from pathlib import Path
from hashlib import sha256
import gzip,json,sys,wave,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
def read(k):return json.loads((D/k).read_bytes())
def sha(f):return sha256(f.read_bytes()).hexdigest()
spec=read('candidate.json')
parent_spec=read('../round062/candidate.json')
player=L/spec['source']
seal,archive=spec['checkpoint'],spec['after_sha256']
assert __debug__ and sha(player.with_suffix('.zip'))==archive
assert sha(L.parent/'round062'/(parent_spec['source']+'.zip'))==spec['parent']==parent_spec['after_sha256']
with zipfile.ZipFile(player.with_suffix('.zip'))as z:
    for k in z.namelist():
        if not k.endswith('/'):assert z.read(k)==(player/k).read_bytes()
    manifest=json.loads(z.read('r063/manifest.json'))
    assert manifest['sha256']==seal and manifest['parent_zip']==spec['parent']
    for k,h in manifest['files'].items():assert sha(player/k)==h
    for k in ('sweep/motor63.py','sweep/landing63.py'):
        assert (D/k).read_bytes()==z.read('r063/'+Path(k).name)
    tempo=json.loads(z.read('r063/pace63.json'))
    source=read('pace/description.json')['fit']['movingFast']['ms']
    assert tempo==dict(centerMs=source['centerb'][2],iqrMs=source['iqrb'][2])==dict(centerMs=88.,iqrMs=31.)

health=read('pace/integrity.json')
bank=read('pace/inventory.json')
assert health['files']==len(bank['outputs'])==689 and len(health['excluded'])==117
assert health['index']==sha(D/'pace/inventory.json') and bank['method']==sha(D/'pace/measure63.py')
for k,h in bank['pins'].items():assert sha(D.parent/k)==h
for k,h in bank['outputs'].items():assert sha(L/'pace'/(k+'.json.gz'))==h
experiment=read('pace/results.json')
assert experiment['choice'] is None and all(not gate['passed'] for x in experiment['gates'].values()for gate in x.values())
assert not any(experiment['gates'][part]['4']['adaptation']for part in ['magna','archive'])
stress=read('stress.json')
assert stress['player']==seal and stress['runs']==384 and stress['boundary_gaps']==5760
assert stress['min_ms']>60 and stress['max_ms']<=236 and stress['minPair']>=146
pace=read('sweep/variation.json')
assert pace['archive']==archive
for panel,expected in [('long',(240,118,21,66,29)),('ordinary',(384,48,133,19,11)),('fresh',(384,44,97,50,6))]:
    r=read('sweep/'+panel+'.json')
    assert r['archive']==archive and r['parent']==spec['parent'] and r['problems']==[]
    assert tuple(r['summary'][k]for k in ('jobs','roll','ending','joined','bridge'))==expected
    assert all(r['changes'][k]==0 for k in ('bass','registration','lost_prior','lost_motion','lost_support'))
    assert r['summary']['groups']==r['summary']['verified'] and r['summary']['changed']==expected[1]
    series=pace['panels'][panel]
    for unit in ('all','twelve'):
        a,b=(series[side][unit]['metrics']for side in ('before','after'))
        assert 78<=b['center'][2]<=98
        if panel=='ordinary':assert all(b[k][2]>=2*a[k][2] for k in ('iqr','swing4'))
    assert len(r['warnings'])==(0 if panel=='long'else 3)
    assert all(x[1:]==[['motion'],['motion']]for x in r['warnings'])
    for candidate in (spec,parent_spec):
        old=candidate==parent_spec and panel!='fresh'
        txt=(L.parent/'round062/motion'if old else L/'sweep')/(candidate['source']+'-'+panel+'.json.gz')
        data=json.loads(gzip.decompress(txt.read_bytes()))
        stamp=data if old else data['stamp']
        assert stamp['method']==sha(D/('../round062/motion/run.py'if old else 'sweep/panel.py'))
        assert stamp['seal'if old else 'archive']==candidate['after_sha256']
        assert len(data['rows'])==expected[0]
        by={str(x['i'])+'-'+x['arm']:x for x in data['rows']}
        hand=read('sweep/handoff'+('062' if candidate==parent_spec else '063')+'.json')
        assert hand['archive']==candidate['after_sha256'] and len(hand['rows'])==6
        for key,*_ in r['warnings']:
            x=hand['rows'][key]
            assert x['midi']==by[key]['raw'] and x['finger']==1 and x['track']==1 and x['overlapMs']>80
        if candidate==spec:
            assert len(r['motion'])==expected[1]
            for m in r['motion']:
                assert by[m['job']]['raw']==m['midi'] and m['gaps'][0]>60 and m['gaps'][-1]<=236 and m['pairMin']>=146
old=read('sweep/handoff062.json')['new']
assert len(old)==4
for k,x in old.items():
    assert x['new']==read('sweep/handoff063.json')['new'][k]['midi']
    assert not any(x['outside'][q] for q in ('bass','registration','lost_motion','lost_prior','lost_support'))
clock=read('clock063.json')
assert clock['checkpoint']==seal and max(clock['prefixRangeMs'])<2.5
for rows in (clock['rows'],clock['grouped']):
    assert len(rows)==len({(r['sig'],r['bpm'])for r in rows})==8
    assert all(r['status']=='played'and r['roll']['median']<100 for r in rows)
attacks=[r['cells'][0]['partners'][0] for r in clock['grouped']]
assert all(r['index']==8 and r['pitch']==72 for r in attacks)
assert max(r['ms'] for r in attacks)-min(r['ms'] for r in attacks)<.5
assert clock['ordinary']['wave']['trill']['median']<95
reg=read('regression.json')
assert reg['prior']==sha(L.parent/'round062/regression.jsonl')==sha(L/'regression.jsonl')
assert reg['archive']==archive and reg['summary']['identical']==len(reg['jobs'])==400
for r,line in zip(reg['jobs'],(L/'regression.jsonl').read_bytes().splitlines(),strict=True):
    assert r['same'] and not r['bad'] and r['midi']==json.loads(line)['midi']
accepted=read('accepted.json')
assert accepted['archive']==archive and accepted['native']==185 and accepted['bridge']==220
assert accepted['invalid']==read('../round062/accepted.json')['invalid']
takes,old,worker,routes,route,fresh=[read(x+'.json') for x in ('takes','before','worker','routes','route','fresh')]
assert takes['checkpoint']==routes['info']['checkpoint']==worker['checkpoint']==seal
assert old['checkpoint']==worker['previous']==routes['prior']==parent_spec['checkpoint']
assert routes['info']['ui']==read('../round062/routes.json')['info']['ui']
assert worker['session']==routes['info']['session']==route['session']==fresh['session']
assert routes['count']==386 and len(takes['cases'])==len(takes['promptParity'])==9
assert set(worker['cases'])==set(takes['cases'])==set(route['probes'])==set(takes['fragments'])
assert len(fresh['observed'])==9 and not fresh['errors']
for tag,r in worker['cases'].items():
    name=tag.removeprefix('source-r063-')
    example=takes['cases'][tag]
    assert r['midi']==example['sha256'] and r['prior']==old['cases'][tag]['sha256']
    assert r['midi']!=r['prior']
    assert not example['performance']['explicit']
    assert all(takes['promptParity'][name][k]for k in ('sameMidi','sameHands'))
    shown=route['probes'][tag]
    assert shown['scheduledExactly'] and shown['drawn'] and shown['scheduled']>=shown['expectedThrough']
    for data,field in [(old,'prior'),(takes,'midi')]:
        folder=L/('takes-player-'+data['checkpoint'][:12])
        assert sha(folder/(tag+'.mid'))==r[field]
    again=fresh['observed'][name]
    assert again['hit'] in again['replies'] and again['fixed'] and again['identical'] and again['hit']['midi']==r['midi']
    if name in ('major','minor'):
        j,=example['joins']
        assert j['before']==[72,77,79] and j['after']==[71 if name=='major' else 70,74,79]
        assert (j['bass'],j['to'])==(44,43) and min(j['coverage'])>1800
links=json.loads((L/'links.json').read_bytes())
assert links['checkpoint']==seal and len(links['takes'])==386 and links['maxErrorMs']<=2.500001
assert all(links['takes'][k]==v for k,v in takes['fragments'].items())
audio=read('audio.json')
assert audio['checkpoint']==seal and len(audio['files'])==15
for k,r in audio['files'].items():
    path=L/(k+'.wav')
    assert sha(path)==r['sha256']
    with wave.open(str(path))as w:
        assert w.getnchannels()==2 and w.getframerate()==44100 and abs(w.getnframes()/44100-r['duration'])<.001
matched=[w for w in audio['windows']if 'groups'in w]
assert len(matched)==5 and all(w['sameGroups'] for w in matched)
assert sum(w['groups']for w in matched)==304 and sum(w['changedOver10Ms']for w in matched)==231
assert all(w['maxChangeMs']>50 for w in matched)
receipt=dict(checkpoint=seal,archive=archive,session=worker['session'],files={
    str(f.relative_to(D)):sha(f) for f in sorted(D.rglob('*'))
    if f.is_file() and f.suffix in ('.py','.mjs','.json','.md','.txt')and f.name!='receipt.json'})
if '--check' not in sys.argv:
    out=D/'receipt.json'
    if out.exists():assert read('receipt.json')==receipt,'Inputs changed. Check before issuing another receipt.'
    else:out.write_text(json.dumps(receipt,indent=1)+'\n')
print(seal,len(receipt['files']),'source and evidence files verified')
