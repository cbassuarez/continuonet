"""A fair test for the title when composer support is thin. No tuning on held rows."""
import sys
from math import log
from statistics import mean
from pathlib import Path
from collections import Counter,defaultdict
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from observe118 import pins,read,digest,dump,CAT
WORKS=read(CAT)['works']
TASKS={'contact':(0,4),'rhythm':(1,6),'two':(2,2)}
LABELS={'3/4':'CP','6/8':'SG','12/8':'SG'}
def average(rows):return [mean(col)for col in zip(*rows,strict=True)]
def mix(a,b,f):return [x+(y-x)*f for x,y in zip(a,b,strict=True)]
def prepare(doc,task,dedup):
    k,n=TASKS[task]
    return {i:[(j,s,t,1 if dedup else c)for j,s,t,c in d['stats'][k]] for i,d in doc.items()if d['stats'][k]}

def author(i):return WORKS[i]['composer']
def label(i):return WORKS[i]['label']
def balanced(rows):
    if not rows:return
    z=defaultdict(list)
    for i,x in rows.items():z[author(i)].append(x)
    return average([average(a)for a in z.values()])

def table(items,rows,n):
    # Each work gets the same prior mass. Within a context prefer a
    # work's observations if it supplies enough local evidence.
    hist={i:defaultdict(Counter) for i in items}
    for i,h in hist.items():
        for j,s,t,c in rows[i]:
            for u in [(),(j,),(j,s)]:h[u][t]+=c
    cache={}
    def estimate(key):
        if key in cache:return cache[key]
        probs={}
        for i,h in hist.items():
            counts=h[key]
            total=sum(counts.values())
            if not total:continue
            anchor=estimate(key[:-1])if key else [1/n]*n
            probs[i]=mix(anchor,[counts[k]/total for k in range(n)],total/(total+(6 if key else n)))
        p=balanced(probs)
        if p is None:
            if not key:raise ValueError('empty pool')
            p=estimate(key[:-1])
        cache[key]=p
        return p
    return estimate

def losses(p,t):
    return -log(p[t]),sum((x-int(k==t))**2 for k,x in enumerate(p))

def fold(rows,items,test,task,names):
    same=label(test);other=next(x for x in names if x!=same)
    _,n=TASKS[task]
    lists={x:[i for i in items if label(i)==x] for x in names}
    if not all(lists.values()):return
    own,opp=[table(lists[x],rows,n)for x in (same,other)]
    free=table(items,rows,n)
    def pool(context):return mix(own(context),opp(context),.5)
    out=defaultdict(lambda:[0.,0.]);dist=[0]*n
    for j,s,t,c in rows[test]:
        dist[t]+=c
        ix=(j,s)if task!='two'else()
        q=pool(ix)
        methods=dict(marginal=pool(()),position=pool(ix[:1]),pooled=q,free=free(ix),
                     named=mix(q,own(ix),.5),opposite=mix(q,opp(ix),.5))
        for tag,p in methods.items():
            assert abs(sum(p)-1)<1.e-9 and min(p)>0
            a,b=losses(p,t)
            out[tag][0]+=c*a;out[tag][1]+=c*b
    return dict(training=lists,n=sum(dist),dist=dist,loss={k:[x/sum(dist)for x in z]for k,z in out.items()},
                sameRole=all(any(WORKS[i]['role']==WORKS[test]['role']for i in ids)for ids in lists.values()),
                otherEditor=all(any(WORKS[i]['uploader']!=WORKS[test]['uploader']for i in ids)for ids in lists.values()))

def panel(rows,arm,sig,task):
    names=LABELS[sig]
    found={i for i in rows if WORKS[i]['panel']==arm and WORKS[i]['meter']==sig}
    excluded={};scores={}
    single=len({author(i)for i in found})==1
    for test in sorted(found):
        train=sorted(i for i in found if i!=test and (single or author(i)!=author(test)))
        r=fold(rows,train,test,task,names)
        if r:scores[test]=r
        else:excluded[test]='missing label'
    summary={}
    for y in names:
        group={i:r for i,r in scores.items()if label(i)==y}
        if not group:continue
        sample=next(iter(group.values()))
        means={k:balanced({i:r['loss'][k]for i,r in group.items()})for k in sample['loss']}
        summary[y]=dict(works=len(group),records=sum(r['n']for r in group.values()),metrics=means,
            named=sum(r['loss']['named'][0]<r['loss']['pooled'][0]for r in group.values()),
            history=sum(r['loss']['pooled'][0]<r['loss']['marginal'][0]for r in group.values()))
    return dict(hold='work'if single else'composer',scores=scores,excluded=excluded,summary=summary)

def evaluate(doc):
    result={}
    for arm,sigs in [('keys',('3/4','6/8')),('other',LABELS)]:
        for sig in sigs:
            for task in TASKS:
                if task=='contact'and arm!='keys' or task=='two'and sig=='3/4':continue
                out=result[arm+' '+sig+' '+task]={}
                for dedup in (False,True):
                    rows=prepare(doc,task,dedup)
                    out['unique'if dedup else'full']=panel(rows,arm,sig,task)
                for key,tests in [('named',('pooled','opposite','free')),('pooled',('marginal',))]:
                    out[key]=all(len(z['summary'])==2 and not z['excluded']and all(
                        x['metrics'][key][k]<x['metrics'][test][k]for x in z['summary'].values()
                        for test in tests for k in (0,1))for z in (out['full'],out['unique']))
    return result

def main():
    info=read(D/'counts.json')
    assert info['pins']==pins()
    result=evaluate(info['data'])
    dump(D/'evaluation.json',dict(source=digest(D/'counts.json'),code=digest(Path(__file__)),tasks=result))
    for title,z in result.items():
        print(title,z['named'],z['pooled'])
        for k,r in z['full']['summary'].items():
            print(k,r['works'],r['records'],' '.join('%s %.3f'%(m,v[0])for m,v in r['metrics'].items()))
if __name__=='__main__':main()
