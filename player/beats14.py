"""Per-tradition fit of normalized attack spacing. No piano donors.
For acoustic data, training and testing use detected spacing, not annotation.
For comparisons the earlier model sees the same length and orientation.
"""
from pathlib import Path
import json,numpy as np,math
from collections import Counter
from functools import lru_cache
import mic14,feather13,acord14
FR=['stith-fcouperin-ordre1',*['stith-lcouperin-'+str(i) for i in range(1,4)]]
EXT=['stith-couperin','stith-lebegue-1-d','schroeter-fcouperin-5','cueva-lcouperin-12']
def collect():
    data={}
    for f in sorted(Path('corpus14/peaks').glob('*.json')):
        if f.stem not in FR+EXT and not any(Path('corpus14/pipes').glob(f.stem+'.*')):continue
        d=json.load(open(f));src=d['source']
        rows=list(mic14.candidates(d['events']))
        assert len({t for r in rows for t in r['on']})==sum(len(r['on']) for r in rows)
        data[f.stem]=dict(sha256=d['sha256'],source=src,seconds=d['seconds'],bodies=len(rows),attacks=sum(len(r['on']) for r in rows),
            rows=rows if f.stem in FR+EXT[:2] else [])
        print(src,len(rows),flush=True)
    Path('corpus14/measurements.json').write_text(json.dumps(data,indent=1,allow_nan=False))
def raw(r):
    return dict(source=r['source'],gaps=r['gaps'],up=r['keys'][1]>r['keys'][0],prev=r['previous'],beat=r['beat'],window=r['window'])
def design(n,up):
    # One row per gap. Center each predictor per gesture so whole-gesture
    # tempo is not learned as an excess of fast individual attacks.
    x=np.arange(n);q=x/(n-1);l=math.log(n/4)
    z=np.stack([x==0,x==n-1,q,q*(1-q)*4,x%2,(x%2)*q,(x==1),(x==n-2)],1)
    a=np.column_stack([z,z[:,:5]*l,z[:,:5]*int(up),z[:,:5]*(n%2)])
    return a-a.mean(0)
def fit(rows,penalty):
    xx=[];yy=[]
    for r in rows:
        g=np.array(r['gaps']);n=len(g)
        xx.append(design(n,r['up'])/math.sqrt(n))
        yy.append((g/g.mean()-1.)/math.sqrt(n))
    x=np.vstack(xx);y=np.hstack(yy)
    return np.linalg.solve(x.T@x+penalty*np.eye(x.shape[1]),x.T@y)
def predict(n,up,w):
    y=np.clip(1.+design(n,up)@w,.46,2.55)
    return y/y.mean()
def evaluate(rows,w,baseline):
    rec=[]
    for r in rows:
        g=np.array(r['gaps']);n=len(g)
        steps=[(1 if r['up'] else -1)*(j%2) for j in range(n+1)]
        _,old=feather13._prediction(feather13.load(),steps,.8,.7,None)
        prior=feather13._norm(old)
        avg=np.mean([feather13._warp(z,n) for z in baseline],axis=0);avg/=avg.mean()
        X=np.stack([np.ones(n),prior,avg,predict(n,r['up'],w),g/g.mean()])
        e=np.mean((X[:-1]-X[-1])**2,1);c=None
        if n>=4:
            cycles=X[:,1:]+X[:,:-1];cycles/=cycles.mean(1)[:,None]
            c=np.mean((cycles[:-1]-cycles[-1])**2,1)
        rec.append((e,c))
    if not rec:return dict(n=0)
    C=[v for _,v in rec if v is not None]
    return dict(n=len(rec),profile=np.sqrt(np.mean([v for v,c in rec],0)).tolist(),
        cycle_n=len(C),cycles=np.sqrt(np.mean(C,0)).tolist() if C else None)
def train():
    data=json.load(open('corpus14/measurements.json'))
    def get(f):
        p=Path('corpus14/peaks',f+'.json')
        if p.exists():ev=json.loads(p.read_text())['events']
        else:
            import sound14,hashlib
            original=Path('corpus14/french',data[f]['source'])
            assert hashlib.sha256(original.read_bytes()).hexdigest()==data[f]['sha256']
            ev=sound14.taps(sound14.audio(original))[0]
        return list(mic14.candidates(ev))
    def rows(f):
        return [dict(source=[f,r['on'][0]],gaps=r['gaps'],up=r['keys'][1]>r['keys'][0])for r in (data[f]['rows'] or get(f))]
    ac=[raw(r)for r in acord14.examples()]
    fits={'continuo':[r for r in ac if r['source'][0]<=3],'couperin':[r for f in FR for r in rows(f)]}
    test={'continuo':{k:[r for r in ac if r['source'][0]==k]for k in (4,5)},'couperin':{k:rows(k) for k in EXT}}
    models={};report={}
    for k,v in fits.items():
        reg=6 if k=='continuo' else 3
        w=fit(v,reg)
        source=[dict(source=q['source'],up=q['up'],gaps=q['gaps'])for q in v]
        models[k]=dict(weights=w.tolist(),donors=source)
        avg=[np.array(z['gaps'])/np.mean(z['gaps']) for z in v]
        combined=sum(test[k].values(),[])
        stats={f:evaluate(g,w,avg)for f,g in test[k].items()}
        stats['together']=evaluate(combined,w,avg)
        report[k]=dict(train=len(v),attacks=sum(len(r['gaps'])+1 for r in v),regularization=reg,tests=stats,
            length_hist=Counter(len(r['gaps'])+1 for r in v))
        def phases(gestures):
            # Upper first, lower last, at least two complete cycles after
            # the first interval. Avoid classifying the initial lean as
            # part of the first cycle or inventing a final key release.
            a=[r['gaps'] for r in gestures if not r['up'] and len(r['gaps'])>=5 and len(r['gaps'])%2==1]
            if not a:return dict(n=0)
            x=np.array([(g[0]/np.median(g[1:]),sum(g[-2:])/sum(g[1:3])) for g in a])
            return dict(n=len(a),longer_first=int(sum(x[:,0]>1)),shorter_last_cycle=int(sum(x[:,1]<1)),
                median_initial_ratio=float(np.median(x[:,0])),median_final_cycle_ratio=float(np.median(x[:,1])))
        report[k].update(upper_first=dict(fit=phases(v),test=phases(combined)))
        print(k,report[k],flush=True)
    output=dict(columns=['even','V13 conditional shape','mean warped training profile','V14'],
        method='Root mean square relative interval error, each gesture weighted equally. Cycles use all overlapping same-key returns within gestures of five attacks or more. V13 receives known contour, which determines its normalized timing head. The target includes preparation where present. No mean-rate prediction, phase constraint or residual sampling in this test. Split by source work. Modern reenactment evidence only.',
        fits=report)
    Path('results/beats14.json').write_text(json.dumps(output,indent=1,allow_nan=False))
    Path('models/beats14.json').write_text(json.dumps(models,separators=(',',':')))
@lru_cache(None)
def model():return json.load(open('models/beats14.json'))
@lru_cache(None)
def pool(school,n,up):
    d=model()[school];donors=d['donors']
    mass=[math.exp(-1.4*abs(len(y['gaps'])-n)-.58*(up!=y['up'])) for y in donors]
    return np.cumsum(mass),donors
def sample(school,n,up,rng):
    cdf,rows=pool(school,n,up);r=rows[int(cdf.searchsorted(rng.random()*cdf[-1]))]
    w=model()[school]['weights']
    src=np.array(r['gaps'])
    residual=np.log(src/src.mean()/predict(len(src),r['up'],w))
    curve=predict(n,up,w)*np.exp(.68*np.clip(feather13._warp(residual,n),-.55,.55))
    return curve/curve.mean(),float(np.median(src)),r['source']
if __name__=='__main__':
    import sys
    if '--from-audio' in sys.argv:collect()
    train()
