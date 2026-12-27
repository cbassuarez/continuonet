"""Fit on anonymous upper pulse outcomes. No event stream is written to disk."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from windows101 import *
import learn98 as learn
from learn98 import law
from quality98 import report
from train98 import params
from codec99 import store,unpack,rounded

R=D.parent/'round098'
Q=D.parent/'round099'
TRAIN=(1,2,3)
ARMS=('bass','history','bias','readout','full','scratch')
RATE=dict(bass=.025,history=.025,bias=.012,readout=.012,full=.003,scratch=.012)
PASSES=(8,24,48)
def prior():
    selected=load(R/'selection.json')
    key=selected['decisions']['selected']
    assert selected['decisions']['adapted']==False and key=='9801-long'
    assert load(R/'lock.json')['choice']==digest(R/'selection.json')
    return params(key,selected['fits'][key])
def predict(p,d,reset=None):
    return law.probabilities(learn.forward(p,d,reset)[0])
def simple(d):
    freq=d.y.T@(weights(d)*len(d.x))
    return np.r_[(freq[:11]+.5)/(len(d.x)+.5*11),(freq[11:]+.5)/(len(d.x)+1)]
def meanval(d,p):
    return report(d,p)['macro']
def iterate(arm,train,grad8=False):
    p=learn.initial(arm,10101)if arm in ('bass','history')else (
        learn.initial('long',10101)if arm=='scratch'else prior())
    use=dict(bias=['c'],readout=['D','V','c']).get(arm,tuple(p))
    zero=lambda:{k:np.zeros_like(x)for k,x in p.items()}
    m,v=zero(),zero()
    w=weights(train)
    for step in range(1,max(PASSES)+1):
        loss,g=learn.loss_grad(p,train,w)
        for k in p:
            if k not in use:g[k]=np.zeros_like(p[k])
            elif grad8:g[k]=rounded(g[k],8)
        norm=learn.adam(p,g,m,v,step,RATE[arm])
        assert np.isfinite(loss+norm)
        if step in PASSES:
            yield step,{k:x.copy()for k,x in p.items()},round(float(loss),7)
def label(arm,n):return f'{arm}-{n}'
def validate(raw):
    reference=load(D/'sample.json')
    assert reference['protocol']==digest(D/'PLAN.md') and reference['code']==digest(D/'windows101.py')
    full=Examples(streams(raw,TRAIN))
    dev=Examples(streams(raw,[4]))
    assert describe(full)==reference['groups']['fit']and describe(dev)==reference['groups']['dev']
    return full,dev
def fit(raw):
    full,dev=validate(raw)
    # Fix a player before fitting. Use the same works in the player check.
    smaller=Examples(streams(raw,TRAIN,players=range(6)))
    held=Examples(streams(raw,TRAIN,players=[6]))
    assert not set(smaller.group)&set(held.group)
    assert not set(full.group)&set(dev.group)
    report0={}
    for kind,d in [('fit',full),('dev',dev),('player',held)]:
        train=smaller if kind=='player'else full
        for model,r in [('uniform',np.r_[np.full(11,1/11),np.full(5,.5)]),
                        ('empirical',simple(train)),('frozen',predict(prior(),d))]:
            report0.setdefault(model,{})[kind]=meanval(d,np.broadcast_to(r,d.y.shape))
    for arm in ARMS:
        for n,p,loss in iterate(arm,full):
            key=label(arm,n)
            report0[key]=dict(fit=meanval(full,predict(p,full)),dev=meanval(dev,predict(p,dev)),
                objective=loss,parameters=sum(x.size for x in p.values()))
        for n,p,loss in iterate(arm,smaller):
            report0[label(arm,n)]['player']=meanval(held,predict(p,held))
        print(arm,[(n,report0[label(arm,n)]['dev']['loss'],report0[label(arm,n)]['player']['loss'])for n in PASSES],flush=True)
    frozen=report0['frozen']
    eligible=[k for k,r in report0.items()if 'parameters'in r and r['player']['loss']<frozen['player']['loss']]
    eligible.append('frozen')
    lo=min(report0[k]['dev']['loss']for k in eligible)
    short=[k for k in eligible if report0[k]['dev']['loss']<=lo+.01]
    order=['bass','history','frozen','bias','readout','full','scratch']
    def choice(k):
        arm,_,count=k.partition('-')
        return order.index(arm),int(count or 0)
    winner=min(short,key=choice)
    return dict(code=digest(Path(__file__)),sample=digest(D/'sample.json'),prior=digest(R/'lock.json'),
         support=dict(fit=full.info(),dev=dev.info(),smaller=smaller.info(),player=held.info()),
         models=report0,within=short,winner=winner)
def find(label,d,grad8=False):
    if label=='frozen':return prior()
    arm,_,count=label.partition('-')
    return next(p for step,p,_ in iterate(arm,d,grad8)if step==int(count))
if __name__=='__main__':
    raw,_=corpus()
    result=fit(raw)
    print(result['winner'])
    export(D/'fit.json',result)
