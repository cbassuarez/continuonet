"""Verify the reader, recording decisions, performed contacts and the actual audition files."""
from pathlib import Path
from hashlib import sha256
import sys,zipfile,wave,json
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
def read(path):
    return json.loads((D/path).read_bytes())
def digest(f):
    return sha256(f.read_bytes()).hexdigest()

spec=read('candidate.json')
archive,seal=spec['after_sha256'],spec['checkpoint']
player=L/spec['source']
assert __debug__ and digest(player.with_suffix('.zip'))==archive
assert digest(L.parent/'round060/player-8c05a98e33df.zip')==spec['parent']
with zipfile.ZipFile(player.with_suffix('.zip'))as z:
    for k in z.namelist():
        if not k.endswith('/'):assert z.read(k)==(player/k).read_bytes()
    manifest=json.loads(z.read('r061/manifest.json'))
    assert manifest['sha256']==seal and manifest['parent_zip']==spec['parent']
    for path,h in manifest['files'].items():assert digest(player/path)==h
    assert z.read('r061/physical/reduced61.py')==(D/'physical/reduced61.py').read_bytes()
    assert z.read('r060/motor.json')==(D.parent/'round060/recordings/motor.json').read_bytes()
    gate=z.read('r061/arrival61.py').decode()
    assert '0.45429 <= (time(stop)-time(a))/span <= 1.0' in gate
    assert "p['instrument']!='harpsichord' or span<1500*MS" in gate
    assert b'reduced61.after' in z.read('r048/upper48.py') and b'arrival61.apply' in z.read('r029/join29.py')
assert len(read('sound/sources.json'))==689
fit=read('sound/fit.json')
assert [fit['totals'][k]['counts']['kept'] for k in ('fit','magna','archive')]==[1119,708,844]
assert all(s['exactReversed']==0 for s in fit['totals'].values())
assert all(not any(v.values())for v in fit['decisions'].values())
assert fit['motor']['better'] and not fit['motor']['support'] and fit['motor']['use'] is None
turns=read('sound/turns.json')
assert turns['n']==2671 and turns['withPredecessor']==2656
assert not any(any(v.values())for v in turns['withoutOpening'].values())
assert turns['measuredFlanks']['use']is None
refs=read('sound/references.json')
assert len(refs['sources'])==21
for kind,count,strict in [('pivot',14,5),('dyad',12,10)]:
    assert sum(x.get(kind,0)for x in turns['totals'].values())==refs['summary'][kind]['all']['n']==count
    assert sum(x.get(kind+'Strict',0)for x in turns['totals'].values())==refs['summary'][kind]['exactDecoded']['n']==strict
    assert refs['summary'][kind]['exactWhole']['n']==strict-1
for row in (D/'physical/SHA256SUMS').read_text().splitlines():
    h,filename=row.split()
    assert digest(D/'physical'/filename)==h
for k,v in read('attack/results.json')['source'].items():assert digest(D/'attack'/k)==v
inv=read('bass/inventory.json')
assert inv['all']['pooled']['n']==16122 and inv['both']['pooled']['n']==356
assert inv['both']['pooled']['frac'][::4]==[.45429,1.]
a=read('bass/results.json')
assert not a['pass'] and a['trainRows']==9034 and a['gradients']['max_error']<1e-7
for seed,studies in a['runs'].items():
    t=read('bass/transfer.json')[seed]
    assert len(t['by_player'])==7 and t['timing']['q8']['test']==studies['memory']['q8']
    assert len(read('bass/precision.json')[seed]['truncated'])==5
    for r in [t['summary'],{k:v['q8']for k,v in studies.items()}]:
        assert sum(q['n']for q in r['memory'].values())==7088
        assert all(r['running'][w][k]<r['memory'][w][k] for w in ('4','5') for k in ('nll','brier'))
s=read('physical/sealed.json')
assert s['archive']==archive and s['parent']==spec['parent'] and s['runtime']==digest(D/'physical/reduced61.py')
p=s['summary']
assert p['n']==p['off_equal']==68 and p['routes']=={'declined':34,'2x2':6,'2x3':15,'full':9,'3x2':4}
assert not p['prototype_diff'] and not p['arrivals'] and p['enough_before']==p['enough_after']==65
a=read('arrival/'+player.name+'.json')
assert a['archive']==archive and a['base']==spec['parent'] and a['module']==digest(player/'r061/arrival61.py')
for k,(n,prior,now) in dict(dev=(8,9,13),held=(48,96,96),prior=(18,30,32)).items():
    s=a['totals'][k]
    assert not s['issues'] and (s['played'],s['before'],s['after'])==(n,prior,now)
order=read('arrival/'+player.name+'-order.json')
assert order['seal']==archive and len(order['rows'])==4
for r in order['rows']:
    assert r['held_key']==55 and r['held_finger']==1 and all(r['directions_adjacent']) and min(r['grip_ms'])>=80
clock=read('clock061.json')
assert clock['checkpoint']==seal and len({(r['sig'],r['bpm'])for r in clock['rows']})==8
assert max(clock['prefixRangeMs'])<2.5
assert all(r['status']=='played' and r['roll']['median']<100 for r in clock['rows']+list(clock['ordinary'].values()))
assert clock['ordinary']['wave']['trill']['median']<95
stress=read('stress.json')
assert stress['player']==seal and stress['boundary_gaps']==5760 and 77<=stress['min_ms']<stress['max_ms']<=236
reg=read('regression.json')
assert reg['archive']==archive and not reg['summary']['bad'] and len(reg['jobs'])==400
prior=L.parent/'round060/regression.jsonl'
assert reg['prior']==digest(prior)
changed=[]
for row,a,b in zip(reg['jobs'],prior.read_bytes().splitlines(),(L/'regression.jsonl').read_bytes().splitlines(),strict=True):
    old,new=json.loads(a),json.loads(b)
    assert not row['bad'] and row['midi']==new['midi']
    if row['same']:continue
    changed.append(row['case'])
    assert old['tempo']==new['tempo'] and old['written']==new['written']
    delta=[(x,y) for x,y in zip(old['hands'],new['hands'],strict=True)if x!=y]
    assert len(delta)==1
    x,y=delta[0]
    assert dict(x,end=y['end'])==y and x['hand']=='R' and y['end']>x['end']
assert changed==['new-34','new-35','stress-191']
accepted=read('accepted.json')
assert accepted['archive']==archive and accepted['native']==185 and accepted['bridge']==220
assert accepted['invalid']==read('../round060/accepted.json')['invalid']
long=read('long.json')
assert long['archive']==archive and long['baseline']==spec['parent'] and not long['lost']
assert long['summary']['requests']==240 and not long['summary']['issues'] and long['summary']['seams']==120
assert long['contacts']==[{'total':60,'ok':40},{'total':60,'ok':60}]
assert len(long['changed'])==20 and {r['index'] for r in long['changed']}=={14,20}
for r in long['changed']:
    assert r['same_attacks'] and not any(r['delta'][k]for k in ('lost_motion','lost_support','lost_prior','tempo','registration'))
takes,old,worker,routes,route,fresh=[read(x+'.json') for x in ('takes','before','worker','routes','route','fresh')]
assert takes['checkpoint']==routes['info']['checkpoint']==worker['checkpoint']==seal
assert old['checkpoint']==worker['previous']==routes['prior']
assert worker['session']==routes['info']['session']==route['session']==fresh['session']
assert routes['count']==369
assert set(worker['cases'])==set(takes['cases'])==set(route['probes'])==set(takes['fragments'])
for k,r in worker['cases'].items():
    assert r['midi']==takes['cases'][k]['sha256'] and r['prior']==old['cases'][k]['sha256']
    assert route['probes'][k]['scheduledExactly']
    for data,field in [(old,'prior'),(takes,'midi')]:
        folder=L/('takes-player-'+data['checkpoint'][:12])
        assert digest(folder/(k+'.mid'))==r[field]
assert len(worker['cases'])==11 and len(fresh['observed'])==7 and not fresh['errors']
assert {k for k,r in worker['cases'].items()if r['midi']!=r['prior']}=={
    'return-r061-held','return-r061-short','return-r061-brush','source-r061-bass'}
for name,r in fresh['observed'].items():
    assert r['hit'] in r['replies'] and r['fixed']==(name in ('wave','short','bass'))
    if r['fixed']:assert r['identical'] and r['hit']['midi']==worker['cases']['source-r061-'+name]['midi']
links=json.loads((L/'links.json').read_bytes())
assert links['checkpoint']==seal and len(links['takes'])==369 and links['maxErrorMs']<=2.500001
assert all(links['takes'][k]==v for k,v in takes['fragments'].items())
audio=read('audio.json')
assert audio['checkpoint']==seal and len(audio['files'])==8
for k,r in audio['files'].items():
    path=L/(k+'.wav')
    assert digest(path)==r['sha256']
    with wave.open(str(path))as w:
        assert w.getnchannels()==2 and w.getframerate()==44100 and abs(w.getnframes()/44100-r['duration'])<.001
e=read('acoustic.json')
assert all(e[k]['restrikes']==e[k]['strongerThanOriginal']==e[k]['strongerThanMidpoint'] for k in ('held','short'))
assert e['bass']['relative']>.2
receipt=dict(checkpoint=seal,archive=archive,session=worker['session'],files={
    str(f.relative_to(D)):digest(f) for f in sorted(D.rglob('*'))
    if f.is_file()and (f.suffix in ('.py','.mjs','.json','.md')or f.name=='SHA256SUMS')and f.name!='receipt.json'})
if '--check' in sys.argv:
    print(seal,'verified')
    raise SystemExit
out=D/'receipt.json'
if out.exists():assert read('receipt.json')==receipt,'Study inputs changed. Review before issuing a new receipt.'
else:out.write_text(json.dumps(receipt,indent=1)+'\n')
print(seal,len(receipt['files']),'source and evidence files verified')
