"""Check parent and reader bytes, motion decisions, replay, worker and sampler evidence."""
from pathlib import Path
from hashlib import sha256
import gzip,json,sys,wave,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
def read(k):return json.loads((D/k).read_bytes())
def sha(f):return sha256(f.read_bytes()).hexdigest()
spec=read('candidate.json')
parent_spec=read('../round065/candidate.json')
player=L/spec['source']
seal,archive=spec['checkpoint'],spec['after_sha256']
assert __debug__ and sha(player.with_suffix('.zip'))==archive
assert sha(L.parent/'round065'/(parent_spec['source']+'.zip'))==spec['parent']==parent_spec['after_sha256']
with zipfile.ZipFile(player.with_suffix('.zip'))as z:
    for k in z.namelist():
        if not k.endswith('/'):assert z.read(k)==(player/k).read_bytes()
    manifest=json.loads(z.read('r066/manifest.json'))
    assert manifest['sha256']==seal and manifest['parent_zip']==spec['parent']
    for k,h in manifest['files'].items():assert sha(player/k)==h
    for k in ('hand/hold66.py','release/ring66.py','release/ring66.json'):
        assert z.read('r066/'+Path(k).name)==(D/k).read_bytes()
    assert json.loads(z.read('r066/duration66.json'))==dict(ceilingMs=443.594)
for name,prefix in [('inventory',''),('groups','groups')]:
    study=read('release/'+name+'.json')
    assert study['method']==sha(D/'release'/('contact66.py'if not prefix else'gather66.py'))
    for w in ['12','24','36']:
        raw=gzip.decompress((L/'release'/(prefix+w+'.json.gz')).read_bytes())
        assert sha256(raw).hexdigest()==study['widths'][w]['sha256']
for k,h in read('release/trained.json')['pins'].items():assert sha(D/'release'/k)==h
scores=read('release/tests.json')
assert scores['source']==sha(D/'release/trained.json')
assert scores['method']==sha(D/'release/evaluate66.py')
fit=scores['tasks']['grip']['choice']
assert fit['winner']=='geometry' and fit['decisions']['geometry-q']['passed']
sys.path.insert(0,str(D/'hand'))
import capture66
from collections import Counter
neg=read('hand/integrity.json')
paired=read('hand/matched.json')
assert neg['archive']==paired['archive']==archive
totals=Counter()
changed=Counter()
for panel in capture66.keys:
    study=read('hand/'+panel+'.json')
    assert study['archive']==archive and study['parent']==spec['parent'] and not study['problems']
    s=study['summary']
    totals.update(s)
    changed.update(study['changes'])
    assert s['before_roll']+s.get('added_roll',0)==s['roll']==len(study['rolls'])
    assert s['before_ending']==s['ending'] and s['before_link']==s['link']
    assert study['after']['counts']['groups']==s['verified']==s['groups']
    assert sum(len(r['edits'])for r in study['rolls'])==s['extended']
    assert not any(study['changes'][key]for key in ('registration','bass','lost_prior','lost_motion','lost_support'))
    assert all(x[1:]==[['motion'],['motion']]for x in study['warnings'])
    assert len(study['warnings'])==dict(ordinary=3,fresh=3,new=1).get(panel,0)
    for version in ('065','066'):
        rows=capture66.get(version,panel)
        by={str(row['i'])+'-'+row['arm']:row for row in rows}
        assert len(by)==len(rows)==s['calls']
        for key,*_ in study['warnings']:
            hand=read('hand/handoff'+version+'.json')['rows'][key]
            assert by[key]['raw']==hand['midi'] and hand['finger']==1 and hand['track']==1
        for r in study['rolls']:
            source=by[r['job']]
            if source['trace'].get('roll'):assert source['trace']['roll']['mode']==r['mode']
            else:
                assert version=='065' and panel=='draw3' and r['job']=='20-654846'
                new=next(v for v in capture66.get('066',panel)if v['arm']=='654846')
                assert source['prior']==new['prior'] and source['real']==new['real']
                assert set(source['support'])==set(new['support'])
                for i,(degree,a,b) in source['support'].items():
                    d,u,v=new['support'][i]
                    assert degree==d and u>=min(80,a)and v>=min(80,b)
                pitches={(t,m)for t,u,m,h in capture66.pan.keys(new['rows'])if h==2}
                assert all((t,m)in pitches for t,m in source['prior'])
assert totals['calls']==2592 and totals['onlyReleases']*2>=totals['changed']
for label in ['missing key','early release','false score','false draw','false level','unplanned extension']:
    assert neg['results'][label]==totals['extended']
for name in ('ordinary','directed'):
    pairedSet=paired[name]
    assert pairedSet['riseNew']-pairedSet['riseOld']>=.10*pairedSet['rise']
    assert pairedSet['fallNew']>=pairedSet['fallOld']
print(totals,changed)
clock=read('clock066.json')
assert clock['checkpoint']==seal and max(clock['prefixRangeMs'])<2.5
for rows in (clock['rows'],clock['grouped']):
    assert len(rows)==len({(r['sig'],r['bpm'])for r in rows})==8
    assert all(r['status']=='played'and r['roll']['median']<100 for r in rows)
attacks=[r['cells'][0]['partners'][0] for r in clock['grouped']]
assert all(r['index']==8 and r['pitch']==72 for r in attacks)
assert max(r['ms'] for r in attacks)-min(r['ms'] for r in attacks)<.5
assert clock['ordinary']['wave']['trill']['median']<95
reg=read('regression.json')
assert reg['prior']==sha(L.parent/'round065/regression.jsonl')==sha(L/'regression.jsonl')
assert reg['archive']==archive and reg['summary']['identical']==len(reg['jobs'])==400
for r,line in zip(reg['jobs'],(L/'regression.jsonl').read_bytes().splitlines(),strict=True):
    assert r['same'] and not r['bad'] and r['midi']==json.loads(line)['midi']
accepted=read('accepted.json')
assert accepted['archive']==archive and accepted['native']==185 and accepted['bridge']==220
assert accepted['invalid']==read('../round065/accepted.json')['invalid']
takes,old,worker,routes,route,fresh=[read(x+'.json') for x in ('takes','before','worker','routes','route','fresh')]
assert takes['checkpoint']==routes['info']['checkpoint']==worker['checkpoint']==seal
assert old['checkpoint']==worker['previous']==routes['prior']==parent_spec['checkpoint']
assert routes['info']['ui']==read('../round065/routes.json')['info']['ui']
assert worker['session']==routes['info']['session']==route['session']==fresh['session']
assert routes['count']==409 and len(takes['cases'])==len(takes['promptParity'])==7
assert set(worker['cases'])==set(takes['cases'])==set(route['probes'])==set(takes['fragments'])
assert len(fresh['observed'])==7 and not fresh['errors']
for tag,r in worker['cases'].items():
    name=tag.removeprefix('source-r066-')
    example=takes['cases'][tag]
    assert r['midi']==example['sha256'] and r['prior']==old['cases'][tag]['sha256']
    assert (r['midi']==r['prior'])==(name=='control')
    assert bool(example['holds'])==(name!='control')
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
        assert j['before']==[60,65,67] and j['after']==[59 if name=='major'else 58,62,67]
        assert (j['bass'],j['to'])==(44,43) and min(j['coverage'])>=80
links=json.loads((L/'links.json').read_bytes())
assert links['checkpoint']==seal and len(links['takes'])==409 and links['maxErrorMs']<=2.500001
assert all(links['takes'][k]==v for k,v in takes['fragments'].items())
audio=read('audio.json')
assert audio['checkpoint']==seal and len(audio['files'])==15
for k,r in audio['files'].items():
    path=L/(k+'.wav')
    assert sha(path)==r['sha256']
    with wave.open(str(path))as w:
        assert w.getnchannels()==2 and w.getframerate()==44100 and abs(w.getnframes()/44100-r['duration'])<.001
pairs=[w for w in audio['windows']if 'changes'in w]
assert len(pairs)==7 and all(w['target']['rms']>1e-5 and w['target']['relative']>.05 for w in pairs)
assert audio['control']['rms']<1e-5
for w in pairs:
    assert w['prior']['rms']<1e-5
    assert abs(w['all']['first']+w['start']-w['from'])<.04
    assert min(r[2]for r in w['changes'])==w['from']
assert all(takes['promptParity'][name]['unrealized']['status']=='declined'for name in ('major','minor'))
receipt=dict(checkpoint=seal,archive=archive,session=worker['session'],files={
    str(f.relative_to(D)):sha(f) for f in sorted(D.rglob('*'))
    if f.is_file() and f.suffix in ('.py','.mjs','.json','.md','.txt')and f.name!='receipt.json'})
if '--check' not in sys.argv:
    out=D/'receipt.json'
    if out.exists():assert read('receipt.json')==receipt,'Inputs changed. Check before issuing another receipt.'
    else:out.write_text(json.dumps(receipt,indent=1)+'\n')
print(seal,len(receipt['files']),'source and evidence files verified')
