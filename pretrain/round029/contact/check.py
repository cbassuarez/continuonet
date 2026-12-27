"""Independent short-pair enumeration, emitted earlier contacts and multisegment checks."""
from pathlib import Path
from itertools import product
from copy import deepcopy
from random import Random
from collections import Counter
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from evidence import contact29 as c, pair,PANEL,h,verify,keyaudit,substitution15,decode,MS,fingerprint,sha256


def hit(m,f,start=0,end=300,track=2):
    return dict(tick=start,end=end,pitch=m,track=track,hand='R' if track==2 else 'L',finger=f)


def short(*notes,cut=300):
    return dict(tempo=[(0,MS)],rows=list(notes),cut=cut)


def chain():
    body=short(hit(60,1))
    one=c.solve(None,body)
    two=c.solve(one,body)
    three=c.solve(two,body)
    assert [v['pause_ms'] for v in (one,two,three)]==[0,48,48]
    assert c.solve(two,body,47) is None
    for p,q in [(None,one),(one,two),(two,three)]:
        verify(p,body,q,80)
    assert three['cut']==996
    assert c.solve(one,short(hit(60,1,0,300),hit(60,2,1,299))) is None
    assert c.solve(None,short(hit(60,1),hit(59,2,track=0),hit(61,3,track=0))) is None
    bad=short(hit(62,1),hit(64,1))
    assert c.solve(bad,body) is None
    assert c.solve(None,bad)['edits']==1
    assert c.solve(one,body,-1) is None
    assert c.solve(one,body,1.5) is None
    assert c.solve(one,dict(body,cut=299)) is None
    assert c.solve(one,dict(body,tempo=[(0,MS),(0,MS)])) is None
    # A future assignment should never alias the retained committed prefix.
    three['rows'][0]['finger']=5
    assert one['rows']==two['rows'][:1]==body['rows']
    return dict(gaps=[0,48,48],cut=three['cut'],rejections=8)


def exhaustive():
    # Under 350 ms there is no legal exchange. Enumerate each of 25 pairs
    # against the actual archive on a clock with one tick per millisecond.
    random=Random(2901)
    count=Counter()
    for case in range(32):
        side=0 if case%2 else 2
        p=short(hit(random.randrange(47,80),random.randint(1,5),track=side))
        choices=[i for i in range(48,81)]
        m,n=sorted(random.sample(choices,2),reverse=side==0)
        s=short(hit(m,random.randint(1,5),track=side),hit(n,random.randint(1,5),start=random.randint(0,50),track=side))
        actual=c.solve(p,s)
        best=None
        for ms in range(81):
            b=300+ms
            notes=p['rows']+[dict(r,tick=r['tick']+b,end=r['end']+b) for r in s['rows']]
            d=decode(notes,p['tempo'])
            if not keyaudit.scan(*d)['passed']:
                continue
            for i,j in product(range(1,6),repeat=2):
                trial=[notes[0],dict(notes[1],finger=i),dict(notes[2],finger=j)]
                if substitution15.verify(*d,trial):
                    row=(ms,int(i!=notes[1]['finger'])+int(j!=notes[2]['finger']))
                    best=min(best,row) if best else row
            if best:
                break
        if actual:
            verify(p,s,actual,80)
            assert best==(actual['pause_ms'],actual['edits'])
        else:
            assert best is None
        count['reject' if best is None else 'wait' if best[0] else 'immediate']+=1
    return count


def actual_chain():
    # A previously impossible second reading now carries two new transfers.
    cfg=next(s for s in PANEL['items'] if s['first']['seed']==284731)
    (a,b),_=pair(cfg)
    first=c.solve(None,a)
    second=c.solve(first,b)
    assert second['pause_ms']==80
    assert c.solve(first,b,79) is None
    offer=verify(first,b,second,80)
    assert len([r for r in offer['edits'] if r['transfer'][1]])==2
    # A third segment after the repeated ground, with a known idle lead.
    later=short(hit(64,3,150,300))
    third=c.solve(second,later)
    assert third is not None
    verify(second,later,third,80)
    corrupt=deepcopy(second)
    swap=next(r for r in corrupt['rows'][len(first['rows']):] if 'transfer' in r)
    swap['transfer']['end']+=1
    assert c.solve(corrupt,later) is None
    assert c.solve(json.loads(json.dumps(second)),later)['pause_ms']==third['pause_ms']
    return dict(seed=cfg['first']['seed'],second=offer,third_prefix=len(second['rows']),
                changed_past_refused=True,third_hash=fingerprint(third))


def live_major():
    a,b=[h.segment(w) for w in h.live['scores']['major']['winners']]
    p=c.solve(None,a)
    q=c.solve(p,b,94)
    assert q is not None and c.solve(p,b,80) is None
    assert c.solve(p,b,q['pause_ms']-1) is None
    return verify(p,b,q,94)


if __name__=='__main__':
    report=dict(module=sha256((HERE/'contact29.py').read_bytes()).hexdigest(),chain=chain(),
                short_pairs=exhaustive(),actual=actual_chain(),live_major_extended=live_major())
    print(report)
    (HERE/'checks.json').write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
