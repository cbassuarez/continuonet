"""Bind saved comparisons to the single reader and each independent offline proof."""
import sys,json
from hashlib import sha256
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LOCAL=ROOT/'local/round037'
BASE=ROOT/'local/round036/takes-player-cda27cae649a/links.json'
read=lambda p:json.loads(p.read_bytes())
get=lambda name:read(HERE/(name+'.json'))
digest=lambda p:sha256(p.read_bytes()).hexdigest()

def verify(pack=False):
    old=get('../round036/receipt')
    expected=old['checkpoint']
    doc=get('results')
    assert doc['archive']==expected['model']
    assert all(digest(HERE/name)==h for name,h in doc['pins'].items())
    assert len(doc['cases'])==76
    positive=[v for v in doc['cases'] if v['accepted']]
    assert len(positive)==4 and all(v['settled'] and v['first_outside']>v['early'] and
        not v['faults'] and not v['suffix_identical'] for v in positive)
    studies=get('settled/results')
    adj=get('settled/directions')
    assert digest(HERE/'settled/check.py')==studies['method'] and adj['trials']==studies['trials']
    assert studies['overall']['feasible']==46 and adj['all']['any_adjacent']==42
    coverage=get('evidence/coverage')
    assert digest(HERE/'evidence/coverage.py')==coverage['code']
    for k,h in coverage['pins'].items():
        assert digest(ROOT/'local/specials/divisions/contrast'/(k+'.jsonl'))==h
    assert coverage['total']['HC-M']['held']==0
    candidates=read(BASE)
    assert candidates['checkpoint']==expected['checkpoint']
    assert len(candidates['takes'])==151
    names=set()
    sounds=[]
    for prefix,job,pairs in [('', 'study',4),('isolated/','isolated',3)]:
        book=get(prefix+'takes')
        folder=LOCAL/('takes-'+job)
        local=read(folder/'links.json')
        assert local['checkpoint']==book['checkpoint']==expected['checkpoint']
        assert book['fragments']==local['takes'] and len(book['probes'])==pairs
        assert local['maxErrorMs']<2.501
        candidates['maxErrorMs']=max(candidates['maxErrorMs'],local['maxErrorMs'])
        for name,case in book['cases'].items():
            assert digest(folder/(name+'.mid'))==case['sha256']
            if name in names:
                assert name.endswith('-still') and candidates['takes'][name]==local['takes'][name]
                assert get('takes')['cases'][name]['sha256']==case['sha256']
                continue
            assert name not in candidates['takes']
            names.add(name)
            candidates['takes'][name]=local['takes'][name]
            candidates['notes']+=case['contacts']
            if name.endswith('-turn'):
                spec=book['turns'][name.removesuffix('-turn')]
                assert spec['midi']==case['sha256']
                x,y=spec['fingers']
                assert y-x==spec['sign'] and spec['departure_ms']>.2*spec['length_ms']
                assert case['contacts']==book['cases'][name.removesuffix('-turn')+'-still']['contacts']+2
            else:
                choice,=[v for v in positive if (v['panel'],v['index'],v['slot'])==
                        (case['panel'],case['index'],case['slot'])]
                assert case['sha256']==choice['midi' if name.endswith('-moving') else 'original']
        if not pack:
            snd=get(prefix+'sound')
            assert snd['checkpoint']==expected['checkpoint'] and snd['method']=='serial triplicates'
            assert set(snd['codec'])==set(book['cases']) and len(snd['gestures'])==pairs
            assert [(r['a'],r['b']) for r in snd['gestures']]==[(a,b) for a,b,*_ in book['probes']]
            for r in snd['gestures']:
                assert r['pre']<1e-5 and r['peak']>max(.001,100*r['nullPeak'])
                sounds.append(dict(a=r['a'],b=r['b'],pre=r['pre'],peak=r['peak'],dbfs=r['dbfs']))
    assert len(names)==11 and len(candidates['takes'])==162
    if pack:
        (LOCAL/'links.json').write_text(json.dumps(candidates,indent=1)+'\n')
        print('packed',len(candidates['takes']),candidates['notes'])
        return
    assert read(LOCAL/'links.json')==candidates
    routes=get('routes')
    assert routes['info']==expected and routes['count']==162
    files=['invite.py','PLAN.md','results.json','settled/results.json','settled/directions.json',
           'evidence/coverage.json','auditions.py','takes.json','sound.json','isolated/auditions.py',
           'isolated/takes.json','isolated/sound.json','routes.json','check.py','routes.mjs']
    report=dict(checkpoint=expected['checkpoint'],archive=expected['model'],choices=doc['summary'],
        physical=adj['all'],sampler=sounds,links=digest(LOCAL/'links.json'),takes=len(candidates['takes']),
        notes=candidates['notes'],pins={k:digest(HERE/k) for k in files})
    (HERE/'receipt.json').write_text(json.dumps(report,indent=1)+'\n')
    print(report['takes'],report['notes'],len(sounds))

if __name__=='__main__':
    assert sys.argv[1:] in ([],['--pack'])
    verify(bool(sys.argv[1:]))
