"""Report changes by written exercise and by requested setting. Never drop a refusal."""
import json
from hashlib import sha256
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
def read(name):
    return json.loads((HERE/name).read_bytes())
def digest(name):return sha256((HERE/name).read_bytes()).hexdigest()

def score(pairs):
    c=Counter()
    for r,item in pairs:
        cfg=item['cfg']
        c['requests']+=1
        c['arrivals']+=cfg['passes']
        assert (r['design'],r['degree'],r['instrument'])==(item['design'],item['degree'],cfg['instrument'])
        if 'failure' in r:
            c['unverified']+=1
            continue
        base=r.get('base')
        if not base:
            assert r['declined']
            c['declined']+=1
            continue
        c['readings']+=1
        c['accepted_joins']+=cfg['passes']
        for kind in ['base','release','earlier']:
            trial=r.get(kind,base)
            if trial.get('declined'):
                c[kind+'_declined']+=1
                trial=base
            assert len(trial['joins'])==cfg['passes']
            assert trial['correct']==sum(not j['errors'] for j in trial['joins'])
            c[kind+'_complete']+=int(trial['correct']==cfg['passes'])
            c[kind+'_joins']+=trial['correct']
            for j in trial['joins']:
                for error in j['errors']:c[kind+'_fault_'+error]+=1
            if kind=='base' or trial==base:continue
            if not trial['selected']:
                assert trial['midi']==base['midi']
                continue
            assert base['correct']<trial['correct']==cfg['passes']
            assert trial['midi']!=base['midi']
            c[kind+'_changed']+=1
            contact=bool(trial['added'] or trial['removed'])
            c[kind+'_prefix_notes']+=int(contact)
            c[kind+'_prefix_fingers_only']+=int(not contact and not trial['same_earlier_fingers'])
            c[kind+'_omissions']+=len(trial['omissions'])
            c[kind+'_whole_statement']+=int(trial['attempts'][-1]['whole'])
    return c

def main():
    doc=read('results.json')
    for name,h in doc['pins'].items():assert digest(name)==h
    pairs=list(zip(doc['results'],read('panel.json'),strict=True))
    assert len(pairs)==96 and [r['index'] for r,_ in pairs]==list(range(96))
    summary=score(pairs)
    by={}
    for col in ['design','instrument','degree']:
        by[col]={k:score([(r,i) for r,i in pairs if r[col]==k]) for k in sorted(set(r[col] for r,i in pairs))}
    better=[k for k,v in by['design'].items() if v['earlier_complete']>v['base_complete']]
    passed=bool(len(better)>=2 and any(not k.startswith('Fm') for k in better) and not summary['unverified'])
    # Additional sensitivity analysis. The D and F minor lines in 4/4 share
    # a transposed bass, even though their endings, speed and practice differ.
    shape=lambda k:'shared-4/4' if k in {'Fm-4/4','Dm-4/4'} else k
    collapsed=sorted(set(map(shape,better)))
    outside_shared=[k for k in collapsed if k!='shared-4/4' and not k.startswith('Fm')]
    sensitivity=dict(shapes=len(set(map(shape,by['design']))),improved=collapsed,
                     improved_outside_shared_and_Fm=outside_shared)
    report=dict(sensitivity=sensitivity,summary=summary,by=by,improved_lines=better,criterion=passed,
        pins={name:digest(name) for name in ('score.py','results.json')})
    print(summary)
    for k,v in by['design'].items():print(k,*(v[x] for x in ('readings','base_complete','release_complete','earlier_complete','base_joins','earlier_joins','earlier_omissions')))
    (HERE/'summary.json').write_text(json.dumps(report,indent=1)+'\n')
if __name__=='__main__':main()
