"""Two independent attack clocks. Save pooled timing statistics only."""
import numpy as np
from measure import TRAIN, VALID, CONTRAST, ROOT, LOCAL, HERE, source, transients, attacks, movements, comb, match
import json, math, hashlib
from concurrent.futures import ProcessPoolExecutor

OUT=LOCAL/'round060/recordings'
def supplementary():
    other=[]
    for cat in ('imslp','commons'):
        for k,v in json.loads((ROOT/'corpus15'/cat/'index.json').read_bytes()).items():
            if v['instrument']=='harpsichord' and v['player'] not in ('Stefano Ligoratti','Simone Stella'):
                other.append(k)
    return sorted(other)

def pool(g,good,dist):
    # Sufficient statistics. Index 2 allows exact centering of prior pace.
    rows=[];past=[]
    for j,ok in enumerate(good):
        if not ok:
            past=[];continue
        y=math.log(g[j]/.1)
        rows.append([1.,sum(past[-3:])/max(1,len(past[-3:])),int(bool(past)),
             abs(dist[j])/4-1,int(j>0 and dist[j]*dist[j-1]<0),int(dist[j]<0),y])
        past.append(y)
    a=np.array(rows)
    return a.T@a/len(rows)

def analyze(k,source_fn=source):
    x,peaks,meta=source_fn(k)
    shift=meta.pop('offset',None)
    c,h=transients(x)
    pitch,competitor=comb(x,c,k,shift)
    a=attacks(peaks,c,h)
    runs,groups=movements(a)
    t=a['t']-.00375
    loc=match(t,c)
    valid=np.abs(c[loc]-t)<=.018
    agrees=valid&(pitch[loc]==a['p'])
    strong=c[h>=.55]
    cases=[]
    check=np.zeros(5,dtype=int)
    for group in groups:
        i,j=group[0][0],group[-1][1]
        sl=slice(i,j+1)
        v=valid[sl];hit=agrees[sl]
        def shifted(delta):
            y=t[sl]+delta
            return int(np.sum(np.abs(c[match(y,c)]-y)<=.018))
        check+=[len(v),v.sum(),hit.sum(),shifted(-.03),shifted(.03)]
        if v.mean()<.75 or hit.mean()<.5:continue
        r=c[loc[sl]]
        g=np.diff(r)
        extra=strong.searchsorted(r[1:])-strong.searchsorted(r[:-1],side='right')
        good=v[:-1]&v[1:]&(g>0)&(extra==0)
        if sum(good)<3:continue
        dist=np.diff(a['p'][sl])
        lo,med,hi=np.percentile(g[good]*1000,[25,50,75])
        cases.append(dict(seconds=[round(t[i],3),round(t[j],3)],sweeps=len(group),
            strikes=len(v),matched=int(v.sum()),same=int(hit.sum()),strict=bool(v.mean()>=.9 and hit.mean()>=2/3),
            ambiguous=int(np.sum(competitor[loc[sl]]>.78)),extra=int(np.sum(extra>0)),
            kept=int(good.sum()),historyPairs=int(sum(good[:-1]&good[1:])),
            turnGaps=int(sum((dist[:-1]*dist[1:]<0)&good[1:])),quartilesMs=[round(float(y),3) for y in (lo,med,hi)],
            spans=[int(abs(a['p'][m]-a['p'][n])) for m,n in group],
            harmonicDisagreementMs=round(float(np.median(abs(g[good]-np.diff(t[sl])[good]))*1000),3)))
        for typ,times in [('bright',g),('harmonic',np.diff(t[sl]))]:
            cases[-1][typ]=pool(times,good,dist).tolist()
    res=dict(key=k,meta=meta,runs=len(runs),candidates=len(groups),clocks=check.tolist(),accepted=cases)
    out=OUT/(k+'.json')
    out.write_text(json.dumps(res)+'\n')
    return k,len(groups),len(cases),sum(s['kept'] for s in cases)

if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    for k in TRAIN:print(analyze(k),flush=True)
    with ProcessPoolExecutor(max_workers=2) as pool:
        for i,r in enumerate(pool.map(analyze,VALID+CONTRAST+supplementary(),chunksize=1)):
            if i<6 or i%20==19:print(i,r,flush=True)
