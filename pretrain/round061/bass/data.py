"""Measure sustained bass contact with only completed history in the predictors."""
from pathlib import Path
from collections import Counter,defaultdict
from statistics import median
from math import log2
import json,sys
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'round059/contacts'))
from observations import ROOT,read
CUT=[.35,.60,.80,.95]
def collect():
    parts=read()
    original=json.loads((ROOT/'local/work/aligned.json').read_bytes())
    takes=[]
    for record,((w,person,take),score,cells,notes) in zip(original,parts,strict=True):
        assert (w,person,take)==(record['piece'],record['player'],record['take'])
        raw=sorted({tuple(x)for g in record['groups']for x in g['notes']},key=lambda x:(x[1],x[0]))
        seq=[];history=[];q=[]
        for i,r in sorted(cells.items()):
            if i-1 not in cells:
                history=[];q=[]
            a,b=r['anchors']
            key,t,gate=raw[a];nextkey,z,_=raw[b]
            assert (key,t,nextkey,z)==(r['bass'],r['on'],key+r['bass_motion'],r['end']) and z>t and gate>0
            frac=max(0,min(1,gate/(z-t)))
            elapsed=z-t
            prior=median(q[-6:]) if q else .7
            d=r['written']
            m=r['bass_motion']
            base=[log2(d),log2(max(.16,min(prior,2.))),int(r['downbeat']),int(r['pulse']),int(r['marked']),
                  (key-45)/12.,int(m==0),int(abs(m)==1),int(m<0),min(1,abs(m)/12),int(r['seventh']),int(r['multi'])]
            recent=[(history[-1]-.7)*3,1.] if history else [0.,0.]
            running=[sum((f-.7)*3 for f in history)/(len(history)+2),len(history)/(len(history)+2)]
            seq.append(dict(work=w,musician=person,index=i,down=m==-1,seconds=elapsed,frac=frac,rest=max(z-t-gate,0.),
                tag=bool(history),x=base+recent+running,y=int(np.searchsorted(CUT,frac,side='right'))))
            history.append(frac);q.append(elapsed/d)
        takes.append(seq)
    assert len(takes)==175 and sum(map(len,takes))==16122
    return takes
def describe(rows):
    def summary(s):
        result=dict(n=len(s),players=len({r['musician']for r in s}),positions=len({(r['work'],r['index']) for r in s}))
        if s:
            for key in ['frac','rest']:
                result[key]=np.percentile([r[key] for r in s],[5,25,50,75,95]).round(5).tolist()
        return result
    cases={'all':rows,'long':[r for r in rows if r['seconds']>=1.5],
      'descendingHalf':[r for r in rows if r['down']],
      'both':[r for r in rows if r['seconds']>=1.5 and r['down']]}
    return {name:dict(pooled=summary(data),work={k:summary([r for r in data if r['work']==k])for k in range(1,6)}) for name,data in cases.items()}
if __name__=='__main__':
    rows=[r for seq in collect() for r in seq]
    out=describe(rows)
    print(out['both'])
    print(out['descendingHalf']['pooled'])
    (D/'inventory.json').write_text(json.dumps(out,indent=1)+'\n')
