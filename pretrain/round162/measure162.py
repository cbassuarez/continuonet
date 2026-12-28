"""Recording-level sufficient statistics of unequal gaps conditional on local motion."""
from pathlib import Path
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
import json,sys,gzip,re,hashlib
import numpy as np
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path[:0]=[str(D),str(P/'round063/pace')]
from shape162 import NAMES,geometry
import measure63 as m
from measure63 import book,digest
assert __debug__ and sys.dont_write_bytecode
assert m.method=='9cb50d71bf068f194703d8a373187e94dcbf405f201e9f3d4a907c395fc7fca7'
assert digest(m.D/'integrity.json')=='01a091147f5eaf44442f595107d98489d9697cdb80f62184c1e3bd2cf925cfe4'
assert digest(D/'PLAN.md')=='0a47920b6cec85ecc6d95efcbeb35e1804dfafbfea0976970dda919a7ab0dc8f'
excluded=set(json.loads((m.D/'integrity.json').read_bytes())['excluded'])
keys=[k for k in book if k not in excluded]
assert len(keys)==572 and not any(m.skip(k)for k in keys)
assert not any(re.search('arpeggiando|988|goldberg|bachgold',k+' '+m.catalog[k]['work'],re.I)for k in keys)
SPLIT=('fit','magna','archive')
method=[digest(D/v)for v in ('shape162.py','measure162.py','PLAN.md')]
def file(k):return L/(k+'.json.gz')
def path(part):return D/(part+'-inputs.json')
def packet(k):
    x=json.loads(gzip.decompress(file(k).read_bytes()))
    assert x['id']==k and x['method']==method and x['recording']==book[k]['sha']
    return x

def summarize(t,u,p,good,agree):
    pools=defaultdict(list)
    counts=Counter()
    for run in m.positions(t,u,good):
        counts['runs']+=1
        counts['strikes']+=len(p[run])
        series=p[run].astype(int).tolist()
        exact=agree[run]
        ratio=np.diff(np.log(np.diff(np.column_stack((t[run],u[run])),axis=0)),axis=0)
        which=defaultdict(list)
        for i in range(1,len(series)-1):
            v=geometry(series,i)
            if v is None:continue
            assert len(v)==len(NAMES)
            xs=series[i-1:i+2]
            turns=xs[0]==xs[2]or (xs[1]-xs[0])*(xs[2]-xs[1])<0
            skips=min(abs(xs[1]-xs[0]),abs(xs[2]-xs[1]))>=3
            strict=exact[i-1:i+2].all()
            both=sum(exact[i-1:i+2])>=2
            inside=i>=2 and i+2<len(series)
            tags=['possible']
            if both:
                tags.append('main')
                if inside:tags.append('inside')
                if strict:tags.append('unanimous')
                if skips:
                    tags.extend(['skips','return'if turns else 'across'])
                    if inside:tags.append('insideSkips')
                    if strict:tags.append('certainSkips')
                else:tags.append('small')
            if skips:tags.append('broad')
            for tag in tags:
                which[tag].append(v+ratio[i-1].tolist())
        for tag,cells in which.items():
            mat=np.asarray(cells,dtype=np.float64)
            # Exact permutation expectation for both target columns, shuffled
            # together within this run and this stratum. Preserve marginals.
            xx=mat.T@mat
            xy=np.outer(mat[:,:-2].sum(0),mat[:,-2:].mean(0))
            pools[tag].append((xx,xy,int(len(cells)>1)*len(cells)))
    result={}
    for tag,rows in pools.items():
        s,q,usable=zip(*rows)
        cov=sum(s)
        result[tag]=dict(n=int(cov[0,0]),runs=len(s),movable=sum(usable),
            upper=np.round(cov[np.triu_indices(len(cov))],11).tolist(),
            permuted=np.round(sum(q),11).tolist())
    return dict(counts=counts,pool=result)

def analyze(k):
    x,p,mapping=(m.local if k in m.src else m.source)(k)
    c,h=m.transients(x)
    c,h=c[h>=.45],h[h>=.45]
    old=m.load(k)['counts']
    assert old['bright']==len(c)
    if len(c)<6:return dict(counts={},pool={})
    a=m.attacks(p,c,h)
    q=a['t']-.00375
    pitch,_=m.comb(x,c,k,mapping.get('offset'))
    idx=m.match(c,q)
    good=abs(c-q[idx])<=.018
    exact=good&(pitch==a['p'][idx])
    z=summarize(c,q[idx],pitch,good,exact)
    assert good.sum()==old['matched']and exact.sum()==old['agree']
    assert all(z['counts'].get(key,0)==old.get(key,0)for key in ('runs','strikes'))
    return z
def prepare(k):
    if file(k).exists():packet(k);return k
    z=dict(id=k,method=method,recording=book[k]['sha'],**analyze(k))
    data=gzip.compress(json.dumps(z,separators=(',',':'),sort_keys=True).encode(),mtime=0)
    tmp=file(k).with_suffix('.part')
    tmp.write_bytes(data);tmp.replace(file(k))
    return k

def record(part,workers):
    assert part in SPLIT and 1<=workers<=3
    if part!='fit':assert (D/'LOCK.md').exists()
    selected=sorted(k for k in keys if book[k]['part']==part)
    L.mkdir(exist_ok=True,parents=True)
    with ProcessPoolExecutor(max_workers=workers)as pool:
        for i,k in enumerate(pool.map(prepare,selected),1):
            if i==1 or i%20==0:print(part,i,len(selected),flush=True)
    complete={k:digest(file(k))for k in selected}
    stats=defaultdict(Counter)
    for k in selected:
        for tag,t in packet(k)['pool'].items():
            stats[tag].update(n=t['n'],runs=t['runs'],movable=t['movable'],recordings=1)
    out=dict(method=method,files=complete,counts=dict(stats))
    print(part,len(selected),dict(stats))
    dest=path(part)
    if dest.exists():assert json.loads(dest.read_bytes())==out
    else:dest.write_text(json.dumps(out,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':record(sys.argv[1],int(sys.argv[2]))
