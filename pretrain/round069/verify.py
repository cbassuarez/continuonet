"""Check parent and reader bytes, motion decisions, replay, worker and sampler evidence."""
from pathlib import Path
from hashlib import sha256
import gzip,json,sys,wave,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
def read(k):return json.loads((D/k).read_bytes())
def sha(f):return sha256(f.read_bytes()).hexdigest()
spec=read('candidate.json')
parent_spec=read('../round068/candidate.json')
player=L/spec['source']
seal,archive=spec['checkpoint'],spec['after_sha256']
assert __debug__ and sha(player.with_suffix('.zip'))==archive
assert sha(L.parent/'round068'/(parent_spec['source']+'.zip'))==spec['parent']==parent_spec['after_sha256']
with zipfile.ZipFile(player.with_suffix('.zip'))as z:
    for k in z.namelist():
        if not k.endswith('/'):assert z.read(k)==(player/k).read_bytes()
    manifest=json.loads(z.read('r069/manifest.json'))
    assert manifest['sha256']==seal and manifest['parent_zip']==spec['parent']
    for k,h in manifest['files'].items():assert sha(player/k)==h
    with zipfile.ZipFile(L.parent/'round068'/(parent_spec['source']+'.zip'))as parent:
        prior=json.loads(parent.read('r068/manifest.json'))['files']
        edits={k for k,h in manifest['files'].items()if prior.get(k)!=h}
        added={'r069/brush69.py','r069/meet69.py','r069/plan69.py'}
        assert edits==added|{'README.md','reader.py','r024/strokes/strokes24.py','r054/flow54.py',
                              'r054/perform54.py','r066/hold66.py','play.py'}
        assert set(prior)|added==set(manifest['files'])
        for k in added:assert z.read(k)==(D/Path(k).name).read_bytes()
sys.path.insert(0,str(D/'hand'))
import panel69,confirm69
from collections import Counter
a0,b0=[read('hand/handoff'+v+'.json')for v in ('068','069')]
assert a0['archive']==spec['parent'] and b0['archive']==archive
assert len(a0['rows'])==len(b0['rows'])==12
for k,r in a0['rows'].items():
    heard=b0['rows'][k]
    assert min(r['overlapMs'],heard['overlapMs'])>=80
    assert all(v==heard[x]for x,v in r.items()if x not in ('midi','overlapMs'))
adverse=read('hand/adverse.json')
assert adverse['archive']==archive and len(adverse['cases'])==12
for trial in adverse['cases']:
    assert trial['maxRangeMs']<3 and len(trial['corruptions'])==10
    assert len(trial['elapsedMs'])==len(adverse['bpms'])==6
span=read('hand/span.json')
assert span['archive']==archive and len(span['tests'])==56
assert span['counts']==dict(seventh=40,short=4,gain=4,changed=7,flow=16,reversals=3)
assert all(min(r['now'])>=80 and not r['issues'] and not r['warnings']for r in span['tests'])
totals=Counter();patterns=Counter();warnings=set()
for panel in (*panel69.panels,'unseen','confirm'):
    study=read('hand/'+panel+'.json')
    assert study['archive']==archive and study['parent']==spec['parent']and not study['problems']
    assert study['detector']==sha(D.parent/'round057/brush/measure.py')
    t=study['total']
    assert not t.get('refused') and all(t['old_'+k]==t[k]for k in ('roll','link','ending'))
    assert t.get('changed',0)==len(study['changes'])==t.get('brush',0)+t.get('support',0)
    if panel=='confirm':
        assert totals['calls']==3632 and t['calls']==320 and t['brush']>=1
        inputs=confirm69.jobs()
        old,new=map(confirm69.get,('068','069'))
    else:
        inputs=panel69.jobs(panel)
        old,new=(panel69.get(ver,panel)for ver in ('068','069'))
    changes={r['name']:r for r in study['changes']}
    assert len(new)==t['calls']
    for (i,arm,cfg),a,b in zip(inputs,old,new,strict=True):
        name=f'{i}-{arm}'
        assert (a['i'],a['arm'])==(b['i'],b['arm'])==(i,arm)
        assert a['issues']==b['issues']
        if a['issues']:warnings.add(panel+'/'+name)
        if a['raw']==b['raw']:assert name not in changes;continue
        c=changes[name]
        assert c['sameVoicing'] and c['sameContacts'] and c['sameEarlierMotion']
        assert c['midi']==b['raw'] and c['source']==a['raw'] and c['maxTempoShift']<2.501
        if c['action']=='support':
            assert c['before'][1]==0 and c['after'][1]>=80 and c['old']['pitch']==77
        else:
            assert c['action']=='brush' and c['detected']=='triple_alternating'
            assert min(c['lifts'])>=50 and min(c['overlap'])>=32 and min(c['gaps'])>60
            assert c['pitches'][:3]==c['pitches'][3:6][::-1]==c['pitches'][6:]
            patterns[c['pattern']]+=1
    totals.update(t)
assert warnings==set(b0['rows'])and totals['calls']==3952
assert totals['support']==1 and patterns['rising'] and patterns['falling']
later=read('hand/after.json')
assert later['archive']==archive and len(later['rows'])==totals['brush']
assert later['counts']['laterChanges']==39
for r in later['rows'].values():
    assert not r['pitchChanges'] and r['sameBlockPitches'] and r['maxSamePitchShiftMs']<4.06
print(totals,patterns)
clock=read('clock069.json')
assert clock['checkpoint']==seal and max(clock['prefixRangeMs'])<2.5
for rows in (clock['rows'],clock['grouped']):
    assert len(rows)==len({(r['sig'],r['bpm'])for r in rows})==8
    assert all(r['status']=='played'and r['roll']['median']<100 for r in rows)
attacks=[r['cells'][0]['partners'][0] for r in clock['grouped']]
assert all(r['index']==8 and r['pitch']==72 for r in attacks)
assert max(r['ms'] for r in attacks)-min(r['ms'] for r in attacks)<.5
assert clock['ordinary']['wave']['trill']['median']<95
reg=read('regression.json')
assert reg['prior']==sha(L.parent/'round068/regression.jsonl')==sha(L/'regression.jsonl')
assert reg['archive']==archive and reg['summary']['identical']==len(reg['jobs'])==400
for r,line in zip(reg['jobs'],(L/'regression.jsonl').read_bytes().splitlines(),strict=True):
    assert r['same'] and not r['bad'] and r['midi']==json.loads(line)['midi']
accepted=read('accepted.json')
assert accepted['archive']==archive and accepted['native']==185 and accepted['bridge']==220
assert accepted['invalid']==read('../round068/accepted.json')['invalid']
takes,old,worker,routes,route,fresh=[read(x+'.json') for x in ('takes','before','worker','routes','route','fresh')]
assert takes['checkpoint']==routes['info']['checkpoint']==worker['checkpoint']==seal
assert old['checkpoint']==worker['previous']==routes['prior']==parent_spec['checkpoint']
assert routes['info']['ui']==read('../round068/routes.json')['info']['ui']
assert worker['session']==routes['info']['session']==route['session']==fresh['session']
assert routes['count']==430 and len(takes['cases'])==7 and len(takes['promptParity'])==9
assert set(worker['cases'])==set(takes['cases'])==set(route['probes'])==set(takes['fragments'])
assert set(worker['extra'])==set(takes['extra'])and len(takes['extra'])==2
assert len(fresh['observed'])==7 and not fresh['errors']
packed=json.loads((L/('takes-player-'+seal[:12])/'source.json').read_bytes())
for area in ('cases','extra'):
    for tag,r in worker[area].items():
        name=tag.removeprefix('source-r069-')
        example=takes[area][tag]
        original=old[area][tag]
        assert r['midi']==example['sha256'] and r['prior']==original['sha256']
        assert (r['midi']==r['prior'])==(name in ('control','major'))
        assert example['lower']==original['lower'] and example['contacts']==original['contacts']==r['notes']
        assert not example['performance']['explicit']
        assert all(takes['promptParity'][name][k]for k in ('sameMidi','sameHands'))
        for data,field in [(old,'prior'),(takes,'midi')]:
            folder=L/('takes-player-'+data['checkpoint'][:12])
            assert sha(folder/(tag+'.mid'))==r[field]
        if name in ('support','major','control'):
            assert min(example['joins'][0]['coverage'])>=80
            if name=='support':assert original['joins'][0]['coverage'][0]==0
        else:
            g=example['gesture']
            assert len(g['voice'])==9 and g['voice'][:3]==g['voice'][3:6][::-1]==g['voice'][6:]
        if area=='extra':continue
        shown=route['probes'][tag]
        assert shown['scheduledExactly'] and shown['drawn'] and shown['scheduled']>=shown['expectedThrough']
        take=packed['takes'][tag]['take']
        # Check that the sampler was actually scheduled to the end of all three strokes.
        stop=example['gesture'].get('times',[example['at']])[-1]
        assert shown['scheduled']>=sum(n[1]<=stop+1e-5 for n in take['notes'])
        again=fresh['observed'][name]
        assert again['hit'] in again['replies'] and again['fixed'] and again['identical'] and again['hit']['midi']==r['midi']
links=json.loads((L/'links.json').read_bytes())
assert links['checkpoint']==seal and len(links['takes'])==430 and links['maxErrorMs']<=2.500001
assert all(links['takes'][k]==v for k,v in takes['fragments'].items())
audio=read('audio.json')
assert audio['checkpoint']==seal and len(audio['files'])==15
for k,r in audio['files'].items():
    path=L/(k+'.wav')
    assert sha(path)==r['sha256']
    with wave.open(str(path))as w:
        assert w.getnchannels()==2 and w.getframerate()==44100 and abs(w.getnframes()/44100-r['duration'])<.001
assert len(audio['windows'])==7 and audio['control']['rms']<1.e-5
for w in audio['windows']:
    assert w['landing']['rms']>1e-5 and w['prior']['rms']<1.e-5
    assert w['whole']['first']>=w['at']-w['start']-.005
    assert w['instrument']=={**takes['cases'],**takes['extra']}['source-r069-'+w['name']]['instrument']
for tag,case in {**takes['cases'],**takes['extra']}.items():
    if tag.endswith('-major'):continue
    assert audio['files'][tag.replace('source-', 'continuonet-')+'-full']['duration']>case['seconds']+.9
receipt=dict(checkpoint=seal,archive=archive,session=worker['session'],files={
    str(f.relative_to(D)):sha(f) for f in sorted(D.rglob('*'))
    if f.is_file() and f.suffix in ('.py','.mjs','.json','.md','.txt')and f.name!='receipt.json'})
if '--check' not in sys.argv:
    out=D/'receipt.json'
    if out.exists():assert read('receipt.json')==receipt,'Inputs changed. Check before issuing another receipt.'
    else:out.write_text(json.dumps(receipt,indent=1)+'\n')
print(seal,len(receipt['files']),'source and evidence files verified')
