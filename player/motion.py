"""Calibrate distinct onset rates in whole takes and written variation scores."""
import numpy as np,json
from pathlib import Path
import longform
from functools import lru_cache

def fit():
    rates=[];chunk=[];last=None
    source=json.load(open('models/touches.json'))
    for r in source:
        key=r['ref']
        if not last or key[:3]!=last[:3] or key[3]!=last[3]+1:chunk=[]
        chunk.append(r);last=key
        if len(chunk)<6:continue
        a=0.;notes=[]
        for g in chunk:
            d=g['d']
            notes.append([g['b'],a,a+d*g['timing'][1],1])
            notes.extend([m+g['b'],a+max(0,t)*d,a+u*d,0] for m,t,u,h in g['notes'] if not h and u>0)
            a+=d
        rates.append(longform._describe(notes,a)[0]);chunk=chunk[3:]
    data=longform._read(Path('studies/variation'))[0]
    percentiles=[.10,.50,.90]
    quiet=np.quantile(rates,percentiles)
    solo=np.mean([np.quantile(x[:,0],percentiles) for x in data.values()],0)
    # Match the low end of accompaniment and the high end of solo play.
    target=[quiet[0],(quiet[1]+solo[1])/2,solo[2]]
    report=dict(quantiles=percentiles,human_chunks=len(rates),written_sections=sum(map(len,data.values())),
                accompaniment=quiet.tolist(),written=solo.tolist(),target=target,units='log2 attacks per quarter')
    print(report)
    Path('models/motion.json').write_text(json.dumps(report,indent=1))
@lru_cache(None)
def goal():return np.array(json.load(open('models/motion.json'))['target'])
def score(x):
    x=np.sort(x);i=np.array([.1,.5,.9])*(len(x)-1)
    quantiles=np.interp(i,np.arange(len(x)),x)
    err=quantiles-goal()
    return np.exp(-.80*np.abs(err)).mean()
if __name__=='__main__':fit()
