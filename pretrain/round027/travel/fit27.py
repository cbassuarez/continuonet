"""One bounded transfer test for the information available 75 ms before a bass."""
from collections import Counter,defaultdict
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from observe import *
import breath27 as net
sys.path.insert(0,str(ROOT/'pretrain/round022/movement'))
import extract22
from r022.movement import movement22 as move


def data():
    assert move.FEATURES==extract22.m.FEATURES
    scores,events,takes,bass,align=extract22.inputs(extract22.ARCHIVE)
    assert len(takes)==175
    rows=[]
    exclusions=Counter()
    for key,raw in sorted(takes.items()):
        w,player,take=key
        links=bass[key] if key in bass else align(events[w],raw)
        linked=defaultdict(list)
        for i,j in links:
            linked[i].append(j)
        marked={j for i,j in links}
        notes=[(m,round(a*1e6),round((a+d)*1e6)) for m,a,d in raw]
        counts=Counter((m,a) for m,a,b in notes if b>a)
        contacts=[z for j,z in enumerate(notes) if j not in marked and z[2]>z[1]]
        score=[]
        anchors=[]
        for s in scores[w]:
            ix=s['id']
            at=None
            if len(linked[ix])==1:
                m,a,b=notes[linked[ix][0]]
                if m==s['b'] and counts[m,a]==1 and b>a:
                    at=a
            score.append(dict(b=s['b'],d=s['d'],accent=s['accent'],pcs=s['parts'][0]['tones'],connected=s['do'] is not None))
            anchors.append(at)
        for i,x,old,actual,why in move.sequence(score,anchors,contacts):
            if actual is None:
                exclusions[why]+=1
                continue
            v=net.inputs(x,anchors[i-1],anchors[i],score[i-1]['b'],score[i]['pcs'],contacts)
            if v is None:
                exclusions['no_busy_hand']+=1
                continue
            rows.append(dict(x=v,y=actual['gap_ms']>=45,work=w,player=player,take=take,
                             near=actual['choice']=='near',aligned=key in bass))
    assert len(rows)+exclusions['no_busy_hand']==12523
    return {k:np.asarray([r[k] for r in rows]) for k in rows[0]},exclusions


def select(d,mask):
    return {k:v[mask] for k,v in d.items()}


def weight(d):
    w=np.zeros(len(d['x']))
    for p in np.unique(d['player']):
        ids=d['player']==p
        for work in np.unique(d['work'][ids]):
            group=ids&(d['work']==work)
            for t in np.unique(d['take'][group]):
                mask=group&(d['take']==t)
                w[mask]=1/mask.sum()/len(np.unique(d['take'][group]))/len(np.unique(d['work'][ids]))
    return w/w.sum()


def fit(d,size):
    w=weight(d)
    x=d['x'][:,:size]
    mu=w@x
    sd=np.sqrt(w@((x-mu)**2))
    sd[sd<1.e-7]=1
    z=np.c_[np.ones(len(x)),np.clip((x-mu)/sd,-4,4)]
    theta=np.zeros(size+1)
    penalty=np.eye(size+1)*.005
    penalty[0,0]=0
    for _ in range(30):
        p=1/(1+np.exp(-z@theta))
        grad=z.T@(w*(p-d['y']))+penalty@theta
        hess=z.T@((w*p*(1-p))[:,None]*z)+penalty
        theta-=np.linalg.solve(hess,grad)
        if np.max(abs(grad))<1.e-10:
            break
    return dict(bias=float(theta[0]),w=theta[1:].tolist(),mu=mu.tolist(),sd=sd.tolist())


def predict(d,model):
    return np.asarray([net.probability(model,row) for row in d['x']])


def metrics(d,p):
    w=weight(d)
    err=p-d['y']
    return dict(loss=float(-w@np.log(np.where(d['y'],p,1-p))),
                brier=float(w@(err**2)),mean=float(w@p),observed=float(w@d['y']),n=len(p))


def contrast(d,baseline,p):
    out={}
    for label,mask in [('all',np.ones(len(p),bool)),('near',d['near']),('annotated',d['aligned']),
                       ('accent',d['x'][:,8].astype(bool))]:
        v=select(d,mask)
        out[label]=[metrics(v,baseline[mask]),metrics(v,p[mask])]
    out['delta']={}
    for player in np.unique(d['player']):
        mask=d['player']==player
        v=select(d,mask)
        out['delta'][str(player)]=metrics(v,p[mask])['loss']-metrics(v,baseline[mask])['loss']
    out['wins']=sum(y<0 for y in out['delta'].values())
    return out


def main():
    check()
    d,skipped=data()
    train=select(d,d['work']<4)
    models={k:fit(train,n) for k,n in net.NAMES.items()}
    models['pooled']=fit(train,0)
    save(HERE/'weights.json',models)
    models=net.weights()
    report=dict(archive=extract22.EXPECTED,code=digest(HERE/'fit27.py'),engine=digest(HERE/'breath27.py'),
                weights=digest(HERE/'weights.json'),excluded=skipped,training=metrics(train,predict(train,models['occupied'])))
    rng=np.random.default_rng(272705)
    for work in (4,5):
        v=select(d,d['work']==work)
        pred={k:predict(v,m) for k,m in models.items()}
        player=v['player']
        unseen={k:np.zeros(len(player)) for k in ('occupied','recent')}
        shuffled=dict(v,x=v['x'].copy())
        for name in np.unique(player):
            mask=player==name
            learn=select(train,train['player']!=name)
            for k in unseen:
                unseen[k][mask]=predict(select(v,mask),fit(learn,net.NAMES[k]))
            for t in np.unique(v['take'][mask]):
                ids=np.flatnonzero(mask&(v['take']==t))
                shuffled['x'][ids,net.RECENT:]=v['x'][rng.permutation(ids),net.RECENT:]
        pred['shuffled']=predict(shuffled,models['occupied'])
        summary={k:metrics(v,p) for k,p in pred.items()}
        result=contrast(v,pred['recent'],pred['occupied'])
        a,b=result['all']
        supported=(b['loss']<a['loss'] and b['brier']<a['brier'] and result['wins']>=4 and
                   result['near'][1]['loss']<result['near'][0]['loss'] and summary['shuffled']['loss']>b['loss'])
        report[str(work)]=dict(arms=summary,result=result,held_player=contrast(v,unseen['recent'],unseen['occupied']),
                                supported=supported)
        print(work,supported,result['wins'],report[str(work)]['held_player']['wins'],summary)
    save(HERE/'transfer.json',report)

if __name__=='__main__':
    main()
