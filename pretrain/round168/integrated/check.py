"""Gate the comparison on accepted seeds, whole-schedule obligations and literal memberships."""
from pathlib import Path
from collections import Counter
import json,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from compare import read,clock,note_windows,prepared,inputs,PANELS,L


def check():
    q=json.loads((D/'results.json').read_text())
    totals=Counter()
    coverage={}
    for mode in PANELS:
        r=q[mode]
        assert not any((r['losses'],r['recovered'],r['missingRequested'],r['R172']['fourthExceptions']))
        assert not r['R172']['counts']['wrong'] and r['R172']['counts']['proofFailures']==0
        assert r['R172']['failed']==r['R167']['failed']
        assert all(r['changed'][k]==0 for k in ('written','owed','route','rank'))
        old=read(mode,'167');new=read(mode,'172')
        missed=[];gained=[];lost=[];less=[];more=[];slots=Counter()
        for a,b,(name,cfg,target)in zip(old,new,inputs(mode),strict=True):
            totals['requests']+=1
            if 'error'in b:
                assert b['requested']==1379123 and a['error']==b['error']
                totals['oldRefusal']+=1
                continue
            assert a['seed']==a['requested']==cfg['seed']==b['seed']==b['requested']==b['accepted']
            totals['unchangedSeeds']+=1
            totals['contacts']+=len(b['hand'])
            totals['oldContacts']+=len(a['hand'])
            totals['changedSchedules']+=int(a['audible']!=b['audible'])
            totals['retainedSevenths']+=b['protected']
            totals['unchangedBassLines']+=int(a['route']==b['route'])
            totals['literalRepairs']+=len(a['issues'])
            totals['preparedFourth']+=sum(x['required']and x['verified']for x in prepared(b))
            m,n=clock(a),clock(b)
            for j,(s,t) in enumerate(zip(a['slots'],b['slots'],strict=True)):
                x=note_windows(a,s,m);y=note_windows(b,t,n)
                totals['issuedSlots']+=1
                if t['must']:
                    slots['declared']+=1
                    totals['declaredSlots']+=1
                    if not y['literalHit']:missed.append([name,j,t['text'],x['literalHit']])
                if mode not in ('fresh','dev')or t['event']!=target:continue
                if x['fifth']==0 and y['fifth']>0:gained.append(name)
                if x['fifth']>0 and y['fifth']==0:
                    lost.append(dict(name=name,seed=cfg['seed'],instrument=cfg['instrument'],
                                    beforeMs=x['fifth'],afterMs=y['fifth'],sixthBefore=x['sixth'],sixthAfter=y['sixth'],
                                    oldContacts=x['count'],newContacts=y['count']))
                if x['count']>y['count']:less.append(name)
                if x['count']<y['count']:more.append(name)
        coverage[mode]=dict(required=slots['declared'],missed=missed,gained=gained,lost=lost,
                            fewerHostContacts=less,moreHostContacts=more)
    output=dict(totals=dict(totals),coverage=coverage)
    print(totals)
    print({k:v['missed']for k,v in coverage.items()if v['missed']})
    (D/'checks.json').write_text(json.dumps(output,indent=1,sort_keys=True)+'\n')

if __name__=='__main__':check()
