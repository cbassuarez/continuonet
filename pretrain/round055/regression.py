"""Unchanged R054 regression measurements on the successor, all 397 + 3 inputs."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import sys,json
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round054.regression import capture as audit

def main(player):
    archive=json.loads((D/'compression.json').read_bytes())['after_sha256']
    panel=list(audit.requests())
    report=json.loads((D.parent/'round054/regression/results.json').read_bytes())
    def prior(arm,seal):
        path=audit.LOCAL/(arm+'-player-'+seal+'.jsonl')
        assert sha256(path.read_bytes()).hexdigest()==report['snapshots'][arm]
        return list(map(json.loads,path.read_bytes().splitlines()))
    last=prior('normal','0be3c97ec64a')
    old=prior('old','6dcb41c88097')
    audit.check(player,'055',archive)
    import reader,keyaudit,mr09,substitution15
    from r029 import join29
    from r044 import back44
    assert reader.round055 is reader.chains
    for m in (reader,keyaudit,mr09,substitution15,join29,back44):
        setattr(audit,m.__name__.split('.')[-1],m)
    audit.arm,audit.version='normal','055'
    jobs=[]
    with (L/'regression.jsonl').open('wb') as log:
        for num,(args,a,b) in enumerate(zip(panel,last,old,strict=True)):
            group,i,cfg,degree,match=args
            assert a['cfg']==b['cfg']==audit.finger(cfg)
            q=json.loads(audit.jsonbytes(audit.save(*args)))
            log.write(audit.jsonbytes(q)+b'\n')
            assert not q['bad'] and q['bass']==a['bass'] and set(q['holds'])>=set(a['holds'])
            assert all(r in q['marks'] for r in b['marks'])
            def same(o):
                return all(q[k]==o[k] for k in ('midi','tempo','hands','acts','written'))
            trace=q['trace'] or {}
            item=dict(added=sorted(set(q['holds'])-set(a['holds'])),case=group+'-'+str(i),sha256=q['midi'],R053=same(b),R054=same(a),status=trace.get('status'),
                      issues=trace.get('attempts',[]),holds=len(q['holds']),marks=len(q['marks']))
            if num%40==0 or not item['R054']:print(num,item,flush=True)
            jobs.append(item)
    rows=jobs[:397]
    changes=[r for r in rows if not r['R054']]
    assert all(r['R053'] and r['status']=='declined' or r['added'] for r in changes)
    assert any(r['case']=='controls-11' and r['added']==[2] for r in changes)
    assert all(r['R054'] for r in jobs[397:])
    restored={r['case'] for r in changes if not r['added']}
    assert {'stress-166','stress-167'}<=restored
    result=dict(archive=archive,count=len(rows),same54=sum(r['R054'] for r in rows),
                same53=sum(r['R053'] for r in rows),holds=sum(r['holds'] for r in rows),
                marks=sum(r['marks'] for r in rows),restored=sorted(restored),
                status=Counter(r['status'] or 'ordinary' for r in rows))
    print(result)
    (D/'regression.json').write_text(json.dumps(dict(summary=result,jobs=jobs),indent=1)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
