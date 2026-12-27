"""Post-plan overlap checks on matched release leads and pace. No new fit."""
from collections import defaultdict
from pathlib import Path
from math import log2
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import learn29 as fit
import numpy as np
from extract29 import write


def match(d):
    # Within work and player. Match accent and written duration exactly.
    x=d['x']
    exposed=x[:,-4:-1].any(axis=1)
    control=~x[:,-4:].any(axis=1)
    lead=x[:,fit.c]
    candidates=[]
    for i in np.where(exposed)[0]:
        ix=control&(d['player']==d['player'][i])&(x[:,4]==x[i,4])&(x[:,2]==x[i,2])
        ix&=(abs(x[:,0]-x[i,0])<=log2(1.25))&(abs(lead-lead[i])<=20)
        ix&=((lead<45)==(lead[i]<45))
        for j in np.where(ix)[0]:
            distance=abs(lead[i]-lead[j])/20+abs(x[i,0]-x[j,0])/log2(1.25)
            candidates.append((d['take'][i]!=d['take'][j],distance,int(i),int(j)))
    pairs=[]
    used=set()
    for _,_,i,j in sorted(candidates):
        if i not in used and j not in used:
            pairs.append((i,j))
            used.update((i,j))
    def avg(rows,key):
        by=defaultdict(list)
        for i,j in pairs:
            by[d['site'][i]].append(float(rows[(i,j)[key]]))
        return float(np.mean([np.mean(v) for v in by.values()])) if by else None
    brief=(d['y']==1)|(d['y']==2)
    silence=(d['gap']>=45)&(d['gap']<=250)
    return dict(pairs=len(pairs),sites=len({d['site'][i] for i,j in pairs}),
       same_take=sum(int(d['take'][i]==d['take'][j]) for i,j in pairs),
       pressure=sum(int(lead[i]<45) for i,j in pairs),
       wait20_60=[avg(brief,k) for k in (0,1)],upper45_250=[avg(silence,k) for k in (0,1)])


def support(d):
    lead=d['x'][:,fit.c]
    # This is an empirical description. No training or authorization for a wait.
    out={}
    for lo,hi in [(0,15),(15,45),(45,90),(90,250)]:
        s=fit.subset(d,(lead>=lo)&(lead<hi))
        if not len(s['y']):
            continue
        actual=s['wait'][s['wait']>=0]
        gap=(s['gap']>=45)&(s['gap']<=250)
        out[str(lo)]=dict(n=len(s['y']),wait20_60=int(((s['y']==1)|(s['y']==2)).sum()),
                         missing=int((s['wait']<0).sum()),gap45_250=int(gap.sum()),
                         observed_wait_q25_median_q75=np.quantile(actual,[.25,.5,.75]).tolist(),
                         player_weighted_bins=(fit.mass(s)@np.eye(5)[s['y']]).tolist())
    return out


def main():
    d=fit.load()
    parts={'train':fit.subset(d,d['work']<4),'4':fit.subset(d,d['work']==4),'5':fit.subset(d,d['work']==5)}
    details={k:support(v) for k,v in parts.items()}
    matching={k:match(v) for k,v in parts.items() if k!='train'}
    write(HERE/'support.json',dict(by_lead=details,matching=matching))
    print(matching)
    for k,v in details.items():
        print(k,v['15'])


if __name__=='__main__':
    main()
