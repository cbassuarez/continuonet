"""Cross-clock pooled moments of timing. Keep audio, keys and timelines in memory."""
from pathlib import Path
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import re,json,gzip,sys
import numpy as np

D=Path(__file__).resolve().parent
PRE=D.parents[1]
L=PRE.parent/'local/round063/pace'
def digest(p):return sha256(p.read_bytes()).hexdigest()
pins={
 'round061/sound/sources.json':'eb60b350affba8453ae880383144887d1d70e3b1536c3e3a927e3a8f076ad567',
 'round061/sound/extract.py':'ab61a98e47510171276fc0eb19bb0982552eff120e24f73dd414e31d5e1bebb9',
 'round060/recordings/magna.py':'be9232a9dd8fe949ef82601329b6fd9d137edb47f9d23aa76b3b6e94144a079c',
 'round060/recordings/measure.py':'0e61451b2b2a9abb57aee0e99d83e054eb86b5f9c5fa0fb691e27e494954e8b0',
 'round063/pace/PLAN.md':'9718c12b95984c38283b710606fc60d7ebf9aa45bd8916ab8294df5b7bca3a49'}
assert __debug__ and sys.dont_write_bytecode and all(digest(PRE/p)==v for p,v in pins.items())
sys.path.insert(0,str(PRE/'round061/sound'))
from extract import catalog,local,src,source,manifest,transients,comb,attacks,match
book=json.loads((PRE/'round061/sound/sources.json').read_bytes())
assert book==manifest()
method=digest(Path(__file__))
def skip(k):
    if book[k]['duplicate']:return 'duplicate'
    if re.search('goldberg|bachgold|988|arpeggiando',k+' '+catalog[k]['work'],re.I):return 'excluded work'
    if k in src and not catalog[k]['seconds_scanned']:return 'no music'
def path(k):return L/(k+'.json.gz')
def load(k):
    row=json.loads(gzip.decompress(path(k).read_bytes()))
    assert row['key']==k and row['method']==method and row['sha']==book[k]['sha'] and row['skip']==skip(k)
    return row

def movement(keys):
    d=np.diff(keys)
    w=np.lib.stride_tricks.sliding_window_view(d,3)
    mag=abs(w)
    return bool(np.any(((w>0).all(1)|(w<0).all(1))&(mag.sum(1)>=8)&(mag.max(1)<=9)&((mag>=3).sum(1)>=2)))

def positions(t,h,x):
    # Start and stop on actual contiguous matched groups, with no jumps over other bright attacks.
    ok=(np.diff(t)>=.048-1e-8)&(np.diff(t)<=.205+1e-8)&(np.diff(h)>=.038-1e-8)&(np.diff(h)<=.225+1e-8)
    ok&=x[:-1]&x[1:]
    edges=np.flatnonzero(np.diff(np.r_[0,ok,0]))
    for start,end in edges.reshape(-1,2):
        if end-start>=5:yield slice(start,end+1)

def moments(g,n):
    # One exact expectation over all permutations of this run, preserving the paired clocks.
    v=np.log(g/.1)
    y=np.column_stack([np.ones(len(g)-n),*(np.lib.stride_tricks.sliding_window_view(a,n+1)[:,::-1]for a in v.T)])
    size=1+2*(n+1)
    assert y.shape==(len(g)-n,size)
    same=v.T@v/len(v)
    other=(np.outer(v.sum(0),v.sum(0))/len(v)-same)/(len(v)-1)
    shuffled=np.zeros((size,size))
    shuffled[0,0]=1.
    shuffled[0,1:]=shuffled[1:,0]=np.repeat(v.mean(0),n+1)
    shuffled[1:,1:]=np.kron(other,np.ones((n+1,n+1)))+np.kron(same-other,np.eye(n+1))
    return y,shuffled

def describe(d):
    # Each run contributes one value to each histogram. Bins are integer ms.
    q=np.percentile(d,[10,25,50,75,90],axis=0)
    block=np.lib.stride_tricks.sliding_window_view(d,4,axis=0).mean(-1)
    return dict(center=q[2],iqr=q[3]-q[1],tenNinety=q[4]-q[0],swing4=np.ptp(block,axis=0),
        local=np.median(abs(np.diff(d,axis=0)),axis=0),offPair=np.median(abs(d[2:]-d[:-2]),axis=0))

def calculate(t,h,p,good,exact):
    counts=Counter()
    res={}
    for sl in positions(t,h,good):
        f=p[sl]
        g=np.diff(np.column_stack((t[sl],h[sl])),axis=0)
        mv=movement(f)
        n=len(g)+1
        tags=['all']
        if n>=9:tags.append('long')
        if exact[sl].mean()>.5:tags.append('majority')
        if mv:tags.append('motion')
        brisk=np.median(g[:,0])<=.120001
        if brisk:tags.append('brisk')
        if brisk and mv:tags.append('movingFast')
        if n>=9 and brisk:tags.append('longFast')
        counts['runs']+=1
        counts['strikes']+=n
        stats=describe(g*1000.)
        for depth in ([4,8] if n>=10 else [4]):
            y,shuffle=moments(g,depth)
            strict=np.lib.stride_tricks.sliding_window_view(exact[sl],depth+2).sum(1)>=np.ceil((depth+2)*2/3)
            for tag in tags+(['strict']if strict.any() else []):
                rows=y[strict]if tag=='strict'else y
                dest=tag+str(depth)
                if dest not in res:
                    res[dest]=dict(n=0,runs=0,xx=np.zeros_like(shuffle),null=np.zeros_like(shuffle),
                                    hist=defaultdict(Counter))
                val=res[dest]
                val['runs']+=1
                val['n']+=len(rows)
                val['xx']+=rows.T@rows
                val['null']+=len(rows)*shuffle
                if depth==4 and tag!='strict':
                    for metric,pair in stats.items():
                        for clock,v in zip(['b','h'],pair,strict=True):
                            val['hist'][metric+clock][int(round(v))]+=1
    for key,r in res.items():
        for label in ['xx','null']:
            a=r[label]
            r[label]=np.round(a[np.triu_indices_from(a)]/r['n'],13).tolist()
    return dict(counts=counts,pool=res)
def analyze(k):
    x,p,m=(local if k in src else source)(k)
    c,h=transients(x)
    c,h=c[h>=.45],h[h>=.45]
    if len(c)<6:return dict(counts=dict(bright=len(c)),pool={})
    a=attacks(p,c,h)
    q=a['t']-.00375
    freq,_=comb(x,c,k,m.get('offset'))
    idx=match(c,q)
    good=abs(c-q[idx])<=.018
    exact=good&(freq==a['p'][idx])
    baseline={label:int((abs(c+d-q[match(c+d,q)])<=.018).sum())for d,label in [(-.03,'early'),(.03,'late')]}
    result=calculate(c,q[idx],freq,good,exact)
    result['counts'].update(bright=len(c),matched=int(good.sum()),agree=int(exact.sum()),**baseline)
    return result
def process(k):
    if path(k).exists():
        load(k)
        return k
    data=dict(key=k,sha=book[k]['sha'],method=method,skip=skip(k))
    if not skip(k):data.update(analyze(k))
    blob=gzip.compress(json.dumps(data,sort_keys=True,separators=(',',':')).encode(),mtime=0)
    stage=path(k).with_suffix('.tmp')
    stage.write_bytes(blob)
    stage.replace(path(k))
    return k
def inventory():
    results={}
    for split in ('fit','magna','archive'):
        records={k:load(k)for k in book if book[k]['part']==split and path(k).exists()}
        work={k:r for k,r in records.items()if not r['skip']}
        stats=dict(n=len(records),kept=len(work),excluded=Counter(r['skip']for r in records.values()if r['skip']),
                   counts=sum((Counter(r['counts'])for r in work.values()),Counter()),sets={})
        for label in sorted(set().union(*(set(r['pool'])for r in work.values()))):
            subset={k:r['pool'][label]for k,r in work.items() if label in r['pool']}
            stats['sets'][label]=dict(players=len(set(book[k]['player']for k in subset)),recordings=len(subset),
                runs=sum(r['runs']for r in subset.values()),windows=sum(r['n']for r in subset.values()))
        results[split]=stats
        print(split,stats['n'],stats['kept'],stats['counts'],stats['sets'].get('all4'),stats['sets'].get('motion4'),flush=True)
    if sum(x['n'] for x in results.values())==len(book):
        files={k:digest(path(k))for k in book}
        (D/'inventory.json').write_text(json.dumps(dict(method=method,pins=pins,statistics=results,
             skipped={k:skip(k)for k in book if skip(k)},outputs=files),indent=1)+'\n')
if __name__=='__main__':
    L.mkdir(parents=True,exist_ok=True)
    if '--count' not in sys.argv:
        selection=list(book)
        if '--pilot' in sys.argv:selection=[k for k in selection if not skip(k)][:5]
        with ProcessPoolExecutor(max_workers=3) as pool:
            for i,k in enumerate(pool.map(process,selection)):
                if i%25==0:print(i,k,flush=True)
    inventory()
