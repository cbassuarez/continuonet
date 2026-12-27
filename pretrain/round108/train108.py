"""Evaluate shared models independently on scores and human performance."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fold108 import *
def train():
    raw,stats=corpus()
    L.mkdir(parents=True,exist_ok=True)
    panels0=panels(raw)
    bundle=merge(raw)
    novice=merge(raw,True)
    fits={}
    earlier=load(R/'selection.json')['fits']['9801-long']['scores']
    offered=load(F/'fit.json')
    bounds=np.array([earlier['work']['all']['macro']['loss']+.20,earlier['composer']['all']['macro']['loss']+.20,
        offered['models'][offered['winner']]['dev']['loss']+.22])
    old=load(D/'fits.json')if (D/'fits.json').is_file()else None
    if old:assert old['pins']==pin()
    trainInfo=dict(totals=bundle[0].info(),examples=fingerprint(bundle[0]),panels=evidence(raw))
    def run(width,mass=35,seed=10801,window=24,blind=False,epochs=(32,56,80)):
        tag=f'h{width}-p{mass}-s{seed}-w{window}'+('-empty'if blind else'')
        targets=[tag+'-e'+str(t)for t in epochs]
        if old and all(key in old['fits']for key in targets):
            for k in targets:get(k,old['fits'][k]);fits[k]=old['fits'][k]
            return targets
        sets=panels(raw,'noUpper')if blind else panels0
        for t,p,step in steps(novice if blind else bundle,width,mass,seed,window,epochs):
            key=tag+'-e'+str(t)
            res=assess(p,sets)
            fit=assess(p,{'all':novice[0]if blind else bundle[0]})['all']['all']['macro']
            loss=columns(res)
            fits[key]=dict(**step,digest=save(key,p),width=width,epoch=t,mass=mass,seed=seed,window=window,
               blind=blind,scores=res,train=fit,parameters=sum(x.size for x in p.values()),
               mean=round(float(loss.mean()),7),qualified=bool((loss<=bounds).all()))
            print(key,loss.round(4),fits[key]['mean'],fits[key]['qualified'],flush=True)
        export(D/'fits.json',dict(pins=pin(),source=trainInfo,fits=fits))
        return targets
    affine=run(0)
    blind=run(32,blind=True)
    grid=[]
    for w,m in [(32,35),(32,15),(32,55),(12,35),(64,35),(96,35)]:grid.extend(run(w,m))
    mean=lambda k:fits[k]['mean']
    eligible=[k for k in grid if fits[k]['qualified']]
    best=min(eligible or grid,key=mean)
    near=[k for k in eligible or grid if mean(k)-mean(best)<=.012]
    key=min(near,key=lambda k:(fits[k]['width'],mean(k)))
    chosen=fits[key];p=get(key,chosen)
    w,m,t=[chosen[k]for k in ('width','mass','epoch')]
    second,=run(w,m,seed=10817,epochs=(t,))
    for window in (8,48):run(w,m,window=window,epochs=(t,))
    controls={}
    for k in (key,second):
        q=get(k,fits[k])
        controls[k]=dict(reset=assess(q,panels0,'zero'),
            shuffle=assess(q,panels(raw,'shuffle')),displace=assess(q,panels(raw,'displace')))
    a=min(affine,key=mean);b=min(blind,key=mean)
    accepted={}
    for k in (key,second):
        loss=columns(fits[k]['scores'])
        accepted[k]=dict(bounds=fits[k]['qualified'],history=bool(mean(a)-mean(k)>=.04),
            upper=bool(np.all(loss<columns(fits[b]['scores']))),
            state=bool(columns(controls[k]['reset']).mean()>mean(k)))
    ok=all(all(flags.values())for flags in accepted.values())
    out=dict(fits=digest(D/'fits.json'),key=key,second=second,bounds=bounds.tolist(),
        affine=a,blind=b,admit=accepted,passed=ok,controls=controls)
    export(D/'choice.json',out)
    print('chosen',key,accepted,flush=True)
if __name__=='__main__':train()
