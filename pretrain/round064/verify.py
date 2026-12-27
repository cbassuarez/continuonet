"""Check parent and reader bytes, motion decisions, replay, worker and sampler evidence."""
from pathlib import Path
from hashlib import sha256
import gzip,json,sys,wave,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
def read(k):return json.loads((D/k).read_bytes())
def sha(f):return sha256(f.read_bytes()).hexdigest()
spec=read('candidate.json')
parent_spec=read('../round063/candidate.json')
player=L/spec['source']
seal,archive=spec['checkpoint'],spec['after_sha256']
assert __debug__ and sha(player.with_suffix('.zip'))==archive
assert sha(L.parent/'round063'/(parent_spec['source']+'.zip'))==spec['parent']==parent_spec['after_sha256']
with zipfile.ZipFile(player.with_suffix('.zip'))as z:
    for k in z.namelist():
        if not k.endswith('/'):assert z.read(k)==(player/k).read_bytes()
    manifest=json.loads(z.read('r064/manifest.json'))
    assert manifest['sha256']==seal and manifest['parent_zip']==spec['parent']
    for k,h in manifest['files'].items():assert sha(player/k)==h
    for k in ('move/guide64.py','line/law64.py','line/line64.json'):
        assert (D/k).read_bytes()==z.read('r064/'+Path(k).name)
    assert sha(D/'line/line64.json')=='2a89d7ecbeb1f8b4af62122e71e8361e0875c8633cd1e36bceb3c885747f7693'
trained=read('line/trained.json')
assert trained['fd']['directions']==83 and trained['fd']['maxError']<1e-8
for k,h in trained['pins'].items():assert sha(D/'line'/k)==h
for k,h in [('counts',read('line/inventory.json')['counts']),('train',trained['weights'])]:
    assert sha256(gzip.decompress((L/'line'/(k+'.json.gz')).read_bytes())).hexdigest()==h
assert read('line/results.json')['gates']['long-q']['passed']
pr=read('precision/training.json')
assert pr['schedule']==sha(D/'line/trained.json') and pr['method']==sha(D/'precision/train.py')
for k,r in pr['packed'].items():
    path=L/'precision'/(k+'.bin')
    assert sha(path)==r['sha256'] and path.stat().st_size==r['bytes'] and r['decoded']==4120
sc=read('precision/scores.json')
assert sc['method']==sha(D/'precision/measure.py') and sc['source']==sha(D/'precision/training.json')
assert sc['test']['metrics']['byte']['changed']==29 and sc['external']['metrics']['byte']['changed']==3
pc=read('precision/contacts.json')
assert pc['checkpoint']==seal and pc['weights']==sc['source']
assert pc['sums']['byte']['midi']==0 and pc['sums']['four']['midi']==8
assert len(pc['cases'])==9
plate=read('precision/plate.json')
assert plate['method']==sha(D/'precision/plate.py') and plate['study']==sha(D/'move/draw3.json') and plate['archive']==archive
assert len(plate['cases'])==76 and plate['summary']['midi']==3 and plate['summary']['changedLeads']==9
assert not any(v for k,v in plate['summary'].items()if k not in ('midi','hands','groups','changedLeads'))
sys.path.insert(0,str(D/'move'))
import capture64,draw64
guard=read('move/guard.json')
assert guard['archive']==archive and min(guard['rejections'].values())>=128
count=held=0
seeds=set()
for panel,expected in dict(ordinary=(384,48,3),fresh=(384,44,3),long=(240,118,0),new=(384,12,1),
                           draw1=(240,77,0),draw2=(240,74,0),draw3=(240,76,0)).items():
    r=read('move/'+panel+'.json')
    assert r['archive']==archive and r['parent']==spec['parent'] and not r['problems']
    g=guard['panels'][panel]['stats']
    s=r['summary']
    assert (s['calls'],s['roll'],len(r['warnings']))==expected
    assert s['before_roll']==len(r['rolls'])==s['roll']==g['rolls']
    assert s['groups']==s['verified']==sum(x['groups']for x in r['rolls'])
    count+=s['roll'];held+=g.get('anchored',0)
    assert not any(r['changes'][key]for key in ('registration','bass','lost_prior','lost_motion','lost_support'))
    if panel=='new':
        assert not s['changed']
    else:
        before,after=[r['paired'][a]for a in ('before','after')]
        for t in ('wave','last'):assert after[t]['repeat16']<before[t]['repeat16']*.5
        assert after['wave']['medians']['span']==before['wave']['medians']['span']
        assert after['wave']['runPerStroke']>=before['wave']['runPerStroke']*2/3
        assert min(r['stats'][j]for j in ('long','directShort','directFlat','fromPrevious'))>0
    assert all(x[1:]==[['motion'],['motion']]for x in r['warnings'])
    mod=draw64 if panel.startswith('draw')else capture64
    for version,candidate in [('063',parent_spec),('064',spec)]:
        data=mod.get(version,panel)
        assert len(data)==expected[0]
        by={str(x['i'])+'-'+x['arm']:x for x in data}
        assert len(by)==len(data)
        hand=read('move/handoff'+version+'.json')
        assert hand['archive']==candidate['after_sha256'] and len(hand['rows'])==7
        for key,*_ in r['warnings']:
            x=hand['rows'][key]
            assert x['midi']==by[key]['raw'] and x['finger']==1 and x['track']==1 and x['overlapMs']>80
        for m in r['rolls']:
            assert by[m['job']]['raw']==m['midi'if version=='064'else'old']
            assert m['gaps'][0]>60 and m['gaps'][-1]<=236 and m['pairMin']>=146
            if panel=='draw3' and version=='064':assert plate['cases'][m['job']]['byte']==m['midi']
    if mod is draw64:
        assert not seeds.intersection(x['arm']for x in data)
        seeds.update(x['arm']for x in data)
assert count==449 and held==2 and len(seeds)==720
clock=read('clock064.json')
assert clock['checkpoint']==seal and max(clock['prefixRangeMs'])<2.5
for rows in (clock['rows'],clock['grouped']):
    assert len(rows)==len({(r['sig'],r['bpm'])for r in rows})==8
    assert all(r['status']=='played'and r['roll']['median']<100 for r in rows)
attacks=[r['cells'][0]['partners'][0] for r in clock['grouped']]
assert all(r['index']==8 and r['pitch']==72 for r in attacks)
assert max(r['ms'] for r in attacks)-min(r['ms'] for r in attacks)<.5
assert clock['ordinary']['wave']['trill']['median']<95
reg=read('regression.json')
assert reg['prior']==sha(L.parent/'round063/regression.jsonl')==sha(L/'regression.jsonl')
assert reg['archive']==archive and reg['summary']['identical']==len(reg['jobs'])==400
for r,line in zip(reg['jobs'],(L/'regression.jsonl').read_bytes().splitlines(),strict=True):
    assert r['same'] and not r['bad'] and r['midi']==json.loads(line)['midi']
accepted=read('accepted.json')
assert accepted['archive']==archive and accepted['native']==185 and accepted['bridge']==220
assert accepted['invalid']==read('../round063/accepted.json')['invalid']
takes,old,worker,routes,route,fresh=[read(x+'.json') for x in ('takes','before','worker','routes','route','fresh')]
assert takes['checkpoint']==routes['info']['checkpoint']==worker['checkpoint']==seal
assert old['checkpoint']==worker['previous']==routes['prior']==parent_spec['checkpoint']
assert routes['info']['ui']==read('../round063/routes.json')['info']['ui']
assert worker['session']==routes['info']['session']==route['session']==fresh['session']
assert routes['count']==395 and len(takes['cases'])==len(takes['promptParity'])==9
assert set(worker['cases'])==set(takes['cases'])==set(route['probes'])==set(takes['fragments'])
assert len(fresh['observed'])==9 and not fresh['errors']
for tag,r in worker['cases'].items():
    name=tag.removeprefix('source-r064-')
    example=takes['cases'][tag]
    assert r['midi']==example['sha256'] and r['prior']==old['cases'][tag]['sha256']
    assert (r['midi']==r['prior'])==(name=='circle')
    assert pc['cases'][tag]['byte']['midi']==r['midi']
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
assert links['checkpoint']==seal and len(links['takes'])==395 and links['maxErrorMs']<=2.500001
assert all(links['takes'][k]==v for k,v in takes['fragments'].items())
audio=read('audio.json')
assert audio['checkpoint']==seal and len(audio['files'])==17
for k,r in audio['files'].items():
    path=L/(k+'.wav')
    assert sha(path)==r['sha256']
    with wave.open(str(path))as w:
        assert w.getnchannels()==2 and w.getframerate()==44100 and abs(w.getnframes()/44100-r['duration'])<.001
matched=[w for w in audio['windows']if 'groups'in w]
assert len(matched)==5 and all(w['sameTimes']and w['samePartners']for w in matched)
assert sum(w['groups']for w in matched)==186 and sum(len(w['moves'])for w in matched)==59
ablation=read('move/remember.json')
assert ablation['checkpoint']==seal
assert set(ablation['measures'])==set(takes['cases'])
for tag,r in ablation['measures'].items():
    assert r['normal']==takes['cases'][tag]['sha256']
    assert all(r[k]for k in ('sameTiming','samePartners','sameBass','sameRegistration'))
    assert bool(r['changes'])!=tag.endswith('circle')
for w in audio['windows']:
    assert w['target']['rms']>.01
    if w['name'].endswith('-memory'):
        assert w['same']['rms']<1e-5 and len(w['changes'])>=10
assert audio['control']['rms']<1e-5
receipt=dict(checkpoint=seal,archive=archive,session=worker['session'],files={
    str(f.relative_to(D)):sha(f) for f in sorted(D.rglob('*'))
    if f.is_file() and f.suffix in ('.py','.mjs','.json','.md','.txt')and f.name!='receipt.json'})
if '--check' not in sys.argv:
    out=D/'receipt.json'
    if out.exists():assert read('receipt.json')==receipt,'Inputs changed. Check before issuing another receipt.'
    else:out.write_text(json.dumps(receipt,indent=1)+'\n')
print(seal,len(receipt['files']),'source and evidence files verified')
