"""Estimate conditional spread probability. No timing, selection or contact alterations."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from samples import (D,digest,examples,PINS,old_predictions,entry60,learn,touch25,Counter,defaultdict,json)
import numpy as np
ARMS=('clock','score','triple','dyad','no_carry','both','recent')
OLD=('R025clock','R025recent','R025lag16','R025full')
WEIGHTS=('pool',)+ARMS+OLD

def targets(rows):return np.array([r['y']for r in rows])
def design(rows,k):
    return np.array([entry60.features(*r['args'],r['history'],k)for r in rows],float)
def train(rows,k,y=None):
    X=design(rows,k)
    w=learn.weights(rows)
    if y is None:y=targets(rows)
    mu=w@X
    sd=np.maximum(.2,np.sqrt(w@((X-mu)**2)))
    x=np.column_stack((np.ones(len(rows)),(X-mu)/sd))
    b=np.zeros(x.shape[1])
    reg=np.full(len(b),.01)
    reg[0]=0.
    def objective(a):
        z=x@a
        return w@(np.logaddexp(0,z)-y*z)+.5*reg@(a*a)
    for step in range(40):
        p=1/(1+np.exp(-(x@b)))
        g=x.T@(w*(p-y))+reg*b
        if max(abs(g))<1.e-9:break
        H=x.T@((w*p*(1-p))[:,None]*x)+np.diag(reg)
        dz=np.linalg.solve(H,g)
        t=1.
        while objective(b-t*dz)>objective(b)-1e-4*t*(g@dz):
            t/=2.
            assert t>1e-10
        b-=t*dz
    assert max(abs(g))<1.e-9
    unscaled=b[1:]/sd
    return dict(arm=k,version=60,bias=float(b[0]-mu@unscaled),coef=unscaled.tolist())

def probability(r,model,h=None):
    return entry60.probability(model,entry60.features(*r['args'],r['history']if h is None else h,model['arm']))

def evaluate(rows,observations,forecasts=None):
    y=targets(rows)
    w=learn.weights(rows)
    p=np.array(observations,float)
    assert len(p)==len(rows)and p.min()>0 and p.max()<1
    loss=-(np.log(p)*y+np.log1p(-p)*(1-y))
    ece=sum(abs(w@((np.floor(p*5)==k)*(p-y)))for k in range(5))
    return {k:round(float(v),7)for k,v in dict(loss=w@loss,brier=w@((p-y)**2),mean=w@p,ece=ece).items()}

def context(train_rows,test_rows,model25):
    avg=float(learn.weights(train_rows)@targets(train_rows))
    models={k:train(train_rows,k)for k in ARMS}
    scores=[]
    for r in test_rows:
        vals=dict(pool=avg,**old_predictions(r,model25))
        vals.update({k:probability(r,model) for k,model in models.items()})
        scores.append(vals)
    return models,scores

def describe(rows,key='pred',fields=None):
    if not rows:return {'n':0}
    if fields is None:fields=WEIGHTS
    d=dict(n=len(rows),rises=sum(z['y']for z in rows),positions=len({(z['tag'][0],z['i'])for z in rows}),
        players=len({r['tag'][1]for r in rows}),takes=len({r['tag'] for r in rows}),
        rate=round(float(learn.weights(rows)@targets(rows)),7))
    d['scores']={k:evaluate(rows,[z[key][k]for z in rows])for k in fields}
    return d

def controls(rows,histories,models,players,shuffle_models):
    # Incoming history only. Donors use their own contiguous prefix at the same written position.
    for r in rows:
        w,m,k=r['tag']
        r['donor']={}
        reverse=tuple(reversed(r['history']))
        for arm in ('both','recent'):
            law=models[arm]
            def from_tag(tag):
                return probability(r,law,histories[tag].get(r['i'],()))
            r['donor'][arm]=dict(
                take=[from_tag((w,m,1+(k-1+d)%5))for d in range(1,5)],
                performer=[from_tag((w,u,k))for u in players if u!=m],
                reverse=[probability(r,law,reverse)],
                off=[probability(r,law,())])
        assert abs(r['donor']['both']['reverse'][0]-r['pred']['both'])<1.e-12
        r['donor']['both']['shuffle']=[probability(r,m) for m in shuffle_models]
    result={}
    for arm in ('both','recent'):
        d=result[arm]={}
        for k,c in rows[0]['donor'][arm].items():
            parts=[evaluate(rows,[r['donor'][arm][k][j]for r in rows])for j in range(len(c))]
            d[k]={key:round(float(np.mean([x[key]for x in parts])),7)for key in ('loss','brier','mean')}
            d[k]['min_loss']=min(t['loss']for t in parts)
    return result

def grouped(rows,key):
    return {label:describe(sub,key)for label,sub in (
      ('all',rows),('long',[r for r in rows if r['long']]),
      ('low_long',[r for r in rows if r['low']and r['long']]),('R054',[r for r in rows if r['eligible']]),
      ('dyad',[r for r in rows if r['dyad']]),('start',[r for r in rows if r['start']]),
      ('manual',[r for r in rows if r['manual']]))}

def compare(arm,rival,part):
    r=part['all']['scores']
    return r[arm]['loss']<r[rival]['loss']

def main():
    rows,histories=examples()
    train_rows=[r for r in rows if r['tag'][0]<=3 and r['binary']]
    tests=[r for r in rows if r['tag'][0]>3]
    old=[r for r in learn.read()[0] if r['work']<=3]
    assert len(train_rows)==1139 and len(old)==3435
    players=sorted({r['tag'][1] for r in tests})
    models,baseline=context(train_rows,train_rows+tests,touch25.fitted())
    for r,score in zip(train_rows+tests,baseline,strict=True):r['pred']=score
    for player in players:
        subset=[r for r in tests if r['tag'][1]==player]
        oldfit=learn.fit([r for r in old if r['tag'][1]!=player])
        newfit,ex=context([r for r in train_rows if r['tag'][1]!=player],subset,oldfit)
        for r,s in zip(subset,ex,strict=True):r['out']=s
    groups=defaultdict(list)
    for i,r in enumerate(train_rows):groups[r['tag']].append(i)
    shuffle_models=[]
    for seed in range(6001,6025):
        rng=np.random.default_rng(seed)
        y=targets(train_rows)
        for g in groups.values():y[g]=y[rng.permutation(g)]
        shuffle_models.append(train(train_rows,'both',y))
    report=dict(inputs=PINS,code={p.name:digest(p)for p in sorted(D.glob('*.py'))},
        training=describe(train_rows),held={},gates={})
    metrics=('score','triple','both','recent','R025recent','R025lag16','R025full')
    for work,expected in [(4,318),(5,377)]:
        pool=[r for r in tests if r['tag'][0]==work]
        test=[r for r in pool if r['binary']]
        assert len(test)==expected
        sub=grouped(test,'pred')
        reported=report['held'][work]=dict(primary=sub,excluded=grouped(test,'out'),
            wider=describe(pool),donor=controls(test,histories,models,players,shuffle_models))
        profiles=reported['players']={}
        for player in players:
            a=[r for r in test if r['tag'][1]==player]
            profiles[player]=describe(a,fields=metrics)
        all_scores=sub['all']['scores']
        losses=lambda k:all_scores[k]['loss']
        stronger=lambda k:losses('both')<losses(k)
        score=all_scores['score'];main=all_scores['both']
        g=dict(loss=stronger('score'),brier=main['brier']<=score['brier'],recent=stronger('R025recent'),
               lag16=stronger('R025lag16'),excluded=compare('both','score',reported['excluded']),
               long=sub['long']['scores']['both']['loss']<sub['long']['scores']['score']['loss'])
        report['gates'][work]=dict(criteria=g,passed=all(g.values()),
           dyad=stronger('triple') and compare('both','triple',reported['excluded']),
           dyad_only=stronger('triple') and losses('no_carry')<losses('triple') and compare('no_carry','triple',reported['excluded']),
           order=all(losses('recent')<reported['donor']['recent'][k]['loss']for k in ('take','reverse')),
           wins={k:sum(s['scores']['both']['loss']<s['scores'][k]['loss']for s in profiles.values())for k in metrics if k!='both'})
        print(work,'primary',{k:s['loss']for k,s in all_scores.items()})
        print(work,'excluded',{k:s['loss']for k,s in reported['excluded']['all']['scores'].items()})
        print(work,'long',{k:s['loss']for k,s in sub['long']['scores'].items()})
        print(work,'gates',report['gates'][work])
    report['candidate']=all(g['passed'] for g in report['gates'].values())
    if report['candidate']:
        out=D/'entry60.json'
        model=dict(models['both'],source='ACoRD, Štefunko et al., 2025, CC BY-NC-SA 4.0, see README.md.')
        out.write_text(json.dumps(model,indent=1,allow_nan=False)+'\n')
        for r in train_rows+tests:assert abs(entry60.predict(*r['args'],r['history'])-r['pred']['both'])<1.e-13
    (D/'results.json').write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')

if __name__=='__main__':main()
