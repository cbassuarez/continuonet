"""Link the fitted anchors, timing tests, played key records, saved takes and browser receipt."""
from hashlib import sha256
from pathlib import Path
import json, zipfile, wave
D=Path(__file__).resolve().parent
L=D.parents[1]/'local/round059'
def read(name):
    return json.loads((D/name).read_bytes())
def digest(path):
    return sha256(path.read_bytes()).hexdigest()
spec=read('candidate.json')
archive,seal=spec['after_sha256'],spec['checkpoint']
player=L/spec['source']
assert __debug__ and digest(player.with_suffix('.zip'))==archive
assert digest(L.parent/'round058/player-19c3d6059941.zip')==spec['parent']
with zipfile.ZipFile(player.with_suffix('.zip')) as bundle:
    for k in bundle.namelist():
        if not k.endswith('/'):assert bundle.read(k)==(player/k).read_bytes()
    manifest=json.loads(bundle.read('r059/manifest.json'))
    assert manifest['sha256']==seal
    for k,v in manifest['files'].items():assert digest(player/k)==v
    assert read('fit.json')['input']==digest(player/'models/beats14.json')
    for k in ('pace59.json','free59.py'):
        assert (D/k).read_bytes()==bundle.read('r059/'+k)

clock=read('clock059.json')
earlier=read('clock058.json')
assert clock['checkpoint']==seal and earlier['checkpoint']==read('before.json')['checkpoint']
assert len(clock['rows'])==8 and len({(r['sig'],r['bpm']) for r in clock['rows']})==8
assert max(clock['prefixRangeMs'])<2.5<min(earlier['prefixRangeMs'])
for r in clock['rows']+list(clock['ordinary'].values()):
    assert r['status']=='played' and r['roll']['median']<100 and not r['reasons']
    assert all(c['afterBass']>0 for c in r['cells'][1:])
assert clock['ordinary']['wave']['trill']['median']<95
stress=read('stress.json')
assert stress['player']==seal and stress['boundary_gaps']==5760 and 77<=stress['min_ms']<stress['max_ms']<=236
panel=read('panel-059.json')
assert panel['script']==digest(D/'panel.py') and panel['spec']==spec
brush=[]
for old,row in zip(read('../round058/panel-058.json')['cases'],panel['cases'],strict=True):
    assert row['id']==old['id']
    for k in ['off','alternate']:
        a=row['arms'][k]
        assert a['reference'] and (a['status']=='explicit')!=a['unchanged']
        if old['arms'][k]['status']=='explicit':assert a['status']=='explicit'
        if a['status']=='explicit':
            assert k=='alternate' and len(a['steps'])==3 and min(a['lifts'])>=70
            brush.append(row['id'])
assert len(brush)==panel['stats']['explicit']==9
reg=read('regression.json')
assert reg['archive']==archive and not reg['summary']['bad'] and len(reg['jobs'])==400
assert reg['prior']==digest(L.parent/'round058/regression.jsonl')
for row,raw in zip(reg['jobs'],(L/'regression.jsonl').read_bytes().splitlines(),strict=True):
    assert not row['bad'] and row['midi']==json.loads(raw)['midi']
accepted=read('accepted.json')
assert accepted['archive']==archive and accepted['native']==185 and accepted['bridge']==220
assert accepted['invalid']==read('../round058/accepted.json')['invalid']
assert read('grips.json')['same_grip_order']['shorter']==77
long=read('long/'+player.name+'.json')
assert long['seal']==archive and long['overall']['issues']==0 and long['overall']['requests']==240
pairs=read('long/pairs.json')
assert pairs['matched_rolls']==pairs['matched_faster']==94 and pairs['shake_faster']==pairs['matched_shakes']==16
assert len(pairs['losses'])==3
shakes=read('shake/results.json')
assert shakes['players'][player.name]==archive and shakes['played']==[88,88]
for kind in ('organ','harpsichord'):
    v=shakes[kind]
    assert v['matched']==v['same_fingers']==v['faster'] and v['medians'][1]<95
transfer=read('transfer/'+player.name+'.json')
assert transfer['archive']==archive and transfer['summary']['played']==64 and not transfer['summary']['issues']
assert transfer['titles']['totals']['midi']==0
assert not any(transfer['baseline']['totals'][k] for k in ('weak','lost_motion','bass_ticks','registration'))

takes,old,worker,routes,route,fresh=[read(x+'.json') for x in ('takes','before','worker','routes','route','fresh')]
assert takes['checkpoint']==routes['info']['checkpoint']==worker['checkpoint']==seal
assert old['checkpoint']==worker['previous']==routes['prior']
assert worker['session']==routes['info']['session']==route['session']==fresh['session']
assert routes['count']==348
assert set(worker['cases'])==set(takes['cases'])==set(route['probes'])==set(takes['fragments'])
for k,r in worker['cases'].items():
    assert r['midi']==takes['cases'][k]['sha256'] and r['prior']==old['cases'][k]['sha256']
    assert route['probes'][k]['scheduledExactly']
    for data,field in [(old,'prior'),(takes,'midi')]:
        folder=L/('takes-player-'+data['checkpoint'][:12])
        assert digest(folder/(k+'.mid'))==r[field]
assert not fresh['errors'] and len(fresh['observed'])==4
for name,r in fresh['observed'].items():
    midi=worker['cases']['source-r059-'+name]['midi']
    assert r['identical'] and r['hit']['midi']==midi
    if name in clock['ordinary']:assert midi==clock['ordinary'][name]['midi']
audio=read('audio.json')
assert audio['checkpoint']==seal and len(audio['files'])==8
for k,r in audio['files'].items():
    path=L/(k+'.wav')
    assert digest(path)==r['sha256']
    with wave.open(str(path)) as w:
        assert w.getnchannels()==2 and w.getframerate()==44100 and abs(w.getnframes()/44100-r['duration'])<.001
for r in read('acoustic.json').values():
    assert len(r)==2 and min(v['ratio'] for v in r)>1
receipt=dict(checkpoint=seal,archive=archive,session=worker['session'],sweeps=brush,
             files={str(f.relative_to(D)):digest(f) for f in sorted(D.rglob('*'))
                    if f.is_file() and f.suffix in ('.py','.mjs','.json','.md') and f.name!='receipt.json'})
out=D/'receipt.json'
if out.exists():
    assert read('receipt.json')==receipt,'Study inputs changed. Review before issuing a new receipt.'
else:out.write_text(json.dumps(receipt,indent=1)+'\n')
print(seal,len(receipt['files']),'source and evidence files verified')
