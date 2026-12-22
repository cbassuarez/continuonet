"""Opening and continuation of a single written sequence.
Use late entries in performed continuo to calibrate optional decoration.
"""
import math,json
from functools import lru_cache
from pathlib import Path
import numpy as np
import trajectories

def features(x,seconds,prior):
    dur=math.log2(max(.20,min(3.,seconds)))
    return [1.,dur,dur*dur,*x, float(prior is None),float(bool(prior))]
def cases():
    scores,takes,midi=trajectories.inputs()
    for take in takes:
        k=take['piece'];seq=scores[k];times=[g['t'] for g in take['groups']]
        keys=midi[k,take['player'],take['take']]
        marks={(m,a) for m,a,u in keys}
        anchors={(v['b'],a) for v,a in zip(seq,times)}
        on=[t for m,t,u in keys if m>=48 and (m,t) not in anchors and u>=.030]
        prev=None
        for i,(a,b) in enumerate(zip(times,times[1:])):
            if ((seq[i]['b'],a) not in marks or (seq[i+1]['b'],b) not in marks or
                seq[i]['do'] is None or not .20<=b-a<=4.5):
                prev=None;continue
            y=any(a+max(.160,(b-a)*.25)<t<b-min(.08,.12*(b-a)) for t in on)
            yield k,features(trajectories.state(seq,i),b-a,prev),int(y)
            prev=y

def logistic(z):return 1./(1.+np.exp(-z))
def fit(X,y):
    w=np.zeros(X.shape[1]);penalty=np.eye(len(w))*22.;penalty[0,0]=0.
    for _ in range(12):
        p=logistic(X@w)
        w-=np.linalg.solve(X.T@((p*(1-p))[:,None]*X)+penalty,X.T@(p-y)+penalty@w)
    return w
def train():
    g,x,y=map(np.asarray,zip(*cases()))
    tr=g<4
    w=fit(x[tr],y[tr]);v=fit(x[tr,:-2],y[tr])
    out=dict(n=int(sum(tr)),rate=float(y[tr].mean()),method='Brier score for at least one late upper attack. Constant training rate, score plus measured window duration, then add preceding late entry. No label for hand or ornament. Works 004 and 005 informed the choice of application during development.',works={})
    for k in [4,5]:
        keep=g==k
        out['works'][k]=dict(n=int(sum(keep)),actual=float(y[keep].mean()),
            scores=[float(np.mean((p-y[keep])**2)) for p in [out['rate'],logistic(x[keep,:-2]@v),logistic(x[keep]@w)]])
    Path('models/space12.json').write_text(json.dumps(w.tolist()))
    Path('results/space12.json').write_text(json.dumps(out,indent=1))
    print(out)
@lru_cache(None)
def weights():return json.loads(Path('models/space12.json').read_text())
def estimate(x,d,previous):
    return float(logistic(sum(a*b for a,b in zip(weights(),features(x,d,previous)))))
if __name__=='__main__':train()
