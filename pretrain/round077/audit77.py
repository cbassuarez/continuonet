"""Match against the same unmodified R075 calls, down to note releases and fingers."""
from collections import Counter,defaultdict
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import terminal77 as src
from terminal77 import D,PRE,pan
ARMS=('original','offset','independent')
MODES=('plain','spread','neighbor','flourish','combined')

def prep(a,b):
    move=b['reserved']
    assert a['faults'] and not b['faults'] and b['destination']['faults']==[]
    assert dict(a['destination'],faults=[])==b['destination']
    assert a['grips'][:-1]==b['grips'][:-1]
    start=b['starts'][0]
    assert move['stop']<=start
    def prefix(r):
        return sorted([v for v in r['previous']if v['tick']<start or v['track']!=2],
                      key=lambda v:(v['tick'],v['track'],v['pitch']))
    changed=[(x,y) for x,y in zip(prefix(a),prefix(b),strict=True)if x!=y]
    assert len(changed)==1
    x,y=changed[0]
    assert x['track']==2 and 'transfer'not in x and dict(x,finger=y['finger'])==y
    assert move==dict(tick=x['tick'],stop=x['end'],pitch=x['pitch'],before=x['finger'],after=y['finger'])
    assert x['finger']!=y['finger'] and not b['misses']
    return dict(previous=a['faults'],**move)
def notes(ns):
    return sorted((m,y)for x,y,m in ns)
def test(x,y):
    f,c,k=x['family'],x['score'],x['degree']
    a,b=x['reading'],y['reading']
    assert {**x,'reading':b}==y
    assert 'refusal'not in a and 'refusal'not in b
    for tag in ('identity','tempo','bass','starts','duration','labels'):
        assert a[tag]==b[tag],tag
    assert b['entry']==a['entry'] and not b['opposite']
    third=4 if k=='V'else 3
    assert len(b['labels'])==1
    row=b['labels'][0]
    assert row['level']=='terminal' and row['third']==third
    assert row['kind']==('phrygian' if f=='sixth' else 'half')
    assert row['pc']==(src.test.KEYS[c['key']][-1]if c['key']in src.test.KEYS else 11)
    assert b['ring']>=150 and not b['misses']
    if f=='seventh':
        before,after=a['overlap'],b['overlap']
        assert b['faults']==[] and after[-1]>=80
        assert all(t>=min(80,s) for s,t in zip(before,after,strict=True))
    old,new=a['contactsAtEnd'],b['contactsAtEnd']
    e=b['ending']
    mode=e['mode']if e else 'plain'
    msg=prep(a,b) if b['reserved']else None
    if not msg:
        for tag in ('previous','grips','destination','faults','fulfilled','misses'):assert a[tag]==b[tag],tag
    if e:
        assert not msg and not b['faults'] and a['raw']!=b['raw']
        assert b['entry']and e['fifth']['third']==third and e['fifth']['pc']==row['pc']
        assert abs(e['ring_ms']-b['ring'])<.01 and abs(e['settle_ms']-b['lastMs'])<.01
        assert e['added']==len(new)-len(old)==b['contacts']-a['contacts']
        if mode=='spread':
            assert notes(new)==notes(old) and new[0][0]==old[0][0]
        else:
            assert e['added']>=2 and [q[:1]+q[2:]for q in new[:len(old)]]==[q[:1]+q[2:]for q in old]
    elif not msg:assert a['raw']==b['raw']and old==new
    return dict(seed=c['seed'],degree=k,key=c['key'],family=f,mode=mode,wanted=b['desired'],
                prior=msg,missed=not b['entry'],changed=a['raw']!=b['raw'],
                ring=b['ring'],duration=b['duration'],settle=b['lastMs'],
                extra=b['contacts']-a['contacts'],fault=b['faults'],joint=b['overlap'],
                lowerShift=bool(b['grips'][-1]!=a['grips'][-1]),
                moves=mode in ('neighbor','flourish','combined'))
def summarize(rows):
    seeds=lambda subset:len({r['seed']for r in subset})
    stats={}
    for m in MODES:
        group=[r for r in rows if r['mode']==m]
        stats[m]=dict(calls=len(group),draws=seeds(group),third=Counter(r['degree']for r in group),
                      extra=sum(r['extra']for r in group),ringMinMs=min((r['ring']for r in group),default=None))
    return dict(calls=len(rows),seeds=seeds(rows),played=stats,
      requests=Counter(r['wanted']or 'plain'for r in rows),changed=sum(r['changed']for r in rows),
      movingSeeds=seeds(r for r in rows if r['moves']),reassigned=sum(bool(r['prior'])for r in rows),
      weakThird=sum(r['missed']for r in rows),faults=Counter(f for r in rows for f in r['fault']),
      shortJoint=sum(1 for r in rows if r['joint'] and min(r['joint'])<80))
def audit(v):
    root=PRE/('round'+v)
    summary={}
    review=[]
    for arm in ARMS:
        old,new=[src.read(q,arm)for q in ('075',v)]
        assert len(old)==(240 if arm=='independent'else 144)
        rows=[test(a,b)for a,b in zip(old,new,strict=True)]
        groups=sorted(set(r['family'] for r in rows))
        summary[arm]=dict(before=pan.sha(src.path('075',arm).read_bytes()),after=pan.sha(src.path(v,arm).read_bytes()),
                          panel=summarize(rows),byFamily={g:summarize([r for r in rows if r['family']==g])for g in groups})
        review.extend(dict(arm=arm,**r)for r in rows if r['prior']or r['missed'] or r['moves'])
    data=dict(archive=json.loads((root/'candidate.json').read_bytes())['after_sha256'],
              method=pan.sha(Path(__file__).read_bytes()),summary=summary,review=review)
    return data
if __name__=='__main__':
    v=sys.argv[1]
    data=audit(v)
    for k,t in data['summary'].items():
        q=t['panel']
        print(k,q['calls'],q['changed'],q['movingSeeds'],q['reassigned'],q['weakThird'],q['faults'])
    (PRE/('round'+v)/'terminal.json').write_text(json.dumps(data,indent=1)+'\n')
