"""Collect anonymous pulse transitions from the reviewed R056 parts."""
from collections import Counter,defaultdict
from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET
import sys,json
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path[:0]=[str(D),str(P/'round033/bass')]
from lower import partbars,sources,LIC
CAT=P/'round056/dance/editions.json'
def digest(path):return sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_bytes())
def dump(path,obj):path.write_text(json.dumps(obj,indent=1,allow_nan=False,sort_keys=True)+'\n')
def pins():
    return {p.name:digest(p) for p in (CAT,D/'PLAN.md',D/'observe118.py',P/'round033/bass/lower.py',
                                           P/'round025/dances/collect.py',P/'round025/dances/sources.py')}

def cell(notes,x,w):
    groups=defaultdict(set)
    for a,b,p,f in notes:
        if f and x<=a<x+w:groups[a].add(p)
    if not groups:return 0,0,-1
    times=sorted(groups)
    a=times[0]
    old=any((start<a or not f)and start<=a<end for start,end,p,f in notes)
    contact=3 if len(groups[a])>1 else 2 if old else 1
    if a>x:return contact,2,-1
    if len(times)==1:return contact,1,-1
    if len(times)>2:return contact,5,-1
    k=(times[1]-x)*3
    return contact,3+int(k>=2*w),int(k==2*w)

def transitions(meter,measures):
    n={'3/4':3,'6/8':2,'12/8':4}[meter]
    w=4*Q(meter)/n
    result=[Counter()for _ in range(3)]
    prior=None;skips=Counter()
    for sig,notes,reason,cut in measures:
        if reason or cut or sig!=meter:
            skips[reason or ('repeat' if cut else 'meter')]+=1
            prior=None
            continue
        assert all(0<=a<b<=n*w for a,b,m,f in notes)
        for j in range(n):
            item=cell(notes,j*w,w)
            for k,y in enumerate(item):
                if y>=0:result[k][j,-1 if prior is None else prior[k],y]+=1
            prior=item
    return dict(skipped=skips,stats=[[[*key,t]for key,t in sorted(hist.items())]for hist in result])

def capture():
    catalogue=read(CAT)
    assert all(digest(P.parent/p)==h for p,h in catalogue['inputs'].items())
    parts=defaultdict(list)
    for name,r in catalogue['works'].items():
        if r['panel']=='arnold':continue
        assert r['license']in LIC.values()and '/publicdomain/'in r['license']
        parts[r['edition']].append((name,r))
    targets={v[0][1]['mxl'].lstrip('./'):k for k,v in parts.items()}
    out={}
    for k,raw in sources.members(sources.MXL,targets):
        assert all(sha256(raw).hexdigest()==r['sha256']for name,r in parts[k])
        root=ET.fromstring(sources.xml_bytes(raw))
        for name,r in parts[k]:
            idx=r['part']-1
            part=root.findall('part')[idx]
            assert (root.findall('part-list/score-part')[idx].findtext('part-name')or'')==r['instrument']
            lo,hi=r['bounds']
            seq=list(partbars(k,part,1))[lo:hi]
            assert len(seq)==hi-lo
            out[name]=transitions(r['meter'],seq)
    assert len(out)==len(catalogue['works'])-1
    assert sum(catalogue['works'][k]['panel']=='keys'for k in out)==14
    dump(D/'counts.json',dict(pins=pins(),data=out))
    print(len(out),[sum(t for row in out.values()for *_,t in row['stats'][k]) for k in range(3)])
if __name__=='__main__':capture()
