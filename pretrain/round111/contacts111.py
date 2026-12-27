"""Compare both implementations on contact pairs, corrupted witnesses and transfers."""
from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec
from collections import Counter
from copy import deepcopy
import json,random,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from baseline111 import L,run,pan
def load_old(name):
    version=json.loads((D.parent/'round110/candidate.json').read_bytes())
    src=L.parent/'round110'/version['source']
    pan.check(src.with_suffix('.zip'),version['after_sha256'])
    spec=spec_from_file_location('old_'+name,src/(name+'.py'))
    mod=module_from_spec(spec);spec.loader.exec_module(mod)
    return mod
def fingers(rows,fs):
    return [dict(tick=a,end=b,pitch=p,track=k,hand='R'if k==2 else'L',finger=f)
            for (a,b,p,k),f in zip(rows,fs,strict=True)]
def check():
    player=run.init('111')
    import fingers15 as fresh,substitution15 as sub
    from r111 import reuse111
    fixed=load_old('fingers15')
    old=load_old('substitution15')
    old.base=fixed
    fresh.test();sub.test()
    total=Counter()
    def check(notes,tempo,q,rows):
        base=old.verify(notes,tempo,q,rows)
        result=sub.verify(notes,tempo,q,rows)
        assert result==base,(notes,tempo,q,rows)
        total['ok'if result else'rejected']+=1
        return result
    for shift in (0,1,4,7,12,24,63,127):
        for hold in (1,95,120,182):
            for gap in (-1,0,1,23,24,25,119,120,121,763,764,765,1015,1016,1017,1120):
                for h,k in ((0,2),(2,0),(2,2),(0,0)):
                    for l,r in ((1,5),(2,5),(3,3),(5,2),(1,2)):
                        a=hold+gap
                        pair=[(0,hold,0,h),(a,a+300,shift,k)]
                        check(pair,[(0,1000000)],1000,fingers(pair,[l,r]))
                        total['boundaryPairs']+=1
    rng=random.Random(11102)
    for ix in range(1200):
        q=rng.choice([96,240,480,960,1000])
        tempo=[(0,rng.randrange(220000,1400001)),(122,rng.randrange(240000,1200000)),(534,rng.randrange(240000,1300000))]
        raw=[]
        for j in range(rng.randrange(2,12)):
            hand=2 if j%4 else rng.randrange(0,2)
            a=37*j+rng.randrange(0,122);p=rng.randrange(56,72)if hand==2 else rng.randrange(39,61)
            raw.append((a,a+rng.randrange(18,240),p,hand))
        a=sub.solve(raw,tempo,q);b=old.solve(raw,tempo,q)
        assert a==b,(ix,a,b)
        total['search']+=1
        if ix<400:
            item=raw[-1]
            opts=dict(protected={(item[0],item[2],item[3])},cut=rng.randrange(0,100),
                minimum={(v[0],v[2],v[3]):v[0]+41 for v in raw[:2]})
            expect=fixed.releases(raw,tempo,q,**opts)
            got=fresh.releases(raw,tempo,q,**opts)
            assert got==expect
            if got:got.clear()
            assert fresh.releases(raw,tempo,q,**opts)==expect
            total['release']+=1
        if not a['passed']:
            a['failures'][0]['notes'].clear()
            assert sub.solve(raw,tempo,q)==b
            continue
        w=a['assignments'];assert check(raw,tempo,q,w)
        for key,val in [('finger',0),('pitch',300),('hand','?'),('end',-1)]:
            wrong=deepcopy(w)
            wrong[rng.randrange(len(w))][key]=val
            assert not check(raw,tempo,q,wrong)
            total['corrupted']+=1
        w[-1]['finger']=0
        assert sub.solve(raw,tempo,q)==b
    # One controlled pivot. Exercise both halves against all outside keys.
    conflict=[(33360,33600,70,2),(33425,33570,67,2),(33600,34445,69,2),
        (33600,34560,73,2),(33622,34382,64,2),(34560,39360,74,2),
        (34586,36943,65,2),(34620,36846,62,2)]
    for step in range(-24,25):
        notes=[(x,y,p+step,h)for x,y,p,h in conflict]
        tempo=[(0,740000)]
        a=old.solve(notes,tempo,960)
        assert a==sub.solve(notes,tempo,960)
        if not a['passed']:continue
        rows=a['assignments']
        assert check(notes,tempo,960,rows)
        for j,r in enumerate(rows):
            if 'transfer'not in r:continue
            total['transfers']+=1
            for z in range(len(rows)):
                for f in range(1,6):
                    altered=deepcopy(rows)
                    altered[z]['finger']=f
                    check(notes,tempo,960,altered)
            for k,v in [('end',5),('start',-3),('fingers',[1,5])]:
                altered=deepcopy(rows)
                altered[j]['transfer'][k]=v
                assert not check(notes,tempo,960,altered)
    assert total['transfers']>=1
    doc=dict(archive=player['after_sha256'],trials=total,limits=dict(hand=reuse111.hand.cache_info().maxsize,
        releases=reuse111.releases.cache_info().maxsize,timing=reuse111.timing.cache_info().maxsize))
    (D/'contacts.json').write_text(json.dumps(doc,indent=1)+'\n')
    print(doc)
if __name__=='__main__':check()
