"""Link the fitted anchors, timing tests, played key records, saved takes and browser receipt."""
from hashlib import sha256
from pathlib import Path
import json, sys, zipfile, wave
D=Path(__file__).resolve().parent
L=D.parents[1]/'local/round060'
def read(name):
    return json.loads((D/name).read_bytes())
def digest(path):
    return sha256(path.read_bytes()).hexdigest()
spec=read('candidate.json')
archive,seal=spec['after_sha256'],spec['checkpoint']
player=L/spec['source']
assert __debug__ and digest(player.with_suffix('.zip'))==archive
assert digest(L.parent/'round059/player-eb77261b36e2.zip')==spec['parent']
with zipfile.ZipFile(player.with_suffix('.zip')) as bundle:
    for k in bundle.namelist():
        if not k.endswith('/'):assert bundle.read(k)==(player/k).read_bytes()
    manifest=json.loads(bundle.read('r060/manifest.json'))
    assert manifest['sha256']==seal
    for k,v in manifest['files'].items():assert digest(player/k)==v
    assert bundle.read('r060/motion60.py')==(D/'motion60.py').read_bytes()
    assert bundle.read('r060/motor.json')==(D/'recordings/motor.json').read_bytes()
    assert manifest['parent_zip']==spec['parent']
fit=read('recordings/fit.json')
assert digest(D/'recordings/fit.json')=='1ff23a12cf62e27d8c31c773c9bd1b0ef78667ee1fa9aebd04dd038485c8037a'
assert fit['summary']['train']['kept']==78 and fit['summary']['same']['kept']==0
rep=read('recordings/replication.json')
assert all(rep['checks'].values()) and rep['tests']['all']['summary']['kept']==489
motor=read('recordings/motor.json')
assert motor['paceByte']==fit['models']['pace']['byte'] and motor['paceScale']==fit['models']['pace']['scale']
assert all(motor[k]==v for k,v in fit['brisk'].items())
assert rep['tests']['all']['byte']['win'] and rep['tests']['all']['multi']['win']
ctrl=read('controls.json')
for kind,v in ctrl.items():
    assert v['whole']['midi']!=v['noHistory']['midi'] and v['whole']['first']==v['noHistory']['first']
    assert v['firstDivergenceMs']!=0
assert [v['semitones']for v in ctrl['wave']['whole']['cells']]==[12,17,15]
assert [v['semitones']for v in ctrl['wave']['clockOnly']['cells']]==[7,8,8]
clock=read('clock060.json')
earlier=read('clock059.json')
assert clock['checkpoint']==seal and earlier['checkpoint']==read('before.json')['checkpoint']
assert len(clock['rows'])==8 and len({(r['sig'],r['bpm']) for r in clock['rows']})==8
assert max(clock['prefixRangeMs']+earlier['prefixRangeMs'])<2.5
for r in clock['rows']+list(clock['ordinary'].values()):
    assert r['status']=='played' and r['roll']['median']<100
    assert all(c['afterBass']>0 for c in r['cells'][1:])
assert clock['ordinary']['wave']['trill']['median']<95
stress=read('stress.json')
assert stress['player']==seal and stress['boundary_gaps']==5760 and 77<=stress['min_ms']<stress['max_ms']<=236
panel=read('sweeps.json')
assert panel['script']==digest(D/'panel.py') and panel['spec']==spec
brush=[]
for old,row in zip(read('../round059/panel-059.json')['cases'],panel['cases'],strict=True):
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
assert reg['prior']==digest(L.parent/'round059/regression.jsonl')
for row,raw in zip(reg['jobs'],(L/'regression.jsonl').read_bytes().splitlines(),strict=True):
    assert not row['bad'] and row['midi']==json.loads(raw)['midi']
accepted=read('accepted.json')
assert accepted['archive']==archive and accepted['native']==185 and accepted['bridge']==220
assert accepted['invalid']==read('../round059/accepted.json')['invalid']
long=read('long/'+player.name+'.json')
assert long['seal']==archive and long['overall']['issues']==0 and long['overall']['requests']==240
pairs=read('long/pairs.json')
assert pairs['matched_rolls']==116 and not pairs['losses'] and len(pairs['gains'])==2
assert not any(long['comparison']['totals'][k]for k in ('plain_midi','lost_support','lost_motion','lost_prior','bass','registration'))
seams=read('long/seams.json')['summary']
assert seams['seams']==120 and seams['history']==dict(carry=105,repeat=15)
assert seams['maxErrorMs']<.5 and seams['waveCells']['moving']==83
assert read('plucks.json')['checkpoint']==seal
assert read('recordings/density.json')['render']['0.55']['strikes']==81
takes,old,worker,routes,route,fresh=[read(x+'.json') for x in ('takes','before','worker','routes','route','fresh')]
assert takes['checkpoint']==routes['info']['checkpoint']==worker['checkpoint']==seal
assert old['checkpoint']==worker['previous']==routes['prior']
assert worker['session']==routes['info']['session']==route['session']==fresh['session']
assert routes['count']==358
assert set(worker['cases'])==set(takes['cases'])==set(route['probes'])==set(takes['fragments'])
for k,r in worker['cases'].items():
    assert r['midi']==takes['cases'][k]['sha256'] and r['prior']==old['cases'][k]['sha256']
    assert route['probes'][k]['scheduledExactly']
    for data,field in [(old,'prior'),(takes,'midi')]:
        folder=L/('takes-player-'+data['checkpoint'][:12])
        assert digest(folder/(k+'.mid'))==r[field]
assert not fresh['errors'] and len(fresh['observed'])==4
for name,r in fresh['observed'].items():
    midi=worker['cases']['source-r060-'+name]['midi']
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
if '--check' in sys.argv:
    print(seal,'verified')
    raise SystemExit
out=D/'receipt.json'
if out.exists():
    assert read('receipt.json')==receipt,'Study inputs changed. Review before issuing a new receipt.'
else:out.write_text(json.dumps(receipt,indent=1)+'\n')
print(seal,len(receipt['files']),'source and evidence files verified')
