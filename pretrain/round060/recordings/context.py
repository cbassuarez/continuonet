"""Descriptive check for continued movement near the recording examples."""
from pathlib import Path
import sys,json
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from magna import local
from screen import HERE,TRAIN,source,transients,comb,attacks,match,movements
def audit(k):
    x,p,metadata=(local if k.startswith('m') else source)(k)
    c,h=transients(x)
    keys,comp=comb(x,c,k,metadata.get('offset'))
    a=attacks(p,c,h)
    t=a['t']-.00375
    idx=match(t,c)
    ok=np.abs(c[idx]-t)<=.018
    hit=(keys[idx]==a['p'])&ok
    strong=c[h>=.55]
    groups=movements(a)[0]
    options=[]
    for j,(lo,end) in enumerate(groups):
        for index in range(j+1,len(groups)):
            left,right=groups[index]
            if left-end>4 or max(np.diff(t[lo:right+1]))>.27:break
            end=right
            size=end-lo+1
            if end-lo<19 or t[end]-t[lo]<2 or index<j+2:continue
            portion=slice(lo,end+1)
            s=c[idx[portion]]
            v=ok[portion]
            if v.mean()<.75 or hit[portion].mean()<.5:continue
            excess=np.maximum(0,strong.searchsorted(s[1:])-strong.searchsorted(s[:-1],side='right'))
            if sum(excess)>size/5:continue
            good=v[1:]&v[:-1]&(excess==0)&(np.diff(s)>0)
            dt=np.diff(s)[good]
            if not len(dt):continue
            options.append(dict(at=[round(t[lo],3),round(t[end],3)],strikes=size,movements=index-j+1,
                         onset=int(sum(v)),pitch=int(sum(hit[portion])),ambiguous=int(sum(comp[idx[portion]]>.78)),
                         extra=int(sum(excess)),usable=len(dt),gapMs=np.percentile(dt*1000,[25,50,75]).round(2).tolist()))
    kept=[]
    for r in sorted(options,key=lambda z:z['at'][0]-z['at'][1]):
        if all(r['at'][1]<b['at'][0] or b['at'][1]<r['at'][0]for b in kept):kept.append(r)
    return kept
m=json.loads((HERE/'replication.json').read_bytes())['sources']
out={k:audit(k)for k in TRAIN+[k for k,v in m.items() if any(s['sweeps']>1 and s['strict']for s in v['accepted'])]}
print(len(out),sum(len(x)for x in out.values()))
for k,r in out.items():
    if r:print(k,r[0])
(HERE/'context.json').write_text(json.dumps(out,indent=1)+'\n')
