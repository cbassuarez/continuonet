"""Probe the memory boundary with real hands from the earlier pair comparison."""
from pathlib import Path
from copy import deepcopy
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from batch71 import earlier,spec,OUT
def inspect():
    seal=earlier.init('071')
    from r071 import motif70 as m,respond71 as r
    from r024.ledger24 import fingerprint
    from r029.join29 import state_of
    path=OUT.parent/('takes-'+seal['source'])
    records={}
    report=json.loads((HERE.parent/'takes.json').read_bytes())
    for pair in report['memoryPairs']:
        n=pair.get('lag')
        if not n:continue
        for tag in pair['ids']:
            a,b=json.loads((path/(tag+'-hands.json')).read_bytes())
            old=deepcopy(a)
            bass,keys,heard=m.prefix(a)
            assert len(bass)==n and len(heard)==n
            assert bass[-1][1]==0 and all(x<y<=0 and (x,p)in heard for x,y,p in bass)
            assert all(x<y<=0 for x,y in keys)
            checks={}
            def probed(name,obj,seal=True):
                if seal:obj['digest']=fingerprint(obj['body'])
                try:
                    x,y,h=m.prefix(obj)
                except (ValueError,TypeError,OverflowError,KeyError,IndexError,AssertionError)as exc:
                    checks[name]=[type(exc).__name__,str(exc)[:65]]
                else:
                    assert len(x)<n
                    if not x:assert not y
                    checks[name]=[len(x),len(y)]
            probed('closed',b,False)
            obj=deepcopy(a);obj['body']['history30'][-1]['written'][2]+=1
            probed('altered',obj,False)
            probed('absent',obj)
            for key,val in [('unknown',None),('bad-row',{}),('ignored',None)]:
                obj=deepcopy(a);obj['body']['history30'][-3 if key=='ignored'else -1]=val
                probed(key,obj)
            for label,k,v in [('wrong-meter',0,'4/4'),('wrong-offset',7,2.25),('too-short',6,0),
                        ('wrong-key',2,52),('unknown-duration',6,None),('non-scalar',2,[]),('long-bar',6,34),
                        ('invalid-offset',7,{}),('partial-tick',6,1.2)]:
                obj=deepcopy(a);obj['body']['history30'][-1]['written'][k]=v
                probed(label,obj)
            obj=deepcopy(a);obj['body'].pop('history30')
            probed('prior-format',obj)
            assert a==old
            # These probes operate only on written bass and physical keys, even if the old forecast differs.
            obj=deepcopy(a)
            for row in obj['body']['history30']:row['x'][0]*=-1
            obj['digest']=fingerprint(obj['body'])
            assert m.prefix(obj)==(bass,keys,heard)
            assert checks['closed'][0]==checks['altered'][0]=='ValueError'
            assert checks['ignored'][0]==2 and checks['absent']==checks['unknown']==[0,0]
            assert checks['prior-format']==[0,0]
            records[tag]=checks
    assert m.prefix(None)==((),(),frozenset())
    assert m._state.get()==((),(),frozenset()) and r._plan.get()is None
    flat=[(i*960,(i+1)*960,45)for i in range(18)]
    assert not m.returning(flat,12*960)
    for j in (0,1,2):
        shape=[(i*960,(i+1)*960,45+i%3+(5 if i>=12 else 0))for i in range(18)]
        assert m.returning(shape,(12+j)*960)==(0,12*960,False)
        assert not m.returning(shape[:-1],(12+j)*960)
        assert not m.returning(shape,(12+j)*960+1)
        assert not m.returning(shape,(9+j)*960)
    return records
if __name__=='__main__':
    check=inspect()
    print(next(iter(check.values())))
    (HERE/'boundary.json').write_text(json.dumps(dict(archive=spec('071')['after_sha256'],tests=check),indent=1)+'\n')
