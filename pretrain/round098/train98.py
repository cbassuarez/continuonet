"""Meter, bass, history and gated rivals. Do not open the transfer panel here."""
from pathlib import Path
import sys,json
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from learn98 import optimize,forward,WIDTH,HIDDEN,law
from quality98 import empirical,evaluate
from matrix98 import examples
from editions98 import digest,load,L
TRAIN='fit';DEV=('work','composer')
def pins():
    return {f:digest(D/f)for f in ('train98.py','law98.py','learn98.py','matrix98.py','quality98.py',
            'check98.py','gradients.json','FIT.md','fit.json','work.json','composer.json')}
def dump(p,r):p.write_text(json.dumps(r,indent=1,allow_nan=False)+'\n')
def tag(seed,name,adapt=None):
    return str(seed)+'-'+name+('-'+adapt if adapt else'')
def path(i):return L/(i+'.npz')
def params(i,info):
    z=path(i)
    assert digest(z)==info['weights']
    return dict(np.load(z,allow_pickle=False))
def predict(named,p,data,reset=None):
    return {k:evaluate(d,law.probabilities(forward(p,d,reset)[0]))for k,d in data.items()}
def losses(r,kind='all',key='loss'):
    return np.array([r[a][kind]['macro'][key] for a in DEV])
def experiment(data,name,seed=9801,arm=None,start=None):
    cut=arm if arm not in ('continues',None)else None
    p,curve,seconds=optimize(data[TRAIN],name,seed,start=start,steps=16 if start is not None else 80,
                            adapt=cut)
    e=tag(seed,name,arm)
    file=path(e)
    np.savez_compressed(file,**p)
    info=dict(name=name,seed=seed,arm=arm,parameters=sum(x.size for x in p.values()),
              curve=curve,weights=digest(file),scores=predict(e,p,data))
    print(e,seconds,losses(info['scores']),losses(info['scores'],'steady'),flush=True)
    return e,info
def better(a,b):return bool(np.all(a<b))
def run():
    for result in ('full','truncated','packed'):
        assert max(load(D/'gradients.json')[result]['maxAbs'].values())<2.e-8
    data={k:examples(k)for k in (TRAIN,*DEV)}
    groups=[set(d.group)for d in data.values()]
    assert all(not g&f for j,g in enumerate(groups)for f in groups[:j])
    ctl={m:{k:examples(k,m)for k in DEV}for m in ('shuffle','displace')}
    estimates=empirical(data[TRAIN])
    default={k:evaluate(x,np.broadcast_to(estimates,x.y.shape))for k,x in data.items()}
    print('empirical',losses(default),losses(default,'steady'),flush=True)
    fits={};baseline={}
    def fit(*a,**kw):
        e,r=experiment(data,*a,**kw);fits[e]=r
        return e
    def raw(k):return fits[k]['scores']
    def score(k):return losses(raw(k))
    def avg(k):return score(k).mean()
    def grab(k):return params(k,fits[k])
    def controls(k):
        p=grab(k)
        z={m:predict(k,p,x)for m,x in ctl.items()}
        if 'U'in p:z['reset']=predict(k,p,data,'zero')
        fits[k]['controls']=z
        return z
    for name in WIDTH:baseline[name]=fit(name)
    aff=[baseline[k]for k in WIDTH if k not in HIDDEN]
    rec=[baseline[k]for k in HIDDEN]
    best=min(aff,key=avg)
    rr=min(rec,key=avg)
    extra=fit(fits[rr]['name'],seed=9821)
    result={k:controls(k)for k in (baseline['last'],baseline['history'],*rec,extra)}
    evidence={}
    eligible=[]
    for k in aff:
        if k in result:
            evidence[k]=better(score(k),score(baseline['bass']))and better(score(k),losses(result[k]['shuffle']))
            if not evidence[k]:continue
        eligible.append(k)
    for k in rec:
        second=extra if fits[k]['name']==fits[extra]['name']else None
        evidence[k]=bool(second and better(score(k),score(best))and avg(best)-avg(k)>=.01 and
             better(score(k),losses(result[k]['reset']))and better(score(second),losses(result[second]['reset']))and
             better(score(k),losses(result[k]['shuffle']))and better(score(k),score(baseline['bass'])))
        if evidence[k]:eligible.append(k)
    threshold=min(avg(k)for k in eligible)+.01
    candidate=min([k for k in eligible if avg(k)<=threshold],key=lambda k:fits[k]['parameters'])
    selected=candidate
    if avg(candidate)>=losses(default).mean():selected=None
    decisions=dict(bestAffine=best,bestRecurrent=rr,approval=evidence,selectedBeforeAdapt=selected)
    if selected:
        name=fits[selected]['name']
        ordinary=fit(name,arm='continues',start=grab(selected))
        tuned=fit(name,arm='favor',start=grab(selected))
        single=fit(name,arm='steady')
        def s(k):return losses(raw(k),'steady')
        def cal(k):return losses(raw(k),key='calibration')
        a=bool(better(s(tuned),s(ordinary)) and better(s(tuned),s(selected)) and
               np.all(score(tuned)-score(selected)<=.01)and cal(tuned).mean()<=cal(selected).mean())
        if a:selected=tuned
        decisions['adapted']=a
    decisions['selected']=selected
    return dict(pins=pins(),cases={k:x.info()for k,x in data.items()},constant=default,fits=fits,decisions=decisions)
if __name__=='__main__':
    out=run()
    dump(D/'selection.json',out)
    print(out['decisions'])
