"""Check parent and reader bytes, motion decisions, replay, worker and sampler evidence."""
from pathlib import Path
from hashlib import sha256
import gzip,json,sys,wave,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
def read(k):return json.loads((D/k).read_bytes())
def sha(f):return sha256(f.read_bytes()).hexdigest()
spec=read('candidate.json')
parent_spec=read('../round066/candidate.json')
player=L/spec['source']
seal,archive=spec['checkpoint'],spec['after_sha256']
assert __debug__ and sha(player.with_suffix('.zip'))==archive
assert sha(L.parent/'round066'/(parent_spec['source']+'.zip'))==spec['parent']==parent_spec['after_sha256']
with zipfile.ZipFile(player.with_suffix('.zip'))as z:
    for k in z.namelist():
        if not k.endswith('/'):assert z.read(k)==(player/k).read_bytes()
    manifest=json.loads(z.read('r067/manifest.json'))
    assert manifest['sha256']==seal and manifest['parent_zip']==spec['parent']
    for k,h in manifest['files'].items():assert sha(player/k)==h
    with zipfile.ZipFile(L.parent/'round066'/(parent_spec['source']+'.zip'))as parent:
        prior=json.loads(parent.read('r066/manifest.json'))['files']
        edits={k for k,h in manifest['files'].items()if prior.get(k)!=h}
        assert edits=={'README.md','reader.py','r024/strokes/strokes24.py','r028/ground28.py',
                       'r054/ending54.py','r054/flow54.py','r054/perform54.py'}
        assert set(prior)==set(manifest['files'])
sys.path.insert(0,str(D/'hand'))
import capture67,draw67
from collections import Counter
lower=read('hand/lower.json')
assert lower['archive']==archive and lower['released']
low=lower['matched']
assert low['proposed'][1][0]-low['fixed'][1][0]==7 and len(low['checks'])==20
assert all(not a and b for t,a,b in low['checks'])
totals=Counter();classes=Counter();counts=Counter()
for panel in (*capture67.keys,'contrast'):
    study=read('hand/'+panel+'.json')
    assert study['archive']==archive and study['parent']==spec['parent']and not study['problems']
    s=study['summary']
    assert not s.get('matchedRefusal') and not s.get('ineligible')
    assert s['old_roll']==s['roll'] and s['old_link']==s['link']
    assert s['ending']-s['old_ending']==len(study['effects'])==s['changed']
    if panel!='contrast':
        totals.update(s)
        classes.update(study['distribution'])
    else:
        assert s['calls']==200 and s['old_ending']==78 and s['ending']==92 and s['roll']==88
        assert all(r['context']['figure']=='763' for r in study['effects'])
    assert all(x[1:]==[['motion'],['motion']]for x in study['warnings'])
    assert len(study['warnings'])==dict(ordinary=3,fresh=3,new=1,contrast=1).get(panel,0)
    effects={r['name']:r for r in study['effects']}
    def rows(v):
        return draw67.get(v)if panel=='contrast'else capture67.get(v,panel)
    left,right=rows('066'),rows('067')
    assert len(left)==len(right)==s['calls']
    for a,b in zip(left,right,strict=True):
        name=str(a['i'])+'-'+a['arm']
        assert a['i']==b['i'] and a['arm']==b['arm']
        if b['issues']:
            assert b['raw']==read('hand/handoff067.json')['rows'][name]['midi']
        if name not in effects:
            assert a['raw']==b['raw']
            continue
        item=effects[name]
        assert all(item[field]for field in ('sameApproach','sameFingers','sameVoicing','sameClock','sameLeft','arrival'))
        assert item['ring']>=150 and item['before']==a['raw']!=b['raw']==item['midi']
        assert item['old']=='plain'and item['heard']!='plain'
        if panel!='contrast':counts[item['heard']]+=1
assert totals['calls']==2592 and totals['roll']==605 and totals['old_ending']==548
assert classes['seventh|spread|plain|spread']>0
print(totals,counts)
clock=read('clock067.json')
assert clock['checkpoint']==seal and max(clock['prefixRangeMs'])<2.5
for rows in (clock['rows'],clock['grouped']):
    assert len(rows)==len({(r['sig'],r['bpm'])for r in rows})==8
    assert all(r['status']=='played'and r['roll']['median']<100 for r in rows)
attacks=[r['cells'][0]['partners'][0] for r in clock['grouped']]
assert all(r['index']==8 and r['pitch']==72 for r in attacks)
assert max(r['ms'] for r in attacks)-min(r['ms'] for r in attacks)<.5
assert clock['ordinary']['wave']['trill']['median']<95
reg=read('regression.json')
assert reg['prior']==sha(L.parent/'round066/regression.jsonl')==sha(L/'regression.jsonl')
assert reg['archive']==archive and reg['summary']['identical']==len(reg['jobs'])==400
for r,line in zip(reg['jobs'],(L/'regression.jsonl').read_bytes().splitlines(),strict=True):
    assert r['same'] and not r['bad'] and r['midi']==json.loads(line)['midi']
accepted=read('accepted.json')
assert accepted['archive']==archive and accepted['native']==185 and accepted['bridge']==220
assert accepted['invalid']==read('../round066/accepted.json')['invalid']
takes,old,worker,routes,route,fresh=[read(x+'.json') for x in ('takes','before','worker','routes','route','fresh')]
assert takes['checkpoint']==routes['info']['checkpoint']==worker['checkpoint']==seal
assert old['checkpoint']==worker['previous']==routes['prior']==parent_spec['checkpoint']
assert routes['info']['ui']==read('../round066/routes.json')['info']['ui']
assert worker['session']==routes['info']['session']==route['session']==fresh['session']
assert routes['count']==416 and len(takes['cases'])==len(takes['promptParity'])==7
assert set(worker['cases'])==set(takes['cases'])==set(route['probes'])==set(takes['fragments'])
assert len(fresh['observed'])==7 and not fresh['errors']
for tag,r in worker['cases'].items():
    name=tag.removeprefix('source-r067-')
    example=takes['cases'][tag]
    assert r['midi']==example['sha256'] and r['prior']==old['cases'][tag]['sha256']
    assert (r['midi']==r['prior'])==(name=='control')
    original=old['cases'][tag]
    assert example['lower']==original['lower'] and example['prior']==original['prior']
    assert example['end'] and bool(original['end'])==(name=='control')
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
assert links['checkpoint']==seal and len(links['takes'])==416 and links['maxErrorMs']<=2.500001
assert all(links['takes'][k]==v for k,v in takes['fragments'].items())
audio=read('audio.json')
assert audio['checkpoint']==seal and len(audio['files'])==13
for k,r in audio['files'].items():
    path=L/(k+'.wav')
    assert sha(path)==r['sha256']
    with wave.open(str(path))as w:
        assert w.getnchannels()==2 and w.getframerate()==44100 and abs(w.getnframes()/44100-r['duration'])<.001
assert len(audio['windows'])==6 and audio['control']['rms']<1.e-5
for w in audio['windows']:
    assert w['landing']['rms']>1e-5 and w['prior']['rms']<1.e-5
    assert w['whole']['first']>=w['at']-w['start']-.005
    assert w['instrument']==takes['cases']['source-r067-'+w['name']]['instrument']
assert takes['cases']['source-r067-major']['sha256']==lower['midi']
receipt=dict(checkpoint=seal,archive=archive,session=worker['session'],files={
    str(f.relative_to(D)):sha(f) for f in sorted(D.rglob('*'))
    if f.is_file() and f.suffix in ('.py','.mjs','.json','.md','.txt')and f.name!='receipt.json'})
if '--check' not in sys.argv:
    out=D/'receipt.json'
    if out.exists():assert read('receipt.json')==receipt,'Inputs changed. Check before issuing another receipt.'
    else:out.write_text(json.dumps(receipt,indent=1)+'\n')
print(seal,len(receipt['files']),'source and evidence files verified')
