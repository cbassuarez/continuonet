"""Contact identity, screening boundaries, and frozen aggregate checks."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from grips import D,digest,grip,pair,relation
from partner import identities

first=[(60,0,165000),(67,50000,154000)]
second=[(60,300000,470000),(67,360000,500000)]
held=[(64,-200000,450000)]

def test(a,old,b,new,between=()):
    before=grip(a,old,0)
    after=grip(b,new,300000)
    r=pair(before,after,(1,'dummy',0),0,300000,False,True,not between,True,True)
    return identities(dict(r,between=between))

a=test(first,held,second,held)
assert a['stable']==1 and not a['overlap'] and a['strict'] and a['identical']
assert a['position']=='middle_middle' and a['moving_width']==50 and a['moving_spacing']==300
assert a['direct_resets']==[135,206] and a['move_up'] and a['two_up']
b=test(first,[(64,-200000,175000)],second,[(64,190000,450000)],[(64,190000,450000)])
assert not b['stable'] and not b['strict'] and b['entered']==1 and not b['clean']
c=test(first+[(72,90000,450000)],[],second,[(72,90000,450000)])
assert not c['stable'] and c['overlap']==1 and c['strict'] and c['identical']
assert c['position']=='upper_upper' and c['movement']=='reduced'
d=test(first,held,second,held,[(60,197000,274000)])
assert d['direct_resets']==[206] and not d['clean']
assert grip(first,[],1)=='early'
assert grip([(60,0,79999),(65,48000,170000)],[],0)=='short'
assert grip([(60,0,80000),(65,48000,170000)],[],0)['kind']=='up'
assert grip([(65,0,80000),(60,47000,170000)],[],0)['kind']=='compact'
assert grip([(65,0,80000),(60,47000,170000)],[],0,24000)['kind']=='down'
assert grip([(60,0,91000),(74,48000,170000)],[],0)=='spacing'
assert relation({60,67},{60,65})=='step'
assert relation({60,67},{60,64})=='other_one'
data=json.loads((D/'results.json').read_text())
for name,h in data['source'].items():
    assert digest(D/name)==h
assert not data['forecast']['transfer'] and not data['forecast']['order_supported']
assert not (D/'sweep61.json').exists()
other=json.loads((D/'partner.json').read_text())
for side,n,ups,dyads in [('adjacent',1380,127,21),('inside',128,21,10)]:
    s=data[side]
    assert sum(v['all']['pairs']for v in s.values())==n
    assert sum(v['all']['up_up']for v in s.values())==other[side]['all_up']['n']==ups
    assert other[side]['dyad_repeat']['n']==dyads
    assert other[side]['stationary_exact']['raised']==0
    assert other[side]['stationary_moving_up']['same_held']==0
print('Screens, exact contacts, aggregate counts and negative gates verified.')
