"""Read older snapshots unchanged, check the new intervals before allowing memory."""
from pathlib import Path
import json,sys
from copy import deepcopy
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from strand72 import spec,earlier,first,full,OUT,pan
def checks():
    seal=earlier.init('072')
    from r071 import motif70
    from r072 import traces72
    from r024.ledger24 import fingerprint
    import boundary71
    # Feed *the same* original, sealed first hands to the new prefix reader.
    from unittest.mock import patch
    with patch.object(earlier,'init',lambda v:spec('071')):
        outcomes=boundary71.inspect()
    for row in outcomes.values():
        for k in ('non-scalar','unknown-duration','invalid-offset'):
            assert row[k]==['ValueError','Malformed bass timing or pitch']
    a,b,c,d=first(752000)
    for x,y in ((a,c),(b,d)):full(x,y)
    tests={}
    for tag,r in [('plain',c),('turn',d)]:
        after=r['hand']
        old=deepcopy(after)
        assert len(motif70.prefix(after)[0])==16
        assert after==old
        table={}
        def inject(name,fn,reseal=True):
            obj=deepcopy(after)
            state=obj['body']
            fn(state['pulse72'],state)
            if reseal:obj['digest']=fingerprint(state)
            try:motif70.prefix(obj)
            except ValueError as e:table[name]=str(e)
            else:raise AssertionError(name)
        def replace(x,k,v):x[k]=v
        inject('altered',lambda p,s:p['right'].pop(),False)
        inject('old onset',lambda p,s:replace(p['bass'][0],0,-638))
        inject('offset',lambda p,s:replace(p['bass'][-1],1,-638))
        inject('old pitch',lambda p,s:replace(p['bass'][2],2,44))
        inject('new pitch',lambda p,s:replace(s['history30'][-2]['written'],2,44+1))
        inject('duration',lambda p,s:replace(s['history30'][0]['written'],6,.25))
        inject('after cut',lambda p,s:replace(p['right'][-1],1,0))
        inject('held note',lambda p,s:replace(p['right'][0],0,-50000))
        inject('row order',lambda p,s:p['right'].reverse())
        inject('tuple',lambda p,s:p['right'].append([0]))
        inject('missing event',lambda p,s:replace(s['history30'],4,None))
        inject('meter',lambda p,s:replace(s['history30'][8]['written'],0,'6/8'))
        inject('invalid chord',lambda p,s:replace(p,'right',[p['right'][0]]*6))
        inject('stage',lambda p,s:replace(s,'stages',1))
        inject('invalid timing',lambda p,s:replace(p['right'][0],1,True))
        # An old sender never attests to unheard long-range contacts.
        shorter=deepcopy(after)
        short=shorter['body']
        del short['pulse72']
        shorter['digest']=fingerprint(short)
        assert len(motif70.prefix(shorter)[0])==8
        tests[tag]=dict(checks=table,width=[8,16],addition=len(pan.encode(after))-len(pan.encode(shorter)))
    assert traces72.tail([(-1140,-500),(-1300,-960),(-960,0)],-960)==((-961,-500),(-960,0))
    print([(tag,len(v['checks']),v['addition'])for tag,v in tests.items()])
    (HERE/'edges.json').write_text(json.dumps(dict(seal=seal['after_sha256'],older=outcomes,tests=tests),indent=1)+'\n')
if __name__=='__main__':checks()
