"""Pair played schedules before counting either held notes or regressions."""
import sys,json
from pathlib import Path
from collections import Counter,defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run import check,PLAYER,LOCAL,ROOT,D,trials,fp,digest,requests,read,PIN
check()
load=lambda name:list(map(json.loads,(LOCAL/(name+'.jsonl')).read_bytes().splitlines()))
x,y=load('old'),load('final')
override=read(LOCAL/'final-overrides.json')
assert len(override)==12 and all('midi' in v and not v['expected'] for v in override.values())
assert read(LOCAL/'old-overrides.json')==override
totals=defaultdict(Counter)
problems=[]
def pair(a,b):
    key=a['case']
    assert b['case']==key
    group=a['group']
    count=totals[group]
    count['requests']+=1
    r=dict(case=key)
    if 'refused' in a or 'refused' in b:
        r.update(previous=a.get('refused'),now=b.get('refused'))
        if 'refused' in b and 'refused' not in a:problems.append([key,'lost reading'])
        return r
    assert a['abc']==b['abc'] and a['request']==b['request']
    def broken(row):return sum(bool(v['obligation']) for v in row['sites'])
    for tag,row in [('before',a),('after',b)]:
        count[tag+'_misses']+=broken(row)
        r[tag]=dict(midi=row['midi'],slots=[dict(slot=s['slot'],faults=s['faults'],held=s['held'],degree=s['degree'],
                       marked=s['marked'],complete=not s['obligation']) for s in row['sites']],mode=row['mode'])
    assert [s['slot'] for s in a['sites']]==[s['slot'] for s in b['sites']]
    if broken(b)>broken(a):problems.append([key,'new join fault'])
    lost=[v for v in a['marks'] if v not in b['marks']]
    if lost:problems.append([key,'lost motion',lost])
    def earlier(row):
        return [n for n in row['contacts'] if n['tick']<a['start']]
    def touch(row):
        return [(n['tick'],n['pitch'],n['track']) for n in earlier(row)]
    def fingering(row):
        return [(n['tick'],n['pitch'],n['track'],n['finger']) for n in earlier(row)]
    delta=dict(midi=a['midi']!=b['midi'],hand=a['contacts']!=b['contacts'],tempo=a['tempo']!=b['tempo'],
               earlier=a['prefix']!=b['prefix'],earlier_attacks=touch(a)!=touch(b),earlier_fingers=fingering(a)!=fingering(b),
               lower=a['lower']!=b['lower'],token=a['token']!=b['token'])
    if delta['tempo'] or delta['lower']:problems.append([key,'tempo or lower'])
    if group in ('return','lead','response','split','terminal') and any(delta.values()):problems.append([key,'old behavior'])
    if group=='control' and key.endswith(('-pass','-reference','-skip')):
        if any(delta.values()) or a['required']!=b['required']:problems.append([key,'override'])
    if a['token'] and group in ('lead','response'):assert a['token']==b['token']
    r.update(changes=[k for k,v in delta.items() if v],marks=b['marks'],rehearsal=b['rehearsal'],start=b['earlier'])
    count.update(delta)
    count.update(played=1,sites=len(a['sites']),original_marks=len(a['marks']),lost_marks=len(lost),
                 delivered_before=a['mode']=='played',delivered_after=b['mode']=='played')
    if group=='original' and key.endswith(('-14','-15')):
        assert b['marks']==[[6,7,'cantizans',0,61,62]]
        r['earlier_deltas']=[dict(original=m,updated=n) for m,n in zip(earlier(a),earlier(b),strict=True) if m!=n]
    return r
rows=[pair(a,b) for a,b in zip(x,y,strict=True)]
assert len(rows)==len(list(requests()))==214
log=dict(archive=PIN,stage=digest(LOCAL/'final/r028/ground28.py'),panel=digest(trials),
         sources={p.name:digest(p) for p in sorted(D.glob('*.py'))},before=fp(x),after=fp(y),
         totals=totals,problems=problems,overrides=override,jobs=rows)
(D/'results.json').write_text(json.dumps(log,separators=(',',':'))+'\n')
print('problems',problems)
for tag,vals in totals.items():print(tag,dict(vals))
print('changed cases',[(r['case'],r['changes']) for r in rows if r.get('changes') and r['case'].startswith('original')])
assert not problems
