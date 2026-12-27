"""Fresh three-strike windows from verified bass spans. No matching by desired release."""
from pathlib import Path
from collections import Counter,defaultdict
from bisect import bisect_left
import gzip,json,sys
from hashlib import sha256
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from contact66 import check,dump,L,PRE,sha,quant

def labels(x):
    p,q,d1,d2,first,since,mid,full=x
    yield 'all'
    yield 'held' if since else 'immediate'
    if first:yield 'entry'
    yield 'through'if p*q>0 else 'back'if p==-q else 'change'
    yield 'leap'if min(abs(p),abs(q))>=3 else'step'
    if p*q>0:
        yield 'rise' if q>0 else 'fall'
        if abs(p+q)<=12 and d1+d2<=240:
            yield 'sweep'
            if min(abs(p),abs(q))>=3:yield 'wideSweep'
    if full>=0:yield 'compact'
def opportunities(parts,width,dist):
    import collect
    for tag,score,cells,notes in parts:
        on=[x[1]for x in notes]
        for i,r in sorted(cells.items()):
            if r['multi']:continue
            a,b=collect.us(r['on']),collect.us(r['end'])
            cut=max(48,r['bass']+3)
            ix=bisect_left(on,a);stop=bisect_left(on,b)
            lead=any(v>=cut for v,t,u in notes[bisect_left(on,a-48000):ix])
            keys=[n for n in notes[ix:stop]if n[0]>=cut]
            groups=list(collect.group(keys,width))
            valid=[collect.label(g,a,b,lead)=='one'for g in groups]
            for j in range(len(groups)-2):
                if not all(valid[j:j+3]):continue
                (x,u,d),(y,v,e),(z,w,f)=[g[0]for g in groups[j:j+3]]
                if not 63000<=v-u<=236000 or not 63000<=w-v<=236000:continue
                p,q=y-x,z-y
                if not 0<abs(p)<=9 or not 0<abs(q)<=9:continue
                feasible=x!=z and max(x,y,z)-min(x,y,z)<=12
                lag=(min(d,e,f)-w)/1000
                middle=(e-w)/1000
                ends=[int(middle>=12),int(lag>=32)if feasible else -1]
                record=(p,q,round((v-u)/1000,3),round((w-v)/1000,3),int(j==0 and u-a<=120000),
                        int(j>0),*ends)
                for name in labels(record):
                    g=dist[str(tag[0])+'|'+name]
                    g['players'].add(tag[1]);g['sites'].add(i)
                    if feasible:g['chord'].append(lag)
                    g['duration'].append(middle)
                yield tag,record
def describe(g):
    v=g['chord'];d=g['duration']
    return dict(players=len(g['players']),sites=len(g['sites']),windows=len(d),overlap=sum(t>=12 for t in d),
                overlapMs=quant(d),compact=len(v),together=sum(t>=32 for t in v),togetherMs=quant(v))
def run():
    check()
    assert sha(D/'GATHER.md')=='caa88796c10834c1f18c0fce22ab4ac8d6291c1979bf58b391340ed5c3177b9c'
    sys.path.insert(0,str(PRE/'round062/contacts'))
    import collect
    parts=collect.read()
    musicians=sorted({p for (w,p,t),*rest in parts})
    results={}
    for width in [12,24,36]:
        dist=defaultdict(lambda:dict(players=set(),sites=set(),chord=[],duration=[]))
        counts=defaultdict(Counter)
        for (w,p,take),row in opportunities(parts,width*1000,dist):
            k=str(w)+'|'+str(musicians.index(p))
            counts[k][json.dumps(row,separators=(',',':'))]+=1
        raw=json.dumps(counts,sort_keys=True,separators=(',',':')).encode()
        path=L/('groups'+str(width)+'.json.gz')
        if path.exists():assert gzip.decompress(path.read_bytes())==raw
        else:path.write_bytes(gzip.compress(raw,mtime=0))
        results[str(width)]=dict(summary={name:describe(g)for name,g in dist.items()},sha256=sha256(raw).hexdigest())
        if width==24:
            for k,r in sorted(results[str(width)]['summary'].items()):
                if k.split('|')[1] in ('all','sweep','wideSweep','back','change'):
                    print(k,*[r[t]for t in ('windows','overlap','compact','together','players','sites')],flush=True)
    dump(D/'groups.json',dict(method=sha(Path(__file__)),widths=results))
if __name__=='__main__':run()
