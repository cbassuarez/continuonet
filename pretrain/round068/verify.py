"""Check parent and reader bytes, motion decisions, replay, worker and sampler evidence."""
from pathlib import Path
from hashlib import sha256
import gzip,json,sys,wave,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
def read(k):return json.loads((D/k).read_bytes())
def sha(f):return sha256(f.read_bytes()).hexdigest()
spec=read('candidate.json')
parent_spec=read('../round067/candidate.json')
player=L/spec['source']
seal,archive=spec['checkpoint'],spec['after_sha256']
assert __debug__ and sha(player.with_suffix('.zip'))==archive
assert sha(L.parent/'round067'/(parent_spec['source']+'.zip'))==spec['parent']==parent_spec['after_sha256']
with zipfile.ZipFile(player.with_suffix('.zip'))as z:
    for k in z.namelist():
        if not k.endswith('/'):assert z.read(k)==(player/k).read_bytes()
    manifest=json.loads(z.read('r068/manifest.json'))
    assert manifest['sha256']==seal and manifest['parent_zip']==spec['parent']
    for k,h in manifest['files'].items():assert sha(player/k)==h
    with zipfile.ZipFile(L.parent/'round067'/(parent_spec['source']+'.zip'))as parent:
        prior=json.loads(parent.read('r067/manifest.json'))['files']
        edits={k for k,h in manifest['files'].items()if prior.get(k)!=h}
        assert edits=={'README.md','reader.py','r024/strokes/strokes24.py','r059/free59.py',
                       'r054/ending54.py','r054/perform54.py','r068/tie68.py'}
        assert set(prior)|{'r068/tie68.py'}==set(manifest['files'])
        assert z.read('r068/tie68.py')==(D/'tie68.py').read_bytes()
sys.path.insert(0,str(D/'hand'))
import capture68,contrast68,later68,transfer68
from collections import Counter
studies=read('study/counts.json')
for name,path in [('PLAN.md',D/'study'),('over68.py',D/'study'),('measure.py',D.parent/'round054/terminal')]:
    assert sha(path/name)==studies['pins'][name]
assert [m['all']['grip']for m in studies['data'].values()]==[17,18,19]
assert all(m['all']['total']==173 and m['all']['repeat']==m['all']['turn']==0 for m in studies['data'].values())
fresh=read('hand/paired.json')
join=read('hand/support.json')
proof=read('hand/integrity.json')
assert fresh['archive']==join['archive']==proof['archive']==archive
assert len(proof['rows'])==3 and all(len(v['rejected'])==12 for v in proof['rows'].values())
a0,b0=[read('hand/handoff'+v+'.json')for v in ('067','068')]
assert a0['archive']==spec['parent'] and b0['archive']==archive
assert len(a0['rows'])==len(b0['rows'])==11
for k,r in a0['rows'].items():
    heard=b0['rows'][k]
    assert r['overlapMs']>=80 and all(v==heard[x]for x,v in r.items()if x!='midi')
totals=Counter();counts=Counter();warnings=set()
also={'contrast':contrast68,'later':later68,**{k:transfer68.Panel(k)for k in transfer68.T}}
for panel in (*capture68.keys,*also):
    study=read('hand/'+panel+'.json')
    assert study['archive']==archive and study['parent']==spec['parent']and not study['problems']
    s=study['summary']
    assert not s.get('matchedRefusal') and not s.get('ineligible')
    assert s['old_roll']==s['roll'] and s['old_link']==s['link']
    changes=s.get('changed',0)
    assert s['ending']-s['old_ending']+s.get('fullRequest',0)==len(study['effects'])==changes==s.get('tie',0)
    if panel not in also:
        totals.update(s)
    else:
        observed=fresh['panels'][panel]
        summary=observed['calls']['all']
        assert observed['seeds']['seeds']==50
        assert summary['calls']==s['calls']==(100 if panel in transfer68.T else 200)
        assert summary['after']==s['ending'] and summary['before']==s['old_ending']
        assert summary['exactAfter']>=summary['exactBefore']
        assert join['panels'][panel]['counts']['resolved']==100
    assert all(x[1:]==[['motion'],['motion']]for x in study['warnings'])
    warnings.update(x[0]for x in study['warnings'])
    effects={r['name']:r for r in study['effects']}
    def rows(v):
        return also[panel].get(v) if panel in also else capture68.get(v,panel)
    left,right=rows('067'),rows('068')
    assert len(left)==len(right)==s['calls']
    for a,b in zip(left,right,strict=True):
        name=str(a['i'])+'-'+a['arm']
        assert a['i']==b['i'] and a['arm']==b['arm']
        if b['issues']:
            assert b['raw']==read('hand/handoff068.json')['rows'][name]['midi']
        if name not in effects:
            assert a['raw']==b['raw']
            continue
        item=effects[name]
        assert all(item[field]for field in ('sameApproach','sameFingers','sameVoicing','sameClock','sameLeft','arrival'))
        assert item['ring']>=150 and item['before']==a['raw']!=b['raw']==item['midi']
        assert item['old']=='plain' or (item['old']=='neighbor' and item['heard']==item['want'])
        assert item['heard']in ('neighbor','flourish','combined') and len(item['moving'])==2
        assert item['carried']==[item['steady'][2]] and item['steady'][2]not in item['moving']
        assert item['pitches'][-1]==item['principal'] and all(60<x<155 for x in item['gaps'])
        if panel not in also:counts[item['heard']]+=1
assert warnings==set(b0['rows'])
assert totals['calls']==2592 and totals['roll']==605 and totals['link']==10 and totals['old_ending']==588
assert totals['ending']==634 and totals['inside']==24 and totals['changed']==48
assert fresh['transposed']['calls']==400 and fresh['seeds']['seeds']==200
assert fresh['transposed']['nowCombined']>fresh['transposed']['priorCombined']
assert fresh['panels']['contrast']['calls']['all']['nowCombined']==32
assert fresh['panels']['later']['calls']['all']['nowCombined']==28
print(totals,counts)
clock=read('clock068.json')
assert clock['checkpoint']==seal and max(clock['prefixRangeMs'])<2.5
for rows in (clock['rows'],clock['grouped']):
    assert len(rows)==len({(r['sig'],r['bpm'])for r in rows})==8
    assert all(r['status']=='played'and r['roll']['median']<100 for r in rows)
attacks=[r['cells'][0]['partners'][0] for r in clock['grouped']]
assert all(r['index']==8 and r['pitch']==72 for r in attacks)
assert max(r['ms'] for r in attacks)-min(r['ms'] for r in attacks)<.5
assert clock['ordinary']['wave']['trill']['median']<95
reg=read('regression.json')
assert reg['prior']==sha(L.parent/'round067/regression.jsonl')==sha(L/'regression.jsonl')
assert reg['archive']==archive and reg['summary']['identical']==len(reg['jobs'])==400
for r,line in zip(reg['jobs'],(L/'regression.jsonl').read_bytes().splitlines(),strict=True):
    assert r['same'] and not r['bad'] and r['midi']==json.loads(line)['midi']
accepted=read('accepted.json')
assert accepted['archive']==archive and accepted['native']==185 and accepted['bridge']==220
assert accepted['invalid']==read('../round067/accepted.json')['invalid']
takes,old,worker,routes,route,fresh=[read(x+'.json') for x in ('takes','before','worker','routes','route','fresh')]
assert takes['checkpoint']==routes['info']['checkpoint']==worker['checkpoint']==seal
assert old['checkpoint']==worker['previous']==routes['prior']==parent_spec['checkpoint']
assert routes['info']['ui']==read('../round067/routes.json')['info']['ui']
assert worker['session']==routes['info']['session']==route['session']==fresh['session']
assert routes['count']==423 and len(takes['cases'])==len(takes['promptParity'])==7
assert set(worker['cases'])==set(takes['cases'])==set(route['probes'])==set(takes['fragments'])
assert len(fresh['observed'])==7 and not fresh['errors']
for tag,r in worker['cases'].items():
    name=tag.removeprefix('source-r068-')
    example=takes['cases'][tag]
    assert r['midi']==example['sha256'] and r['prior']==old['cases'][tag]['sha256']
    assert (r['midi']==r['prior'])==(name=='control')
    original=old['cases'][tag]
    assert example['lower']==original['lower'] and example['prior']==original['prior']
    assert example['end'] and bool(original['end'])==(name in ('through','control'))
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
assert links['checkpoint']==seal and len(links['takes'])==423 and links['maxErrorMs']<=2.500001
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
    assert w['instrument']==takes['cases']['source-r068-'+w['name']]['instrument']
for key,tag in zip(('0-670261','1-670261','0-670012'),('major','minor','through'),strict=True):
    ex=takes['cases']['source-r068-'+tag]
    assert ex['sha256']==proof['rows'][key]['midi'] and ex['end']['tie68']['steady']==67
receipt=dict(checkpoint=seal,archive=archive,session=worker['session'],files={
    str(f.relative_to(D)):sha(f) for f in sorted(D.rglob('*'))
    if f.is_file() and f.suffix in ('.py','.mjs','.json','.md','.txt')and f.name!='receipt.json'})
if '--check' not in sys.argv:
    out=D/'receipt.json'
    if out.exists():assert read('receipt.json')==receipt,'Inputs changed. Check before issuing another receipt.'
    else:out.write_text(json.dumps(receipt,indent=1)+'\n')
print(seal,len(receipt['files']),'source and evidence files verified')
