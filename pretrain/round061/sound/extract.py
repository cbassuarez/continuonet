"""Anonymous statistics of individual spread candidates, read directly from project recordings."""
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json,sys,hashlib
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'round060/recordings'))
from magna import local,src,check,ROOT
from measure import source,transients,match,comb,attacks,LOCAL
OUT=LOCAL/'round061/sound'
catalog=dict(src)
for folder in ['commons','imslp']:
    catalog.update(json.loads((ROOT/'corpus15'/folder/'index.json').read_bytes()))
assert len(catalog)==689
def split(k):
    if not k.startswith('m'):return 'archive'
    return 'fit' if src[k]['player']in('Colin Booth','Kathleen McIntosh','Janine Johnson')else 'magna'
keys=sorted(catalog,key=lambda k:(['fit','magna','archive'].index(split(k)),k))
def manifest():
    seen={};m={}
    for k in keys:
        f=catalog[k]
        assert f['instrument']=='harpsichord'
        m[k]=dict(player=f['player'],sha=f['sha256'],part=split(k),duplicate=seen.get(f['sha256']))
        seen.setdefault(f['sha256'],k)
    return m
def triples(times,keys):
    d=np.diff(times)
    m=np.diff(keys)
    valid=(d>=.034999)&(d<=.160001)&(abs(m)>=2)&(abs(m)<=8)
    span=abs(keys[2:]-keys[:-2])
    return valid[:-1]&valid[1:]&(d[:-1]+d[1:]<=.240001)&(m[1:]*m[:-1]>0)&(span>=6)&(span<=12)

def screen(k,diagnostic=False):
    meta=catalog[k]
    if k in src and not meta['seconds_scanned']:
        check(ROOT.parent/'sources15'/(k+'.mp3'),meta['sha256'])
        return dict(excluded='no usable audio')
    x,p,m=(local if k in src else source)(k)
    c,h=transients(x)
    c,h=c[h>=.45],h[h>=.45]
    if len(c)<6:return dict(excluded='too few strikes')
    freq,amb=comb(x,c,k,m.get('offset'))
    a=attacks(p,c,h)
    t=a['t']-.00375
    idx=match(c,t)
    detected=np.abs(c-t[idx])<=.018
    exact=detected&(freq==a['p'][idx])
    gaps=np.r_[1.,np.diff(c),1.]
    cand=np.flatnonzero(triples(c,freq))
    hits=Counter(strikes=len(c),candidates=len(cand))
    found={};rows=[];last=-1;examples=[]
    for i in cand:
        z=slice(i,i+3)
        for delta,label in ((-.030,'early'),(.030,'late'),(0,'joint')):
            target=c[z]+delta
            nearest=match(target,t)
            if np.all(np.diff(nearest)>0)and np.max(np.abs(t[nearest]-target))<=.018:
                hits[label]+=1
        if not (detected[z].all()and np.min(np.diff(idx[z]))>=1 and exact[z].sum()>=2):continue
        strict=bool(exact[z].all())
        isolated=bool(min(gaps[i],gaps[i+3])>=.129999)
        if diagnostic:isolated=isolated and i>0 and i+3<len(c)
        f=freq[z];up=bool(f[2]>f[0])
        strong=bool(np.max(amb[z])<=.8)
        found[i]=(set(f),up,strict)
        hits['overlapping']+=1
        if i<=last:continue
        last=i+2
        hits['kept']+=1
        hits['up' if up else 'down']+=1
        hits['isolated']+=int(isolated);hits['strict']+=int(strict)
        hits['strong']+=int(strong)
        fast=np.min(np.diff(c[z]))>=.059999
        hits['feasibleSpacing']+=int(fast)
        step=np.abs(np.diff(f)).astype(int)
        def stats(y):
            a,b=np.diff(y)*1000
            return [round(float(a+b),4),round(float(a/(a+b)),6)]
        # No absolute keys or times. Only anonymous interval features,
        # saved unordered for local estimation.
        rows.append([int(up),*map(int,step),round(float(gaps[i]),4) if i else None,
             int(isolated),int(strict),int(strong),int(fast),*stats(c[z]),*stats(t[idx[z]])])
        if strict and isolated and strong and len(examples)<2:
            examples.append([round(float(c[i]),2),round(float(c[i+2]),2)])
    pairs=Counter();cases=[]
    for i,(f,up,s) in found.items():
        j=i+3
        if j not in found or not .209999<=c[j]-c[i]<=.520001:continue
        g,v,z=found[j]
        kind=['other','other','shared','same'][len(g&f)]
        direction='repeat' if up==v else 'opposite'
        separated='separated' if gaps[j]>=.13 else 'close'
        quality='strict' if s and z else 'possible'
        pairs['/'.join([kind,direction,separated,quality])]+=1
        if kind=='same' and up!=v:
            cases.append([round(float(c[i]),3),round(float(c[j+2]),3)])
    if diagnostic:
        from turns import diagnose
        return dict(rows=sorted(rows,key=str),**diagnose(c,freq,idx,detected,exact,found,
            diagnostic if callable(diagnostic) else None, t))
    return dict(counts=hits,pairs=pairs,rows=sorted(rows,key=str),isolatedExamples=examples,reverseExamples=cases)
def task(k):
    dest=OUT/(k+'.json')
    if '--resume' in sys.argv and dest.exists():return
    r=screen(k)
    dest.write_text(json.dumps(r,sort_keys=True,separators=(',',':'))+'\n')
if __name__=='__main__':
    OUT.mkdir(exist_ok=True,parents=True)
    ms=manifest()
    print(Counter(split(k) for k in keys),'duplicates',sum(bool(m['duplicate'])for m in ms.values()),flush=True)
    (D/'sources.json').write_text(json.dumps(ms,indent=1,ensure_ascii=False)+'\n')
    with ProcessPoolExecutor(max_workers=3)as pool:
        for i,r in enumerate(pool.map(task,[k for k in keys if not ms[k]['duplicate']])):
            if i%40==0:print(i,flush=True)
    print('done',flush=True)
