"""Choice of inflection. Shape names describe keys, with no claim of
historical attribution. Separate recorded motion from written examples."""
import math,json
from collections import Counter
from functools import lru_cache
from pathlib import Path
import numpy as np
from meter12 import soft

TYPES=('upper_lean','lower_lean','upper_bite','lower_bite','turn','inverse_turn',
       'upper_shake','lower_shake','shake_exit','double_neighbor','slide_up','slide_down',
       'rise','fall','return','escape','broken')
def run(path):
    a=b=1;prev=0
    for x,y in zip(path,path[1:]):
        d=y-x
        a=1 if abs(d)!=1 else a+1 if d==prev else 2
        prev=d;b=max(a,b)
    return b

@lru_cache(None)
def label(s):
    n=len(s);d=tuple(b-a for a,b in zip(s,s[1:]))
    if n<2 or any(v==0 for v in d):return 'broken'
    if n==2:return ('upper_lean' if s[0]>s[1] else 'lower_lean') if abs(d[0])==1 else 'broken'
    if abs(d[0])==1 and s[2]==s[0]:
        k=3
        while k<n and s[k]==s[k-2]:k+=1
        side='upper_' if (s[0]>0 if s[0] else s[1]>0) else 'lower_'
        if k>=4:return side+'shake' if k==n else 'shake_exit'
        if n==3:return side+'bite'
    if n>=4 and min(s)<0<max(s) and s[-1]==0 and all(abs(v)==1 for v in d):
        return 'turn' if (s[0] or s[1])>0 else 'inverse_turn'
    if any(abs(y)>1 for y in d):
        return 'escape' if abs(d[0])==1 and d[0]*d[1]<0 else 'broken'
    if abs(s[-1]-s[0])==n-1:
        return ('slide_up' if d[0]>0 else 'slide_down') if n==3 else 'rise' if d[0]>0 else 'fall'
    if run(s)>=4 or min(s)>=0 or max(s)<=0:return 'return'
    return 'double_neighbor'

def design(span,beat,accent,bass,move,prior):
    x=max(-1.8,min(1.8,math.log(span/.8)))
    return [1.,x,max(x,0.),min(1.,max(-1.,math.log(beat/.7))),float(accent),(bass-50)/12,
        move%12==5,abs(move)<=2,move>0,move<0,*(prior==k for k in TYPES),float(prior is None)]

def build():
    import feather13,trajectories,division12
    scores,takes,midi=trajectories.inputs()
    prev={};out=[]
    for row in feather13.examples():
        w,p,t,i,ids=row['source'];s=scores[w][i]
        step=tuple(row['steps']);a=label(step)
        if len(step)<2 or i+1>=len(scores[w]):continue
        prev_i,prior=prev.get((w,p,t),(-99,None))
        x=design(row['window'],row['beat'],s['accent'],s['b'],scores[w][i+1]['b']-s['b'],prior if 0<=i-prev_i<=4 else None)
        out.append((w,x,step,TYPES.index(a)))
        prev[w,p,t]=i,a
    X=np.asarray([o[1] for o in out],float)
    g=np.array([o[0] for o in out]);y=np.array([o[3] for o in out])
    def fit(idx,k):
        x=X[idx,:k];target=np.eye(len(TYPES))[y[idx]]
        z=np.zeros((k,len(TYPES)));z[0]=np.log(target.sum(0)+.75)
        pen=np.full_like(z,12.);pen[0]=0.
        for j in range(230):
            grad=x.T@(soft(x@z)-target)+pen*z
            grad[0]+=.75*(soft(z[0])*len(TYPES)-1)
            z-=grad*(.012 if j<110 else .006)
        return z
    cuts=[1,4,10,X.shape[1]]
    def score(train,test):
        return [float(-np.log(soft(X[test,:k]@fit(train,k))[np.arange(test.sum()),y[test]]).mean()) for k in cuts]
    cv=[score((g<=3)&(g!=i),g==i) for i in [1,2,3]]
    best=int(np.mean(cv,axis=0).argmin())
    B=fit(g<=3,cuts[best]);freq=Counter(step for w,_,step,_ in out if w<=3)
    written=Counter(tuple(step) for _,_,step,_,_ in division12.extract() if max(map(abs,step))<=3)
    def counts(x):
        c=Counter()
        for s,n in x.items():c[label(s)]+=n
        return [c[t] for t in TYPES]
    # Some useful compound figures never appear as intact performed chains.
    # Mark generated extensions and reflections as such.
    library={}
    for s in list(freq)+list(written):
        if len(s)<=9 and max(map(abs,s))<=3:library[s]=[freq[s],written[s]]
    for u in (-1,1):
        for s in [(u,0,-u,0),(0,u,0,-u,0),(0,u,2*u,u,0),(0,u,0,-u,-2*u,-u,0),
                  (0,u,0,-u,0,u,0),(0,u,0,u,0,-u,0),(u,0,u,0,-u,0),
                  (0,u,0,u,0,u,0,-u,0),(0,u,0,-u),(0,u,2*u),(u,0)]:
            library.setdefault(s,[0,0])
    doc=dict(matrix=B.tolist(),types=TYPES,library=[[s,*c]for s,c in sorted(library.items())],
         played=counts(freq),written=counts(written))
    Path('models/inflect13.json').write_text(json.dumps(doc,separators=(',',':')))
    report=dict(method='Disjoint ACoRD chains, 001-003. Predict pitch shape conditional on a gesture. A written pattern has no performed timing or preference label. Count source support separately. The resting option remains available before shape selection.',
        classes=TYPES,performed=counts(freq),written=counts(written),played_shapes=len(freq),written_shapes=len(written),
        columns=['intercept','duration and beat','plus meter, register and bass direction','plus recent gesture'],
        criterion='Mean leave-one-training-work-out negative log probability. Lower is better.',
        cv=cv,selected=best,tests={i:dict(count=int(sum(g==i)),loss=score(g<=3,g==i))for i in [4,5]})
    Path('results/inflect13.json').write_text(json.dumps(report,indent=1))
    print(report)

@lru_cache(None)
def model():
    d=json.load(open('models/inflect13.json'))
    assert tuple(d['types'])==TYPES
    d['matrix']=np.asarray(d['matrix'])
    d['examples']={tuple(path):(a,b)for path,a,b in d['library']}
    return d
def prior(span,beat,accent,bass,move,previous):
    d=model();b=d['matrix']
    p=soft(np.array(design(span,beat,accent,bass,move,previous)[:len(b)])@b)
    w=np.array(d['written'],float)+1.;w/=w.sum()
    # A written sequence has no identifying symbol for a lean or shake.
    return dict(zip(TYPES,(.69*p+.16*w+.15/len(TYPES)).tolist()))
@lru_cache(None)
def templates(aux):
    d=model()
    by={}
    for s,(a,b) in d['examples'].items():
        if (s[0] and not aux) or len(s)>9 or abs(s[-1])>2:continue
        fam=label(s)
        if fam=='broken' or run(s)>=4:continue
        if any(abs(x-y)>1 for x,y in zip(s,s[1:])):continue
        weight=.018+.038*math.log1p(a)+.009*math.log1p(b)
        by.setdefault(fam,[]).append((weight,s))
    return [dict(steps=s,weight=w,relation='inflection') for k,v in by.items()for w,s in sorted(v,reverse=True)[:4]]
if __name__=='__main__':build()
