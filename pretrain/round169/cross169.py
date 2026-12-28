"""Out-of-domain rhythm transfer on complete R098 validation sequences."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fit169 import D,o,f,KEYS,table,gain
from collections import defaultdict
from random import Random
sys.path.insert(0,str(D.parent/'round098'))
from observe98 import read,validated
def label(i):
    # R118's 3 groups and up share one class. R098-6 retains the late pair.
    return (0,0,2,1,3,3,4,5,5,5,5)[i]
def score(panel):
    catalogue=validated()
    sources=[f.WORKS[i]for i in KEYS]
    avoid={r['sha256']for r in sources};names={(r['composer'],r['work'].lower())for r in sources}
    get=table('rhythm','3/4',tuple(KEYS))
    b=o.read(D/'bar169.json')['rhythm']['3/4']
    rows=defaultdict(list)
    for k,key,p in read(panel):
        if [p['n'],p['d']]!=[3,4]:continue
        r=catalogue[k]
        if r['sha256']in avoid or (r['author'],r['work'].lower())in names:continue
        if '/publicdomain/'not in r['license']:continue
        labels=[label(y[0])for x,y in p['cells']]
        for j in range(3,len(labels)):
            lower=p['cells'][j][0]
            rows[key].append((j%3,labels[j-1],labels[j-3],labels[j],int(lower[2]and not lower[3])))
    losses={}
    for match in [False,True]:
        work={}
        for key,v in rows.items():
            samples={j:[q[2]for q in v if q[0]==j]for j in range(3)}
            for j,w in samples.items():Random('169-check-'+key+str(j)).shuffle(w)
            scores=[]
            for j,y,z,t,held in v:
                sh=samples[j].pop()
                if match and not held:continue
                q=get((j,y))
                a=[f.losses(row,t)for row in (q,gain(q,z,b),gain(q,sh,b))]
                scores.append([i for pair in a for i in pair])
            if scores:work[key]=dict(loss=f.average(scores),n=len(scores))
        if not work:continue
        sums=f.average([v['loss']for v in work.values()]);n=sum(w['n']for w in work.values())
        losses['steady'if match else 'all']=dict(work=work,loss=sums,n=n)
        print(panel,match,n,len(work),[round(x,4)for x in sums])
    return losses
if __name__=='__main__':
    o.dump(D/'cross.json',{t:score(t)for t in ('work','composer')})
