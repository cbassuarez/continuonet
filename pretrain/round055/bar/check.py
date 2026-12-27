"""Boundaries, context counterexamples and regeneration checks."""
from pathlib import Path
import json,sys

D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import fit,data,context
from fit import np

def run():
    result=json.loads((D/'results.json').read_text())
    for name,expected in result['pins'].items():
        assert data.digest(data.ROOT/name)==expected
    def valid(p,d,g,wide=False):return fit.possible((p,d,g),wide)
    assert valid(120,62,99) and valid(105,40,100) and valid(220,40,49)
    assert not valid(105,40,101) and not valid(105,40,48)
    assert not valid(221,40,50) and valid(221,40,50,True)
    assert not valid(411,40,50,True)
    assert not valid(120,64,64) and not valid(170,0,99)
    # Exactly one ms per tick at this artificial tempo avoids rounding effects.
    def scanner(triple):
        notes,tempos=fit.trial(triple,62.5,62.5)
        return data.keyaudit.scan(notes,tempos,fit.PPQ)['passed']
    assert scanner((120,62,99)) and scanner((105,40,48))
    assert not scanner((104,40,50)) and not scanner((105,40,47))
    assert scanner((120,64,64))
    host=(64,0,240000)
    def view(*notes):return context.classify(notes,64,288000,470000,0)
    assert view(host)['clear_host'] and view(host)['solo']
    assert not view((64,0,239999))['matched']
    assert not view((64,0,240001))['matched']
    assert not view((64,-1,240000))['third']
    assert not view(host,(67,370000,600000))['clear']
    assert view(host,(67,460000,600000))['clear'] and not view(host,(67,460000,600000))['solo']
    rows=data.source()
    assert len(rows)==81 and len({(r['tag'],r['site']) for r in rows})==81
    for name,wide,short in [('current',False,False),('current_short',False,True),
                            ('wide',True,False),('wide_short',True,True)]:
        source=[r for r in rows if data.eligible(r,wide,short)]
        train=[r for r in source if r['w']<=3]
        w,x=fit.weights(train)
        works={r['w'] for r in train}
        for k in works:
            members={r['m'] for r in train if r['w']==k}
            for m in members:
                takes={r['tag'] for r in train if r['w']==k and r['m']==m}
                for tag in takes:
                    mass=sum(v for r,v in zip(train,w) if r['tag']==tag)
                    assert abs(mass-1/(len(works)*len(members)*len(takes)))<1e-8
        models,_=fit.fit(train)
        assert np.allclose(models['joint'].mean(0),w@x,atol=.051)
        assert len(models['independent'])==27
        for col in range(3):
            assert np.array_equal(np.repeat(np.sort(models['joint'][:,col]),9),
                                  np.sort(models['independent'][:,col]))
        for k in (4,5):
            measured=fit.held(train,[r for r in source if r['w']==k],models)
            assert json.loads(json.dumps(measured))==result[name]['held'][str(k)]
        assert not result[name]['gate'] and result[name]['clock']['legal']
    try:fit.fit([r for r in rows if r['w']==4])
    except AssertionError:pass
    else:raise AssertionError('held work accepted for training')
    assert result['posthoc']==context.audit(rows)
    assert result['promote'] is False
    print('PASS timing, rounding controls, preceding host, isolation, grouping, splits and held scores')

if __name__=='__main__':run()
