"""A joined crest and a second attack are different events. This is a sensitivity analysis."""
from pathlib import Path
from collections import Counter
import sys,json
import numpy as np
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fit import PARTS,fit,motor
from extract import screen,manifest,keys,OUT,D
DEST=OUT.parent/'turns'
def diagnose(t,p,idx,det,exact,found,measure=None,clock=None):
    counts=Counter()
    examples={}
    def heard(label,i,j):
        counts[label]+=1
        if measure is not None:measure(label,t[i:j],clock[idx[i:j]],bool(exact[i:j].all()))
        if exact[i:j].all():
            counts[label+'Strict']+=1
            examples.setdefault(label,[round(float(t[i]),3),round(float(t[j-1]),3)])
    for i,(f,up,_) in found.items():
        for n,k in ((2,'pivot'),(3,'restrike')):
            if i+n not in found:continue
            g,other,_=found[i+n]
            if other==up:continue
            if n==3 and idx[i+2]>=idx[i+3]:continue
            counts[k+'Opposite']+=1
            if f==g:
                heard(k,i,i+n+3)
                if n==3 and .209999<=t[i+n]-t[i]<=.520001:counts['original']+=1
    step=np.diff(p)
    gap=np.diff(t)
    move=(abs(step)>=2)&(abs(step)<=8)&(gap>=.034999)&(gap<=.160001)&(np.diff(idx)>0)
    phase=t[2:-1]-t[:-3]
    dyads=move[:-2]&move[2:]&(step[:-2]*step[2:]<0)&(phase>=.209999)&(phase<=.520001)
    for i in np.flatnonzero(dyads):
        if not det[i:i+4].all() or idx[i+1]>=idx[i+2] or not exact[i+1:i+3].all() or exact[i:i+4].sum()<3:continue
        counts['dyadOpposite']+=1
        if p[i]==p[i+3] and p[i+1]==p[i+2]:heard('dyad',i,i+4)
    return dict(events=counts,examples=examples)
def worker(k):
    dest=DEST/(k+'.json')
    if '--resume' in sys.argv and dest.exists():return
    a=screen(k,True)
    old=json.loads((OUT/(k+'.json')).read_bytes())
    clean=lambda d: sorted((r[:4]+r[5:]for r in d.get('rows',[])),key=str)
    assert clean(old)==clean(a),k
    dest.write_text(json.dumps(a,separators=(',',':'))+'\n')
def summary():
    book=manifest()
    total={};rows=[];windows={}
    for g in PARTS:
        counts=Counter()
        for k in keys:
            if book[k]['part']!=g:continue
            x=json.loads((DEST/(k+'.json')).read_bytes())
            counts.update(x.get('events',{}))
            if x.get('examples'):windows[k]=x['examples']
            for r in x.get('rows',[]):rows.append((g,k,book[k]['player'],r))
        total[g]=counts
    m=motor(rows)
    reduced=[v for v in rows if v[-1][3] is not None]
    _,decisions=fit(reduced)
    print(total,len(rows),len(reduced),decisions,m['support'])
    (D/'turns.json').write_text(json.dumps(dict(totals=total,n=len(rows),withPredecessor=len(reduced),
        withoutOpening=decisions,measuredFlanks={k:v for k,v in m.items() if k!='centers'},windows=windows),indent=1)+'\n')
if __name__=='__main__':
    DEST.mkdir(exist_ok=True)
    assert not any(r['duplicate'] for r in manifest().values())
    with ProcessPoolExecutor(max_workers=3)as pool:
        for i,r in enumerate(pool.map(worker,keys)):
            if i%40==0:print(i,flush=True)
    summary()
