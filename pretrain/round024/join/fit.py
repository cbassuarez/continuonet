"""A split within the existing breath probability and two independent controls."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from data import (np, json, m, HERE, OUT, MOVEMENT, data, digest, filter_rows,
                  weight, support, extract22, write, join24)
import resource

BLOCKS=('score','current','recent')
PENALTIES=(.03,.3,3.)
TEMPERATURES=(.5,.75,1.,1.5,2.)
TARGETS=('split','joint','thin','breath','gap')


def target(d,name):
    if name in ('gap','split'):
        d=filter_rows(d,d['y']>=2)
    y=d['y']
    if name in ('thin','split'):
        y=1-y%2
    elif name=='breath':
        y=y//2
    elif name=='gap':
        y=d['gap']
    return d,y


def softmax(z):
    e=np.exp(z-z.max(axis=1,keepdims=True))
    return e/e.sum(axis=1,keepdims=True)


def loss_grad(z,x,y,w,ridge,hessian=False):
    # Class zero is the reference. Intercepts are unpenalized.
    logits=np.column_stack([np.zeros(len(x)),x@z.T])
    p=softmax(logits)
    loss=-w@np.log(p[np.arange(len(y)),y])+.5*ridge*np.sum(z[:,1:]**2)
    g=(w[:,None]*(p-np.eye(p.shape[1])[y]))[:,1:].T@x
    g[:,1:]+=ridge*z[:,1:]
    if not hessian:
        return loss,g
    blocks=[]
    for j in range(1,p.shape[1]):
        row=[]
        for k in range(1,p.shape[1]):
            row.append(x.T@((w*p[:,j]*((j==k)-p[:,k]))[:,None]*x))
        blocks.append(row)
    h=np.block(blocks)+np.diag(np.tile([0]+[ridge]*(x.shape[1]-1),len(z)))
    return loss,g,h


def derivative():
    rng=np.random.default_rng(24034)
    x=np.column_stack([np.ones(14),rng.normal(size=(14,4))])
    y=np.arange(14)%4
    w=np.full(14,1/14)
    z=rng.normal(size=(3,5))
    direction=rng.normal(size=z.shape)
    _,g,h=loss_grad(z,x,y,w,.3,True)
    e=1e-5
    a,j=loss_grad(z+e*direction,x,y,w,.3)
    b,k=loss_grad(z-e*direction,x,y,w,.3)
    loss_error=float(abs((a-b)/(2*e)-(direction*g).sum()))
    grad_error=float(abs((j-k).ravel()/(2*e)-h@direction.ravel()).max())
    assert max(loss_error,grad_error)<1e-7
    return dict(gradient=loss_error,hessian=grad_error)


def fit_one(d,y,task,block,penalty):
    w=weight(d)
    size=len(m.FEATURES[block])
    x=d['x'][:,:size]
    mu=w@x
    sd=np.sqrt(w@((x-mu)**2)).clip(.1)
    design=np.column_stack([np.ones(len(y)),np.clip((x-mu)/sd,-4,4)])
    if task=='gap':
        h=design.T@(design*w[:,None])+np.diag([0]+[penalty]*size)
        z=np.linalg.solve(h,design.T@(w*np.log(y)))[None,:]
        residual=np.max(abs(h@z.T[:,0]-design.T@(w*np.log(y))))
    else:
        z=np.zeros((3 if task=='joint' else 1,size+1))
        for step in range(50):
            value,g,h=loss_grad(z,design,y,w,penalty,True)
            if np.max(abs(g))<1e-9:
                break
            delta=np.linalg.solve(h,g.ravel()).reshape(z.shape)
            a=1.
            while a>1e-9 and loss_grad(z-a*delta,design,y,w,penalty)[0]>value+1e-13:
                a/=2
            z-=a*delta
        residual=np.max(abs(loss_grad(z,design,y,w,penalty)[1]))
    assert residual<1e-7
    return dict(block=block,penalty=penalty,mean=mu.tolist(),scale=sd.tolist(),
                params=z.tolist(),residual=float(residual))


def output(model,d,task):
    x=d['x'][:,:len(model['mean'])]
    design=np.column_stack([np.ones(len(x)),np.clip((x-model['mean'])/model['scale'],-4,4)])
    z=design@np.asarray(model['params']).T
    if task=='gap':
        return np.clip(np.exp(z[:,0]),45,250)
    return softmax(np.column_stack([np.zeros(len(x)),z]))


def constant(y,w,task):
    if task=='gap':
        index=np.argsort(y)
        return float(y[index][np.searchsorted(np.cumsum(w[index]),.5)])
    return np.bincount(y,weights=w,minlength=4 if task=='joint' else 2).tolist()


def pooled(prior,n):
    return np.tile(prior,(n,1)) if type(prior) is list else np.full(n,prior)


def calibrated(p,temp):
    return softmax(np.log(p)/temp)


def nll(y,p,w):
    return float(-w@np.log(p[np.arange(len(y)),y]))


def rotate(d,y):
    out=y.copy()
    for group in set(zip(d['work'],d['player'],d['take'])):
        index=(d['work']==group[0])&(d['player']==group[1])&(d['take']==group[2])
        out[index]=np.roll(y[index],1)
    return out


def selection(train,dev,task):
    x,y=target(train,task)
    a,b=target(dev,task)
    w=weight(a)
    prior=constant(y,weight(x),task)
    curves={}
    choices={}
    for block in BLOCKS:
        entries=[]
        for penalty in PENALTIES:
            fitted=fit_one(x,y,task,block,penalty)
            pred=output(fitted,a,task)
            risk=float(w@abs(pred-b)) if task=='gap' else nll(b,pred,w)
            entries.append((risk,fitted))
        curves[block]=[r for r,_ in entries]
        choices[block]=min(entries,key=lambda t:t[0])[1]
    best=min(choices,key=lambda k:min(curves[k]))
    row=dict(prior=prior,chosen=best,models=choices,development=curves)
    if task=='split':
        selected=choices[best]
        row['rotated']=fit_one(x,rotate(x,y),task,best,selected['penalty'])
        for name,p in [('fit',output(selected,a,task)),('prior',pooled(prior,len(b)))]:
            curve=[nll(b,calibrated(p,t),w) for t in TEMPERATURES]
            row[name+'_calibration']=curve
            row[name+'_temperature']=TEMPERATURES[np.argmin(curve)]
    return row


def export(split):
    model=split['models'][split['chosen']]
    z,=model['params']
    block=model['block']
    return dict(pooled=split['prior'][1],temperature=split['fit_temperature'],
                fitted=dict(features=m.FEATURES[block],mean=model['mean'],scale=model['scale'],
                            block=block,coef=z[1:],intercept=z[0]))


def predictions(d,configs,task):
    a,b=target(d,task)
    c=configs[task]
    out={name:output(model,a,task) for name,model in c['models'].items()}
    out['pooled']=pooled(c['prior'],len(a['y']))
    out['fitted']=out[c['chosen']]
    if task=='split':
        out['calibrated']=calibrated(out['fitted'],c['fit_temperature'])
        out['pooled_temp']=calibrated(out['pooled'],c['prior_temperature'])
        out['rotated']=output(c['rotated'],a,task)
    if task=='joint':
        thin=predictions(d,configs,'thin')[2]['fitted'][:,1]
        breath=predictions(d,configs,'breath')[2]['fitted'][:,1]
        out['independent']=np.column_stack([(1-breath)*thin,(1-breath)*(1-thin),breath*thin,breath*(1-thin)])
        split=configs['split']
        cond=output(split['models'][split['chosen']],d,'split')
        for mode in ('current','recent','recent_float'):
            weights=m.load(mode.removesuffix('_float'),mode!='recent_float')
            coarse=[m.forward(weights,x,None,0.)[0] for x in d['x']]
            pc=np.array([[r[k] for k in ('thin','full','breath')] for r in coarse])
            pc=pc/pc.sum(axis=1,keepdims=True)
            for name,p in [('pooled',split['prior'][1]),('fitted',cond[:,1]),
                           ('calibrated',calibrated(cond,split['fit_temperature'])[:,1])]:
                out[mode+'_'+name]=np.column_stack([pc[:,:2],pc[:,2]*p,pc[:,2]*(1-p)])
    return a,b,out


def metrics(y,p,w,task):
    if task=='gap':
        return dict(mae=float(w@abs(y-p)),bias=float(w@(p-y)))
    assert np.allclose(p.sum(axis=1),1) and np.min(p)>0
    binary=p.shape[1]==2
    pred=p[:,1] if binary else p.max(axis=1)
    truth=y if binary else (p.argmax(axis=1)==y).astype(float)
    bins=np.minimum((5*pred).astype(int),4)
    ece=sum(abs(w[bins==i]@(pred[bins==i]-truth[bins==i])) for i in range(5))
    brier=(w@(truth-pred)**2 if binary else w@((np.eye(p.shape[1])[y]-p)**2).sum(axis=1))
    return dict(nll=nll(y,p,w),brier=float(brier),ece=float(ece),
                predicted=float(w@pred),observed=float(w@truth))


def assessment(d,configs,task):
    a,b,out=predictions(d,configs,task)
    groups={'all':np.ones(len(b),bool),'annotated':a['aligned'],'estimated':~a['aligned'],
            'accented':a['accent']}
    groups.update({str(i):a['player']==i for i in np.unique(a['player'])})
    groups.update({'work'+str(i):a['work']==i for i in np.unique(a['work'])})
    report=dict(support=support(a),metrics={},strata={})
    for group,index in groups.items():
        if not index.any():
            continue
        w=weight(filter_rows(a,index))
        labels=out.keys() if group=='all' else ['pooled','fitted']+(['calibrated','rotated'] if task=='split' else [])
        scores={k:metrics(b[index],out[k][index],w,task) for k in labels}
        if group=='all':
            report['metrics']=scores
        else:
            field='mae' if task=='gap' else 'nll'
            report['strata'][group]=dict(n=int(index.sum()),loss={k:v[field] for k,v in scores.items()})
    return report


def evaluate(d,configs):
    return {task:assessment(d,configs,task) for task in ('split','joint','gap')}


def extract(source,split):
    rows,meta=data(source,split)
    print(split,meta['joint'])
    return rows,meta


def fit():
    OUT.mkdir(exist_ok=True,parents=True)
    source=extract22.inputs(extract22.ARCHIVE)
    train,train_meta=extract(source,'train')
    dev,dev_meta=extract(source,'dev')
    configs={task:selection(train,dev,task) for task in TARGETS}
    print('selected',[(task,c['chosen'],c['models'][c['chosen']]['penalty']) for task,c in configs.items()])
    frozen=dict(configs=configs,train=train_meta,dev=dev_meta,checks=derivative(),
                pins={k:digest(HERE/k) for k in ('PLAN.md','fit.py','data.py','join24.py')})
    write(OUT/'fit.json',frozen)
    summaries={}
    for task,cfg in configs.items():
        summaries[task]={k:v for k,v in cfg.items() if k not in ('models','rotated')}
        summaries[task]['penalty']={k:v['penalty'] for k,v in cfg['models'].items()}
    log=dict(selection=summaries,sha256=digest(OUT/'fit.json'),checks=frozen['checks'],
             penalties=PENALTIES,temperatures=TEMPERATURES,train=evaluate(train,configs),
             dev=evaluate(dev,configs),sources=dict(train=train_meta,dev=dev_meta))
    write(HERE/'fit.json',log)
    print(log['dev']['split']['metrics'])


def gate(dev,test,task):
    report={}
    for key in (('fitted','calibrated') if task=='split' else ('fitted',)):
        passed={}
        for name,partition in (('dev',dev),('test',test)):
            stats=partition[task]
            m=stats['metrics']
            for field in (('nll','brier') if task=='split' else ('mae',)):
                passed[name+'_'+field]=m[key][field]<m['pooled'][field]
            if name=='test':
                passed['musicians']=sum(v['loss'][key]<v['loss']['pooled'] for k,v in stats['strata'].items()
                                        if k.isdigit())>=4
                if task=='split':
                    passed['displaced']=m[key]['nll']<m['rotated']['nll']
        report[key]=dict(passed=all(passed.values()),checks=passed)
    return report


def test():
    fit=json.loads((HERE/'fit.json').read_bytes())
    assert digest(OUT/'fit.json')==fit['sha256']
    frozen=json.loads((OUT/'fit.json').read_bytes())
    assert all(digest(HERE/file)==pin for file,pin in frozen['pins'].items())
    configs=frozen['configs']
    source=extract22.inputs(extract22.ARCHIVE)
    held,meta=extract(source,'test')
    metrics=evaluate(held,configs)
    gates={k:gate(fit['dev'],metrics,k) for k in ('split','gap')}
    # Prefer the dev-calibrated model only when dev improves. Never sort by test loss.
    kept='pooled'
    if gates['split']['calibrated']['passed']:
        kept='calibrated'
    elif gates['split']['fitted']['passed']:
        kept='fitted'
    package=export(configs['split'])
    package['kept']=kept
    write(HERE/'join24.json',package)
    for task in ('split','joint','gap'):
        print(task,{k:round(v.get('nll',v.get('mae')),5) for k,v in metrics[task]['metrics'].items()})
    print(gates,kept)
    a,b,out=predictions(held,configs,'split')
    for key in ('pooled','fitted','calibrated','kept'):
        actual=np.array([join24._conditional(x,key) for x in a['x']])
        assert np.allclose(actual,out[kept if key=='kept' else key][:,1],rtol=0.,atol=1e-12)
    write(HERE/'results.json',dict(fit=digest(HERE/'fit.json'),source=meta,metrics=metrics,
                                  package=digest(HERE/'join24.json'),gates=gates,kept=kept))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    source,task=sys.argv
    {'fit':fit,'test':test}[task]()
    print('peak',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(1048576 if sys.platform=='darwin' else 1024))
