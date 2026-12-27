"""Small three-outcome keyboard forecast, trained and tested by work."""
import sys,json,math,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from observations import D,CLASSES,WRITTEN,PRE,RECENT,METER,Counter,defaultdict,read,extract,digest,PINS
import numpy as np

# Implicit last logit is minus the sum of the other two. Penalize all three equally.
B=np.array([[1.,0.,-1.],[0.,1.,-1.]])
RIDGE=.01
W,P,H=len(WRITTEN),len(WRITTEN+PRE),len(WRITTEN+PRE+RECENT)

def weights(rows):
    tags=[(*v['tag'],v['site']) for v in rows]
    counts=Counter(tags)
    children=defaultdict(set)
    for t in counts:
        for k in range(4):children[t[:k]].add(t[k])
    w=np.array([1/(counts[t]*math.prod(len(children[t[:i]]) for i in range(4))) for t in tags])
    assert abs(sum(w)-1)<1.e-10
    return w

def softmax(z):
    z=z-z.max(1,keepdims=True)
    u=np.exp(z)
    return u/u.sum(1,keepdims=True)

def solve(x,y,w):
    """Exact Hessian and backtracking. Every arm uses the same stopping tolerance."""
    m=x.shape[1]
    r=np.full(m,RIDGE);r[0]=0
    a=np.zeros((2,m))
    ix=np.arange(len(y))
    def criterion(v):
        q=softmax(x@v.T@B)
        total=-w@np.log(q[ix,y])+.5*np.sum((v.T@B)**2*r[:,None])
        return total,q
    for step in range(35):
        loss,q=criterion(a)
        err=q.copy()
        err[ix,y]-=1
        g=B@(err.T@(w[:,None]*x))+B@B.T@(a*r)
        if np.max(np.abs(g))<1.e-8:return a.T@B
        avg=q@B.T
        def block(i,j):
            h=w*(q@(B[i]*B[j])-avg[:,i]*avg[:,j])
            return x.T@(h[:,None]*x)+np.diag(r*(B[i]@B[j]))
        cross=block(0,1)
        hess=np.block([[block(0,0),cross],[cross.T,block(1,1)]])
        delta=np.linalg.solve(hess,g.ravel()).reshape(a.shape)
        scale=1.
        while criterion(a-scale*delta)[0]>loss-1.e-4*scale*np.sum(delta*g):
            scale*=.5
            assert scale>1.e-12
        a-=scale*delta
    raise ValueError('Nonconverged')

def fit(x,y,sample):
    w=weights(sample)
    avg=w@x
    scale=np.maximum(.20,np.sqrt(w@((x-avg)**2)))
    beta=solve(np.column_stack((np.ones(len(y)),(x-avg)/scale)),y,w)
    return dict(mean=avg.tolist(),scale=scale.tolist(),beta=beta.tolist())

def predict(model,x):
    z=(x-model['mean'])/model['scale']
    return softmax(np.column_stack((np.ones(len(z)),z))@np.array(model['beta']))

def target(rows):
    return np.array([r['y']for r in rows])

def features(rows,arm,phase=None):
    size=dict(pool=0,written=W,visible=P,history=H,phase=H,shift=H,visible_phase=P,shuffle=H)[arm]
    x=np.asarray([r['x'][:size] for r in rows],float)
    if arm in ('phase','visible_phase','shift','shuffle'):
        if phase is None:phase=[r['wrong' if arm=='shift' else 'real']for r in rows]
        x=np.column_stack((x,phase))
    return x

def shuffle(rows,seed):
    """Shuffle phase by event within a take and an exact ordered duration pair."""
    rng=random.Random(seed)
    groups=defaultdict(dict)
    for i,r in enumerate(rows):
        groups[r['tag'],r['phases']].setdefault(r['site'],[]).append(i)
    out=np.array([r['real'] for r in rows])
    count=total=0
    for g in groups.values():
        entries=[rows[idx[0]]['real']for idx in g.values()]
        rng.shuffle(entries)
        for idx,phase in zip(g.values(),entries,strict=True):
            for i in idx:
                assert (rows[i]['tag'],rows[i]['site'])==(rows[idx[0]]['tag'],rows[idx[0]]['site'])
                out[i]=phase
            total+=1
            count+=phase!=rows[idx[0]]['real']
    return out,count/total

def rounded(x):
    return round(float(x),7)

def scores(rows,q,detail=False):
    w=weights(rows)
    y=target(rows)
    actual=np.eye(3)[y]
    assert np.isfinite(q).all() and np.max(abs(q.sum(1)-1))<1.e-10 and q.min()>0
    out=dict(n=len(rows),loss=rounded(-w@np.log(q[np.arange(len(y)),y])),
             brier=rounded(w@((q-actual)**2).sum(1)))
    if detail:
        out['observed']=list(map(rounded,w@actual))
        out['estimated']=list(map(rounded,w@q))
        out['reliability']={}
        for j,name in enumerate(CLASSES):
            stats=[]
            for ix in range(5):
                m=np.floor(q[:,j]*5)==ix
                if not m.any():continue
                v=w[m]/sum(w[m])
                stats.append(dict(bin=ix,n=int(m.sum()),mass=rounded(w[m].sum()),p=rounded(v@q[m,j]),actual=rounded(v@actual[m,j])))
            out['reliability'][name]=stats
    return out

def group(rows):
    return dict(keys=len(rows),joins=len({(*r['tag'],r['site'])for r in rows}),positions=len({(r['tag'][0],r['site'])for r in rows}),
                takes=len(set(r['tag']for r in rows)),players=len(set(r['tag'][1]for r in rows)),
                counts=[sum(r['y']==j for r in rows) for j in range(3)],
                early=sum(r['early']for r in rows),multiple=sum(r['multiple']for r in rows),tight=sum(r['tight']for r in rows),
                prior8=sum(r['history']==8 for r in rows))
def summarize(rows):
    onset=[r['offset']for r in rows if r['offset']is not None]
    by={}
    for key,flag in [('bar',(1,1)),('pulse',(0,1)),('between',(0,0))]:
        sub=[r for r in rows if r['real']==flag]
        if not sub:continue
        rate=weights(sub)@np.eye(3)[target(sub)]
        by[key]=dict(keys=len(sub),weighted=list(map(rounded,rate)))
    return dict(group(rows),phase=by,attack_ms=list(map(rounded,np.quantile(onset,[.1,.5,.9]))))

def train(rows,wide):
    training=[r for r in rows if r['tag'][0]<=3]
    tests={str(w):[r for r in rows if r['tag'][0]==w] for w in (4,5)}
    arms=['pool','written','visible','history','phase','shift','visible_phase'] if wide else ['visible','history','phase']
    models={}
    report={w:dict(forecast={},manual={},players={},novel={})for w in tests}
    for arm in arms:
        model=models[arm]=fit(features(training,arm),target(training),training)
        for w,hold in tests.items():
            pred=predict(model,features(hold,arm))
            rep=report[w]
            rep['forecast'][arm]=scores(hold,pred,wide and arm in ('written','visible','history','phase'))
            if not wide:continue
            m=[i for i,r in enumerate(hold)if r['manual']]
            if m:rep['manual'][arm]=scores([hold[i]for i in m],pred[m])
            for name in sorted(set(r['tag'][1]for r in hold)):
                idx=[i for i,r in enumerate(hold)if r['tag'][1]==name]
                rep['players'].setdefault(name,{})[arm]=scores([hold[i]for i in idx],pred[idx])
    if not wide:
        return {w:rep['forecast'] for w,rep in report.items()}
    for player in sorted(set(r['tag'][1]for r in rows)):
        train_ex=[r for r in training if r['tag'][1]!=player]
        for arm in ('written','visible','history','phase'):
            model=fit(features(train_ex,arm),target(train_ex),train_ex)
            for w,hold in tests.items():
                sub=[r for r in hold if r['tag'][1]==player]
                if not sub:continue
                pred=predict(model,features(sub,arm))
                report[w]['novel'].setdefault(player,{})[arm]=scores(sub,pred)
    for w,rep in report.items():
        rep['novel_mean']={arm:{k:rounded(np.mean([v[arm][k] for v in rep['novel'].values()]))for k in ('loss','brier')}
                         for arm in ('written','visible','history','phase')}
    controls=defaultdict(list)
    for seed in range(5901,5925):
        shuffled,frac=shuffle(training,seed)
        model=fit(features(training,'shuffle',shuffled),target(training),training)
        for w,hold in tests.items():
            perm,holdfrac=shuffle(hold,10000*int(w)+seed)
            pred=predict(model,features(hold,'shuffle',perm))
            controls[w].append(dict(scores(hold,pred),train_changed=frac,held_changed=holdfrac))
    for w,rep in report.items():
        rep['shuffled']={k:rounded(np.mean([v[k] for v in controls[w]]))for k in ('loss','brier','train_changed','held_changed')}
        rep['shuffled']['min_loss']=min(v['loss']for v in controls[w])
    # A training diagnostic for identifying saturation or large work gaps.
    sample_fit={a:scores(training,predict(m,features(training,a)))for a,m in models.items()}
    return report,models,sample_fit

def gates(report,short,long):
    result={}
    for arm,rival in [('visible','written'),('history','visible'),('phase','history')]:
        f={}
        for w,r in report.items():
            a=r['forecast'][arm]
            b=r['forecast'][rival]
            wins=sum(v[arm]['loss']<v[rival]['loss']for v in r['players'].values())
            c=dict(loss=a['loss']<b['loss'],brier=a['brier']<=b['brier'],majority=wins*2>len(r['players']),
                   novel=r['novel_mean'][arm]['loss']<r['novel_mean'][rival]['loss'])
            if arm=='phase':
                c.update(shift=a['loss']<r['forecast']['shift']['loss'],shuffled=a['loss']<r['shuffled']['loss'],
                         short=short[w][arm]['loss']<short[w][rival]['loss'],long=long[w][arm]['loss']<long[w][rival]['loss'])
            f[w]=dict(pass_all=all(c.values()),checks=c,wins=wins,players=len(r['players']))
        result[arm]=dict(pass_all=all(m['pass_all']for m in f.values()),works=f)
    return result

def main():
    parts=read()
    rows,totals=extract(parts,160000)
    report,models,train_fit=train(rows,True)
    sensitivity={}
    for horizon in (120,220):
        keep,_=extract(parts,1000*horizon)
        sensitivity[str(horizon)]=train(keep,False)
    verdict=gates(report,sensitivity['120'],sensitivity['220'])
    summary=dict(input_sha256=PINS,code_sha256={p.name:digest(p)for p in sorted(D.glob('*.py'))},
        labels=CLASSES,screen=totals,overall=group(rows),
        works={str(w):summarize([r for r in rows if r['tag'][0]==w])for w in range(1,6)},
        training=train_fit,held=report,sensitivity=sensitivity,gates=verdict)
    for arm,pass_info in verdict.items():
        if not pass_info['pass_all']:continue
        fields=list(WRITTEN+PRE+(RECENT if arm!='visible' else ())+(METER if arm=='phase' else ()))
        path=D/(arm+'59.json')
        path.write_text(json.dumps(dict(fields=fields,classes=CLASSES,arm=arm,**models[arm]),indent=1,allow_nan=False)+'\n')
        # Round trip over every measured opportunity.
        saved=json.loads(path.read_text())
        assert np.array_equal(predict(saved,features(rows,arm)),predict(models[arm],features(rows,arm)))
    (D/'results.json').write_text(json.dumps(summary,indent=1,allow_nan=False)+'\n')
    print(summary['overall'])
    for w,r in report.items():
        print(w,{k:(v['loss'],v['brier']) for k,v in r['forecast'].items()})
        print('wrong',r['shuffled'],'excluded',r['novel_mean'])
    print(verdict)
if __name__=='__main__':main()
