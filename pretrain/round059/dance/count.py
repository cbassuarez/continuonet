"""R059. Retain only condition tallies, never a sequence of written notes."""
from collections import Counter, defaultdict
from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET
import json
import sys

D = Path(__file__).resolve().parent
PRE = D.parents[1]
R56 = PRE/'round056/dance'
LOCAL = PRE.parent/'local/round059/dance'
sys.path.insert(0,str(R56))
import observe as o

assert o.digest(D/'PLAN.md')=='a6e573e2f6d2dd8a4a838d5a4106bc301bc50ad32f92d8d11a4ad4f7dd3b3a0d'
assert o.digest(R56/'editions.json')=='9700f58e85e5967ae1e7ab4717441d6f482f739345a994f2224cd47ea1ad947e'
assert o.digest(R56/'observe.py')=='cd95bccc3205b8efca27e8a3c59f39e1b6005f2e81e85f49d166dc77c4df92ed'
INFO = json.loads((R56/'editions.json').read_bytes())['works']
HALF = Q(1,2)


def lower(d):
    if d['panel']=='other':
        return None
    if d['edition'] in ('4820047','5368380'):
        return (1,3)
    if d['edition']=='5078068':
        return (8,1)
    return (d['part'],2)


def count(upper,bass,meter):
    n = {'3/4':3,'6/8':2,'12/8':4}[meter]
    unit = 4*Q(meter)/n
    stats = Counter()
    cells = defaultdict(Counter)
    seen = set()
    mask_hash = sha256()
    for top,low in zip(upper,bass,strict=True):
        stats['bars']+=1
        if any(z and (z[2] or z[3] or z[0]!=meter) for z in (top,low)):
            stats['excluded']+=1
            continue
        stats['kept']+=1
        def attacks(z):
            if z is None:
                return ()
            assert all(0<=a<b<=n*unit for a,b,m,fresh in z[1])
            return tuple(sorted({a/unit for a,b,m,fresh in z[1] if fresh}))
        u,l = attacks(top),attacks(low)
        mask_hash.update(repr((u,l)).encode())
        distinct = (u,l) not in seen
        seen.add((u,l))
        for i in range(n):
            if i not in u:
                stats['no_start']+=1
                continue
            extra = [a-i for a in u if i<a<i+1]
            if not extra:
                stats['only_start']+=1
                continue
            stats['moving']+=1
            t = extra[0]
            phase = {Q(1,3):'third',HALF:'half',Q(2,3):'twothirds'}.get(t,'earlier' if t<HALF else 'later')
            sub = [a-i for a in l if i<a<i+1]
            typ = 'unknown' if not low else 'none' if not sub else 'early' if sub[0]<HALF else 'late'
            held = (typ=='none' and any(a<=i*unit and b>=(i+1)*unit for a,b,m,fresh in low[1]))
            c = cells[(i+1,typ,held,len(extra)==1,distinct)]
            c[phase]+=1
    assert stats['moving']+stats['no_start']+stats['only_start']==n*stats['kept']
    return dict(stats=stats,distinct=len(seen),fingerprint=mask_hash.hexdigest(),
                cells=[dict(pos=i,bass=b,held=h,two=t,unique=u,freq=f)
                       for (i,b,h,t,u),f in sorted(cells.items())])


def run():
    LOCAL.mkdir(parents=True,exist_ok=True)
    ids = o.selection()
    targets = {v[0]['mxl'].lstrip('./'):k for k,v in ids.items()}
    assert len(targets)==len(ids)
    data = {}
    for k,raw in o.sources.members(o.sources.MXL,targets):
        assert all(sha256(raw).hexdigest()==d['sha256'] for d in ids[k])
        for d in ids[k]:
            tag = k+'-'+d['label'] if len(ids[k])>1 else k
            assert d==INFO[tag]
            parts = ET.fromstring(o.sources.xml_bytes(raw)).findall('part')
            lo,hi = d['bounds']
            def bars(p,s):
                result = list(o.partbars(k,parts[p-1],s))[lo:hi]
                assert len(result)==hi-lo
                return result
            upper = bars(d['part'],1)
            role = lower(d)
            bass = bars(*role) if role else [None]*len(upper)
            data[tag] = count(upper,bass,d['meter'])
            print(tag,d['meter'],data[tag]['stats']['moving'],flush=True)
    assert set(data)==set(INFO)
    assert len(set(v['fingerprint'] for v in data.values()))==len(data)
    o.save(LOCAL/'counts.json',data)


if __name__=='__main__':
    run()
