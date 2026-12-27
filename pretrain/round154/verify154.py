"""Recheck the extraction, locked parameters, splits, forecasts and abstention."""
from types import SimpleNamespace as Box
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import fit154 as f
from observe154 import relative,scan,lines,decisions,read,ARMS,D,L,digest,support
from score154 import review,pack

def passage():
    def bar(i):return Box(at=4*i,end=4*i+4,n=4,d=4,key='C',short=False,repeat=False)
    def note(i,m):return Box(on=i,off=i+1,m=m,staff=1,bar=i//4,flags=[],tied=False,voice=1)
    seq=[note(i,m)for i,m in enumerate([60,64,67,60,67,67,65,64])]
    return Box(keys=seq,grace=[],bars=[bar(0),bar(1)])

def tests():
    score=passage()
    assert relative([60,62,60,64,67])==([60,64,67],'012')
    assert relative([64,65,65,64])is None
    assert relative([60,62,64,62,64,62,64,62,64])is None
    assert [n[1]for n in decisions(score.keys,1,score)]==['through','returns','same','ends']
    assert [len(s)for s in lines(1,score,1)]==[8]
    assert scan(1,score,2)==[]
    for n in score.keys:n.m+=5
    assert scan(1,passage(),1)==scan(1,score,1)
    assert scan(1,passage(),1)!=scan(2,score,1)
    for flag in ['short','repeat','key']:
        score=passage()
        setattr(score.bars[0],flag,True)
        assert [len(s)for s in lines(1,score,1)]==([4]if flag=='short'else [4,4])
    for op in ['grace','marks','overlap','tie','chord','voice']:
        p=passage()
        if op=='grace':p.grace=[(3,1,1)]
        if op=='marks':p.keys[3].flags=['trill-mark']
        if op=='overlap':p.keys[3].off+=1
        if op=='tie':p.keys[3].tied=True
        if op=='chord':p.keys.append(p.keys[3])
        if op=='voice':
            for v in p.keys[3:]:v.voice=2
        assert [len(l)for l in lines(1,p,1)]==[3,{'overlap':3,'voice':5}.get(op,4)]
    for a in ARMS:
        u=read(a);packet=json.loads((D/(a+'-counts.json')).read_bytes())
        assert digest(f.obs.path(a))==packet['sha256'] and packet['counts']==support(u)
        assert all(r.n>0 and len(set(r.ranks))==3 for r in f.rows(u))
    dev,obj=f.frozen()
    assert dev['derivative']==f.net.check()
    assert dev['selection']['base']=='count4'
    assert pack(obj)==json.loads((L/'table.json').read_bytes())
    assert all(len(d)==42 for d in pack(obj).values())
    assert not json.loads((D/'review.json').read_bytes())['eligible']
    print('extraction, controls, derivative and locked predictions pass')
if __name__=='__main__':
    tests()
    if '--all'in sys.argv:
        f.main()
        assert review()==json.loads((D/'review.json').read_bytes())
