"""Check parent and reader bytes, motion decisions, replay, worker and sampler evidence."""
from pathlib import Path
from hashlib import sha256
import gzip,json,sys,wave,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
def read(k):return json.loads((D/k).read_bytes())
def sha(f):return sha256(f.read_bytes()).hexdigest()
spec=read('candidate.json')
parent_spec=read('../round061/candidate.json')
player=L/spec['source']
seal,archive=spec['checkpoint'],spec['after_sha256']
assert __debug__ and sha(player.with_suffix('.zip'))==archive
assert sha(L.parent/'round061'/(parent_spec['source']+'.zip'))==spec['parent']==parent_spec['after_sha256']
with zipfile.ZipFile(player.with_suffix('.zip'))as z:
    for k in z.namelist():
        if not k.endswith('/'):assert z.read(k)==(player/k).read_bytes()
    manifest=json.loads(z.read('r062/manifest.json'))
    assert manifest['sha256']==seal and manifest['parent_zip']==spec['parent']
    for k,h in manifest['files'].items():assert sha(player/k)==h
    for k in ('motion/motion62.py','written/group62.json','written/law62.py'):
        assert (D/k).read_bytes()==z.read('r062/'+Path(k).name)

study=read('written/results.json')
assert study['transfer']=='history' and all(x['history']['passed']and not x['two']['passed'] for x in study['gates'].values())
assert all(not x['adaptation']for x in study['adaptation'].values())
raw=gzip.decompress((L/'written/counts.json.gz').read_bytes())
assert sha256(raw).hexdigest()==read('written/inventory.json')['counts']
for part in ('test','external'):
    assert study['groups']['motion'][part]['flips']['adapt']==0
    for k,r in read('written/sensitivity.json')[part].items():
        if k=='byte-vs-pooled':assert min(r['dropOneRange'])>0
        if k in ('byte-vs-count','byte-vs-three'):assert min(r['dropOneRange'])<0<max(r['dropOneRange'])
assert read('motion/initial/ordinary.json')['deltas']['lost_prior']==1
hand=read('motion/handoff062.json')
oldhand=read('motion/handoff061.json')
assert oldhand['archive']==spec['parent'] and hand['archive']==archive and hand['rows']==oldhand['rows']
for panel,expected in [('long',(240,118,21,64,29)),('ordinary',(384,46,133,11,10))]:
    r=read('motion/'+panel+'.json')
    assert r['seal']==archive and r['parent']==spec['parent']
    assert tuple(r['summary'][k]for k in ('jobs','roll','ending','added','bridge'))==expected
    assert all(r['deltas'][k]==0 for k in ('bass','registration','lost_prior','lost_motion','lost_support'))
    assert all(x[1:]==['check',['motion'],['motion']]for x in r['issues'])
    assert {x[0]for x in r['issues']}==(set()if panel=='long'else set(hand['rows']))
    for candidate in (spec,parent_spec):
        txt=L/'motion'/(candidate['source']+'-'+panel+'.json.gz')
        data=json.loads(gzip.decompress(txt.read_bytes()))
        assert data['method']==sha(D/'motion/run.py') and data['seal']==candidate['after_sha256']
        assert len(data['rows'])==expected[0]
        if panel=='ordinary':
            for row in data['rows']:
                job=str(row['i'])+'-'+row['arm']
                if job in hand['rows']:assert row['raw']==hand['rows'][job]['midi']
clock=read('clock062.json')
assert clock['checkpoint']==seal and max(clock['prefixRangeMs'])<2.5
for rows in (clock['rows'],clock['grouped']):
    assert len(rows)==len({(r['sig'],r['bpm'])for r in rows})==8
    assert all(r['status']=='played'and r['roll']['median']<100 for r in rows)
attacks=[r['cells'][0]['partners'][0] for r in clock['grouped']]
assert all(r['index']==8 and r['pitch']==72 for r in attacks)
assert max(r['ms'] for r in attacks)-min(r['ms'] for r in attacks)<.5
assert clock['ordinary']['wave']['trill']['median']<95
reg=read('regression.json')
assert reg['prior']==sha(L.parent/'round061/regression.jsonl')==sha(L/'regression.jsonl')
assert reg['archive']==archive and reg['summary']['identical']==len(reg['jobs'])==400
for r,line in zip(reg['jobs'],(L/'regression.jsonl').read_bytes().splitlines(),strict=True):
    assert r['same'] and not r['bad'] and r['midi']==json.loads(line)['midi']
accepted=read('accepted.json')
assert accepted['archive']==archive and accepted['native']==185 and accepted['bridge']==220
assert accepted['invalid']==read('../round061/accepted.json')['invalid']
takes,old,worker,routes,route,fresh=[read(x+'.json') for x in ('takes','before','worker','routes','route','fresh')]
assert takes['checkpoint']==routes['info']['checkpoint']==worker['checkpoint']==seal
assert old['checkpoint']==worker['previous']==routes['prior']==parent_spec['checkpoint']
assert routes['info']['ui']==read('../round061/routes.json')['info']['ui']
assert worker['session']==routes['info']['session']==route['session']==fresh['session']
assert routes['count']==377 and len(takes['cases'])==len(takes['promptParity'])==8
assert set(worker['cases'])==set(takes['cases'])==set(route['probes'])==set(takes['fragments'])
assert len(fresh['observed'])==8 and not fresh['errors']
for tag,r in worker['cases'].items():
    name=tag.removeprefix('source-r062-')
    example=takes['cases'][tag]
    assert r['midi']==example['sha256'] and r['prior']==old['cases'][tag]['sha256']
    assert (r['midi']==r['prior'])==(name in ('circle','binding'))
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
assert links['checkpoint']==seal and len(links['takes'])==377 and links['maxErrorMs']<=2.500001
assert all(links['takes'][k]==v for k,v in takes['fragments'].items())
audio=read('audio.json')
assert audio['checkpoint']==seal and len(audio['files'])==15
for k,r in audio['files'].items():
    path=L/(k+'.wav')
    assert sha(path)==r['sha256']
    with wave.open(str(path))as w:
        assert w.getnchannels()==2 and w.getframerate()==44100 and abs(w.getnframes()/44100-r['duration'])<.001
n=0
for w in audio['windows']:
    if 'contacts'not in w:continue
    tag='source-r062-'+w['name'].removesuffix('-group')
    for m,e in zip(w['contacts'],takes['cases'][tag]['extras'],strict=True):
        assert all(m[k]==v for k,v in e.items())
        assert m['alone']['rms']>max(.0001,100*m['before']['rms'])
        n+=1
assert n==9
receipt=dict(checkpoint=seal,archive=archive,session=worker['session'],files={
    str(f.relative_to(D)):sha(f) for f in sorted(D.rglob('*'))
    if f.is_file() and f.suffix in ('.py','.mjs','.json','.md','.txt')and f.name!='receipt.json'})
if '--check' not in sys.argv:
    out=D/'receipt.json'
    if out.exists():assert read('receipt.json')==receipt,'Inputs changed. Check before issuing another receipt.'
    else:out.write_text(json.dumps(receipt,indent=1)+'\n')
print(seal,len(receipt['files']),'source and evidence files verified')
