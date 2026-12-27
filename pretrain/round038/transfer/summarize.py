"""Aggregate the frozen external mechanics test, retaining every request and refusal."""
from collections import Counter
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from study import HERE,ROOT,LOCAL,frozen,digest,targets


def observations():
    tasks=frozen()
    raw=(LOCAL/'observations.json').read_bytes()
    data=json.loads(raw)
    for path,h in data['pins'].items():
        assert digest((ROOT/path).read_bytes())==h
    assert len(data['results'])==len(tasks)==96
    for i,(item,row) in enumerate(zip(tasks,data['results'],strict=True)):
        assert row['index']==i and 'failure' not in row
        assert row['design']==item['design'] and row['degree']==item['degree']
        assert [(r['slot'],r['clause']) for r in row['slots']]==list(targets(item))
        for r in row['slots']:
            assert ('attempts' in r)!=('declined' in r)
            if 'attempts' not in r:continue
            assert row['clean'] and r['clause']!='terminal' and r['exact_probe']
            assert [(a['role'],a['sign']) for a in r['attempts']]==[(5,-1),(5,1),(3,-1),(3,1)]
            for a in r['attempts']:
                assert ('midi' in a)!=('refused' in a)
                if 'midi' not in a:continue
                f,h=a['fingers']
                m,v,n=(k for t,z,k in a['notes'])
                assert m==n and (v-m)*a['sign'] in (1,2)
                assert a['adjacent']==(h==f+a['sign'])
    return tasks,data['results'],dict(data['pins'],observations=digest(raw),report=digest(Path(__file__).read_bytes()))


def routes(r):
    return [a for a in r.get('attempts',[]) if a.get('adjacent')]


def stats(pairs):
    def count(selected):
        return dict(slots=len(selected),requests=len({x['index'] for x,r in selected}),
                    shapes=len({x['design'] for x,r in selected}),
                    distinct_performance_slots=len({(x['midi'],x['fingers'],r['slot']) for x,r in selected if 'midi' in x}))
    ok=[(x,r) for x,r in pairs if routes(r)]
    legal=[(x,r) for x,r in pairs if any('midi' in a for a in r.get('attempts',[]))]
    tried=[(x,r) for x,r in pairs if 'attempts' in r]
    directions=[a for x,r in tried for a in r['attempts']]
    witness=[a for a in directions if 'midi' in a]
    accepted=[a for a in witness if a['adjacent']]
    return dict(total=count(pairs),clean=sum(x.get('clean',False) for x,r in pairs),
                correct_join=sum(r.get('errors')==[] for x,r in pairs),
                already_active=sum(r.get('active',False) for x,r in pairs),
                ungated=count(tried),any_finger=count(legal),adjacent=count(ok),
                third=sum(any(a['role']==3 for a in routes(r)) for x,r in ok),
                fifth=sum(any(a['role']==5 for a in routes(r)) for x,r in ok),
                routes=dict(tested=len(directions),proposed=sum('proposal' in a for a in directions),
                            any_finger=len(witness),adjacent=len(accepted),negative_tests=4*len(witness)),
                skipped=Counter(r['declined'] for x,r in pairs if 'declined' in r),
                refused=Counter(a['refused'] for a in directions if 'refused' in a))


def main():
    tasks,rows,pins=observations()
    allpairs=[(x,r) for x in rows for r in x['slots']]
    inside=[(x,r) for x,r in allpairs if r['clause']!='terminal']
    assert len(allpairs)==240 and len(inside)==192
    def groups(pairs,key):
        def value(x,r):return x[key] if key in x else r.get(key,'missing')
        return {v:stats([(x,r) for x,r in pairs if value(x,r)==v])
                for v in sorted({value(x,r) for x,r in pairs})}
    summary=dict(pins=pins,requests=len(rows),readings=sum('midi' in x for x in rows),
                 all_joins_correct=sum(x.get('clean',False) for x in rows),
                 refused_requests=[x['index'] for x in rows if 'reason' in x],
                 all_written=stats(allpairs),clause=groups(allpairs,'clause'),
                 interior=stats(inside),
                 **{k:groups(inside,k) for k in ('source','instrument','degree','key','design')})
    named=[(x,r) for x,r in inside if 'Ab2:763' in tasks[x['index']]['cfg']['text']]
    summary['Ab2_G2']=groups(named,'degree')
    output=(json.dumps(summary,indent=1,sort_keys=True)+'\n').encode()
    path=HERE/'results.json'
    if path.exists():assert path.read_bytes()==output
    else:path.write_bytes(output)
    print(summary['interior'])


if __name__=='__main__':
    main()
