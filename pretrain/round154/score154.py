"""Fixed conditional forecasts on each reserved arm. No estimation or reselection."""
from pathlib import Path
import sys,json
from collections import Counter
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import fit154 as f
from fit154 import read,D,L,digest,summary,evaluate,forecast,rows
from itertools import product

def pack(obj):
    # Enumerate valid states including backoffs so the player would not
    # need the corpus, optimizer, floating-point counts, or a Python ML runtime.
    table={}
    for kind in ['triad','other','octave','open','wide']:
        states={}
        for n in (2,3,4):
            for pattern in product('012',repeat=n):
                if any(a==b for a,b in zip(pattern,pattern[1:])):continue
                t=''.join(pattern)
                a=f.Row('','',kind,t,0,0,1,0,1,None)
                p=f.count_pred(obj['counts'],a,4)
                states[t]=min(254,max(1,round(255*p)))
        table[kind]=states
    return table

def keys(r):
    return r.shape,f.canon(r.ranks[-12:])
def gap(rr,a,b,mask):
    # Conditional mean paired log loss difference by work, then bootstrap
    # complete work groups; never bootstrap individual contacts.
    works=sorted({r.work for r,w in zip(rr,mask) if w})
    if not works:return {}
    delta=[]
    for key in works:
        w=[v*(key==r.work)for v,r in zip(mask,rr)]
        delta.append(summary(rr,a,w)['loss']-summary(rr,b,w)['loss'])
    res=np.random.default_rng(154017).choice(delta,(5000,len(works)),replace=True).mean(axis=1)
    return dict(works=len(works),mean=round(float(np.mean(delta)),8),
        wins=sum(z< -1e-7 for z in delta),losses=sum(z>1e-7 for z in delta),
        limits=np.round(np.quantile(res,[.025,.975]),8).tolist())

def eval_hand(test,train,obj,sel,table):
    p=forecast(obj,test)
    raw=p[sel['base']]
    compact=np.array([table[r.shape][r.ranks[-4:]]/255. for r in test])
    p['packed']=compact
    p['reset']=np.array([table[r.shape][r.ranks[-2:]]/255. for r in test])
    p['short3']=np.array([table[r.shape][r.ranks[-3:]]/255. for r in test])
    if len(test):
        assert abs(raw-compact).max()<=1/255
    history={keys(r)for r in train}
    uploaders={r.uploader for r in train}
    duplicates=Counter()
    for r in test:duplicates[r.work,keys(r)]+=r.n
    def slices(r):
        return dict(upper=1,fast=r.fast,octave=int(r.shape=='octave'),open=int(r.shape=='open'),
            other=int(r.shape=='other'),wide=int(r.shape=='wide'),four=int(len(r.ranks)>=4),
            twelve=int(len(r.ranks)>=12),newContext=int(keys(r)not in history),
            unique=1/duplicates[r.work,keys(r)],otherUploader=int(bool(r.uploader) and r.uploader not in uploaders),
            circuit=int(len(r.ranks)>=6 and r.ranks[-6:-3]==r.ranks[-3:]))
    weights=[slices(r)for r in test]
    masks={k:[d[k]*r.n for r,d in zip(test,weights)]for k in weights[0]} if weights else {}
    for tag in ['upper','fast','four','twelve','unique','newContext','otherUploader','circuit']:
        if tag not in masks:continue
        masks['triad'if tag=='upper'else 'triad-'+tag]=[n*(r.shape=='triad')for n,r in zip(masks[tag],test)]
    selected=['count2','mirror2','count4','packed','reset','short3']
    slices_by_key={tag:{k:summary(test,p[k],m)for k in selected}for tag,m in masks.items()}
    deltas={tag:{k:gap(test,compact,p[k],masks[tag])for k in ('count2','mirror2','reset')}
            for tag in ['upper','triad'] if tag in masks}
    return dict(scores=evaluate(test,p),slices=slices_by_key,paired=deltas,
        authors=len({r.author for r in test}),uploaders=len({r.uploader for r in test if r.uploader}),
        byteMax=round(float(max(abs(compact-raw),default=0)),9),
        byteChanged=sum(r.n for r,u,v in zip(test,raw,compact)if (u>=.5)!=(v>=.5)))

def review():
    dev,obj=f.frozen()
    chosen=dev['selection']
    assert chosen['base']==chosen['exported']=='count4'
    table=pack(obj)
    assert digest(L/'table.json')==json.loads((D/'lock.json').read_bytes())['table']
    assert json.loads((L/'table.json').read_bytes())==table
    body={}
    data=read('fit')
    checks={}
    for arm in f.obs.ARMS[1:]:
        known=read(arm)
        assert digest(f.obs.path(arm))==json.loads((D/(arm+'-counts.json')).read_bytes())['sha256']
        assert not ({r['work']for r in known.values()}&{r['work']for r in data.values()})
        assert not ({r['sha256']for r in known.values()}&{r['sha256']for r in data.values()})
        if arm=='composer':
            assert not ({r['author']for r in known.values()}&{r['author']for r in data.values()})
        score=body[arm]={hand:eval_hand(rows(known,hand),rows(data),obj,chosen,table)
                         for hand in ['upper','lower']}
        a=score['upper']['scores']
        if arm in ('work','composer'):
            tri=a['count4']['triad']
            checks[arm+'-support']=tri['works']>=4 and tri['events']>=50
            for scope in ('upper','triad'):
                checks[arm+'-'+scope]=bool(a['count4'][scope]['works']) and all(
                    a[method][scope]['loss']<a[baseline][scope]['loss']
                    for method in ['count4','packed']for baseline in ['count2','mirror2'])
        for k in ['mirror2','count2','count4','packed','full12','byte12']:
            print(arm,k,*[(a[k][scope].get('loss'),a[k][scope]['events'],a[k][scope]['works'])for scope in ['upper','triad']])
    return dict(pins={k:digest(D/k)for k in ['development.json','score154.py','LOCK.md','lock.json']+
                         [arm+'-counts.json'for arm in f.obs.ARMS]},checks=checks,
                eligible=all(checks.values()),arms=body)
def lock():
    dev,obj=f.frozen()
    assert dev['selection']['base']=='count4'
    f.save(L/'table.json',pack(obj))
    out=dict(development=digest(D/'development.json'),weights=dev['weights'],table=digest(L/'table.json'),
             score=digest(D/'score154.py'),selection='count4')
    if (D/'lock.json').exists():assert out==json.loads((D/'lock.json').read_bytes())
    else:f.save(D/'lock.json',out)
    print(out)
if __name__=='__main__':
    lock()
    if 'review'in sys.argv[1:]:
        report=review()
        print(report['checks'])
        if (D/'review.json').exists():assert report==json.loads((D/'review.json').read_bytes())
        else:f.save(D/'review.json',report)
