"""Check enrollment cut, label priority, history normalization, estimator and archived summaries."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from observations import visible,state,outcome,recent,read,extract,D,CLASSES,digest
from fit import features,weights,predict,scores,shuffle,np
assert __debug__
held=[(65,-420000,0),(62,-420000,-150000),(70,-421000,130000)]
changed=[(65,-420000,1400000),(62,-420000,-170000),(70,-421000,-90000),(80,300000,900000)]
def audit(rows):
    heard,live=visible(rows,48,-150000)
    assert set(live)=={65,70}
    return state(65,270000,200000,live,heard)
assert audit(held)==audit(changed)
assert outcome([-1000],-2000)==0 and outcome([110000],100000)==0
assert outcome([],90000)==1 and outcome([],89999)==2
assert recent([])==[1/3,1/3]
d=json.loads((D/'results.json').read_text())
assert d['code_sha256']=={p.name:digest(p)for p in sorted(D.glob('*.py'))}
rows,screen=extract(read(),160000)
assert screen==d['screen']
arm='history'
model=json.loads((D/'history59.json').read_text())
assert model['classes']==list(CLASSES)
for w in (4,5):
    hold=[r for r in rows if r['tag'][0]==w]
    q=predict(model,features(hold,arm))
    assert scores(hold,q,True)==d['held'][str(w)]['forecast'][arm]
    assert 0<shuffle(hold,5901)[1]<1
    z=weights(hold)
    for musician in set(r['tag'][1] for r in hold):
        assert abs(sum(v for v,r in zip(z,hold) if r['tag'][1]==musician)-1/7)<1.e-10
assert d['gates']['history']['pass_all'] and not d['gates']['phase']['pass_all']
print('OK',d['overall'])
