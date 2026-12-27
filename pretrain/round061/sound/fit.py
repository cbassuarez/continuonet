"""Two targets for the middle strike and the total spread. Each player has one vote."""
from pathlib import Path
from collections import Counter, defaultdict
import json,sys,math,hashlib
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from extract import D,OUT,manifest
PARTS=['fit','magna','archive']

def read():
    book=manifest()
    assert book==json.loads((D/'sources.json').read_bytes())
    examples=[];totals={};samples={}
    for part in PARTS:
        counts=Counter();pairs=Counter()
        for k,m in book.items():
            if m['part']!=part or m['duplicate']:continue
            a=json.loads((OUT/(k+'.json')).read_bytes())
            counts['catalog']+=1
            if a.get('excluded'):
                counts['excluded']+=1;continue
            counts.update(a['counts']);pairs.update(a['pairs'])
            if a['rows']:counts['retained']+=1
            for row in a['rows']:examples.append((part,k,m['player'],row))
            if a['isolatedExamples'] or a['reverseExamples']:
                samples[k]=dict(isolated=a['isolatedExamples'],opposite=a['reverseExamples'])
        totals[part]=dict(counts=counts,pairs=pairs)
    return examples,totals,samples

def weights(rows):
    takes=Counter(k for part,k,player,e in rows)
    musicians=defaultdict(set)
    for part,k,player,e in rows:musicians[player].add(k)
    return np.array([1./(len(musicians)*len(musicians[player])*takes[k])for part,k,player,e in rows])

def stats(rows):
    return dict(n=len(rows),musicians=len(set(r[2]for r in rows)),recordings=len(set(r[1]for r in rows)))
def take(rows,part,when=lambda e:True):
    return [r for r in rows if r[0]==part and when(r[-1])]
def features(r):
    up,a,b,prior=r[:4]
    return [1.,(a-4)/3,(b-4)/3,2*up-1,math.log(max(.035,min(prior or .13,.5))/.13),int(prior is None)]
def arrays(rows):
    x=np.asarray([features(r) for *_,r in rows])
    y=np.asarray([[math.log(r[j]/150) if j%2==0 else r[j]-.5 for j in (8,9,10,11)]for *_,r in rows])
    return x,y,weights(rows)
def losses(model,rows):
    if not rows:return None
    x,y,w=arrays(rows)
    p=x@np.asarray(model)
    err=y-np.tile(p,2)
    return ((err**2).T@w).round(9).tolist()
def fit(rows):
    train=take(rows,'fit')
    x,y,w=arrays(train)
    models={}
    groups={'mean':[0],'steps':[0,1,2],'direction':[0,1,2,3],'past':[0,1,2,4,5]}
    for name,keep in groups.items():
        xx=x[:,keep]
        reg=np.eye(len(keep))*.02;reg[0,0]=0
        b=np.zeros((6,2))
        b[keep]=np.linalg.solve((xx.T*w)@xx+reg,(xx.T*w)@y[:,:2])
        scale=np.max(abs(b),axis=0)/127
        q=np.rint(b/scale).astype(int)
        result=dict(float=b.tolist(),scale=scale.tolist(),byte=q.tolist())
        for arm,coef in [('full',b),('int8',q*scale)]:
            result[arm]={part:losses(coef,take(rows,part)) for part in PARTS}
        for arm,field in [('isolated',4),('strict',5),('clear',6),('up',0)]:
            result[arm]={part:losses(q*scale,take(rows,part,lambda r:r[field])) for part in PARTS}
        result['down']={part:losses(q*scale,take(rows,part,lambda r:not r[0])) for part in PARTS}
        result['byPlayer']={a:losses(q*scale,[r for r in rows if r[2]==a]) for a in sorted(set(r[2]for r in rows))}
        models[name]=result
    decisions={}
    rivals={'steps':'mean','direction':'steps','past':'steps'}
    for j,name in enumerate(['width','fraction']):
        decisions[name]={}
        for f,rival in rivals.items():
            decisions[name][f]=all(len(take(rows,k))>=10 and models[f][arm][k][q]<models[v][arm][k][q]
                for k in PARTS[1:]for arm in ('full','int8')for q in (j,j+2) for v in (rival,'mean'))
    return models,decisions
def as_gaps(x,method):
    i=8+2*method
    return np.array([[r[i]*r[i+1],r[i]*(1-r[i+1])] for *_,r in x])
def table(rows):
    if not rows:return []
    # Split exact probability mass, including observations spanning two cells.
    w=weights(rows);a=as_gaps(rows,0)
    total=a.sum(1)
    def cuts(v,weight):
        o=np.argsort(v,kind='stable')
        y=weight[o].cumsum()
        for lo,hi in zip(np.arange(4),np.arange(1,5)):
            u=np.zeros(len(weight))
            u[o]=np.maximum(0,np.minimum(y,hi*y[-1]/4)-np.maximum(y-weight[o],lo*y[-1]/4))
            yield u
    return [(u@a/sum(u)).round(4).tolist() for sub in cuts(total,w)for u in cuts(a[:,0]/total,sub)]
def uniform(up):
    z=62.5+((82 if up else 69)-62.5)*(np.arange(8)+.5)/8
    return [[a,b]for a in z for b in z]
def score(bank,rows):
    if not rows or not bank:return None
    p=np.array(bank)
    diversity=np.linalg.norm(p[:,None,:]-p[None,:,:],axis=-1).mean()/2
    w=weights(rows)
    def value(q):
        y=as_gaps(rows,q)
        return round(float(np.linalg.norm(y[:,None,:]-p[None,:,:],axis=-1).mean(1)@w-diversity),5)
    return [value(0),value(1)]
def playable(r):
    return r[8]*min(r[9],1-r[9])>=62.4998
def motor(rows):
    separated=[r for r in rows if r[-1][4] and playable(r[-1])]
    dist={'both':table(take(separated,'fit'))}
    scores={}
    enough=True;pooled=True;special=True
    for u,name in enumerate(('down','up')):
        dist[name]=table(take(separated,'fit',lambda r:r[0]==u))
        banks=dict(old=uniform(u),both=dist['both'],directed=dist[name])
        scores[name]={}
        for k in PARTS:
            x=take(separated,k,lambda r:r[0]==u)
            summary=stats(x)
            for cond,subset in [('all',x),('strict',[r for r in x if r[-1][5]]),
                 ('joined',take(rows,k,lambda r:r[0]==u and not r[4] and playable(r)))]:
                summary[cond]=dict(n=len(subset),**{label:score(v,subset) for label,v in banks.items()})
            scores[name][k]=summary
            test=summary['all']
            enough&=summary['n']>=10 and summary['musicians']>=3
            if k!='fit':
                def win(a,b):
                    return bool(test[a] and test[b] and all(i<j for i,j in zip(test[a],test[b])))
                pooled&=win('both','old')
                special&=win('directed','both') and win('directed','old')
    return dict(scores=scores,support=enough,better=pooled,distinct=special,
                     use=('directed' if special else 'both' if pooled else None)if enough else None,centers=dist)
def main():
    rows,totals,samples=read()
    models,decisions=fit(rows)
    distribution=motor(rows)
    for k in PARTS:
        totals[k]['exactReversed']=sum(n for name,n in totals[k]['pairs'].items()if name.startswith('same/opposite/'))
        print(k,totals[k]['counts'],totals[k]['exactReversed'])
    result=dict(totals=totals,models=models,decisions=decisions,motor=distribution,examples=samples)
    print('targets',decisions,'spacing',distribution['use'])
    for name,g in distribution['scores'].items():
        for k,v in g.items():print(name,k,v['musicians'],v['all'])
    for name,v in models.items():print(name,v['int8'])
    (D/'fit.json').write_text(json.dumps(result,indent=1,ensure_ascii=False)+'\n')
if __name__=='__main__':main()
