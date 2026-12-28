"""Anonymous count extension of the R118 movement ledger. No pitches retained."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from collections import Counter
from random import Random
D=Path(__file__).resolve().parent;L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent/'round118'))
import observe118 as o,fit118 as f
def observe(meter,bars,name):
    n={'3/4':3,'6/8':2,'12/8':4}[meter]
    w=4*o.Q(meter)/n
    prev=None
    transitions=[]
    for sig,notes,reason,cut in bars:
        if reason or cut or sig!=meter:
            prev=None
            continue
        now=[o.cell(notes,j*w,w)for j in range(n)]
        if prev:
            for j,here in enumerate(now):
                transitions.append((j,now[j-1]if j else prev[-1],prev[j],here))
        prev=now
    tasks=[]
    for k in [0,1]:
        shuf={j:[a[k]for h,s,a,t in transitions if j==h]for j in range(n)}
        for j,samples in shuf.items():Random(f'169-previous-{name}-{j}').shuffle(samples)
        cnt=Counter((j,s[k],a[k],shuf[j].pop(),t[k])for j,s,a,t in transitions)
        tasks.append([[*key,v]for key,v in sorted(cnt.items())])
    return tasks
def collect():
    recorded=o.read(o.D/'counts.json')
    assert recorded['pins']==o.pins()
    dest={};book=o.read(o.CAT)
    assert all(o.digest(o.P.parent/p)==h for p,h in book['inputs'].items())
    parts=o.defaultdict(list)
    for name,r in book['works'].items():
        if r['panel']=='arnold':continue
        assert r['license']in o.LIC.values()and '/publicdomain/'in r['license']
        parts[r['edition']].append((name,r))
    targets={v[0][1]['mxl'].lstrip('./'):k for k,v in parts.items()}
    for k,raw in o.sources.members(o.sources.MXL,targets):
        root=o.ET.fromstring(o.sources.xml_bytes(raw))
        for name,r in parts[k]:
            assert o.sha256(raw).hexdigest()==r['sha256']
            idx=r['part']-1
            assert (root.findall('part-list/score-part')[idx].findtext('part-name')or'')==r['instrument']
            lo,hi=r['bounds']
            bars=list(o.partbars(k,root.findall('part')[idx],1))[lo:hi]
            assert len(bars)==hi-lo and o.transitions(r['meter'],bars)==recorded['data'][name]
            dest[name]=observe(r['meter'],bars,name)
    assert set(dest)==set(recorded['data'])
    o.dump(D/'counts.json',dict(source=o.digest(o.D/'counts.json'),code=o.digest(Path(__file__)),data=dest))
    print('captured',len(dest),sum(row[-1]for z in dest.values()for row in z[0]))
if __name__=='__main__':collect()
