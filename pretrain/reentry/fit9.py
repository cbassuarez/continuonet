"""Bounded joint fit. The first state is the reference logit."""
from lab9 import *
import return24 as policy
from collections import Counter,defaultdict
import numpy as np
import sys,math,time
from statistics import mean
from dataclasses import dataclass
from functools import lru_cache
def probs(x,w):
    z=x@w
    z=np.column_stack((np.zeros(len(z)),z))
    z=np.exp(z-z.max(axis=1,keepdims=True))
    return z/z.sum(1,keepdims=True)
def loss(p,y):return -np.log(np.maximum(1.e-22,p[np.arange(len(y)),y]))
def gradient(x,t,w,ridge,coef):
    p=probs(x,coef)
    return (x.T*w)@(p[:,1:]-np.eye(p.shape[1])[t][:,1:])+ridge[:,None]*coef
def fit(x,y,weight,penalty,num,diag=False):
    d=x.shape[1];weight=np.array(weight,float)
    assert x.shape[0]==len(y)==len(weight)and weight.min()>=0 and all((weight[y==k]>0).any()for k in range(num))
    assert np.isfinite(x).all() and np.isfinite(weight).all()
    ridge=np.full(d,penalty,float);ridge[0]=.01
    def objective(coef):
        p=probs(x,coef)
        return float(weight@loss(p,y)+.5*(ridge[:,None]*coef**2).sum()),p
    beta=np.zeros((d,num-1))
    trace=[]
    for k in range(24):
        score,p=objective(beta);trace.append(score)
        g=(x.T*weight)@(p[:,1:]-np.eye(num)[y][:,1:])+ridge[:,None]*beta
        delta=float(abs(g).max())
        if delta<1.e-5:break
        def block(j,l):
            w=weight*p[:,j]*((j==l)-p[:,l])
            return (x.T*w)@x
        H=np.block([[block(j,l) for l in range(1,num)]for j in range(1,num)])
        H[np.diag_indices_from(H)]+=np.tile(ridge,num-1)
        step=np.linalg.solve(H,g.T.ravel()).reshape(num-1,d).T
        scale=1.
        while scale>1.e-9 and objective(beta-scale*step)[0]>score+1.e-9:scale*=.5
        if scale<1.e-9:raise ValueError('step halving')
        beta-=scale*step
    assert delta<1.e-4 and trace[-1]<=trace[0]and np.isfinite(beta).all()
    answer=dict(n=d,beta=beta.tolist(),iterations=len(trace),gradient=delta,
                start=trace[0],end=trace[-1],penalty=penalty,mass=float(weight.sum()),rows=int((weight>0).sum()))
    if diag:answer['trace']=trace
    return answer

def restore_order(h,reverse=False):return h[:-1][::-1]+h[-1:] if reverse else h
def mass(groups,sites,kind,use=None,valid=False):
    # Each active site has one vote, regardless of how many pitches it
    # presents. A complete work or source may still contribute many sites.
    active=list(range(len(sites)))if use is None else list(np.nonzero(use)[0])
    counts=Counter(sites[i]for i in active);by=defaultdict(set);families=defaultdict(set)
    for i in active:
        g=groups[i];by[g].add(sites[i]);families[g[0]].add(g)
    if valid:
        if kind=='part':share={g:1./(len(families)*len(families[g[0]]))for g in by}
        else:share={g:1./len(by)for g in by}
    elif kind=='aux':share={g:min(len(v),250) for g,v in by.items()}
    elif kind=='part':
        cap={g:min(len(v),180)for g,v in by.items()}
        share={g:min(350,sum(len(by[j]) for j in families[g[0]]))*cap[g]/sum(cap[j]for j in families[g[0]])for g in by}
    else:share={g:len(counts)/len(by)for g in by}
    arr=np.zeros(len(sites),float)
    for i in active:arr[i]=share[groups[i]]/len(by[groups[i]])/counts[sites[i]]
    assert abs(arr.sum()-sum(share.values()))<1.e-7
    return arr,share
def normalized(w):return w/w.sum()
def prior_fit():
    data=read('study/aux-train.json.gz')
    rows=[];sites=[];groups=[];target=[]
    for i,row in enumerate(data):
        h=policy.restore(row['hist'])
        for m,y in row['labels']:
            a,b,c=policy.slots(h,row,m)
            rows.append(a+b+c);sites.append(i);groups.append((row['edition'],))
            target.append(y)
    x=np.asarray(rows,float);y=np.asarray(target,int);del rows
    out={}
    for omit in ('all','Yoshio Sakurai','MuseScore user 5199981'):
        use=np.array([g[0]!=omit for g in groups])
        w,shares=mass(groups,sites,'aux',use)
        out[omit]=dict(shares={k[0]:v for k,v in shares.items()})
        for v,n in [('prior',len(a)+len(b)),('integrated',len(a+b+c))]:
            out[omit][v]=fit(x[:,:n],y,w,16,2)
        print('prior',omit,out[omit]['prior']['iterations'],flush=True)
    write('aux-fits.json',out);return out
def prior_values(aux,x,variant):
    model=aux[variant]
    return np.clip(((x[:,:model['n']]@np.array(model['beta']))[:,0]+2)/4.,-1.,1.)
def recalc(rows):
    f=[];labs=[];sites=[];groups=[];ids=[]
    for i,r in enumerate(rows):
        h=policy.restore(r['hist'])
        for q in r['labels']:
            n=len(q['cur'])
            if n not in (2,3):continue
            assert q['y']in range(3)and q['m'] in q['cur']
            assert (q['state']=='rested')==(q['y']==2)
            f.append((r,q,h))
    return f
@dataclass
class Table:
    stage:str
    p:list
    x:object
    y:object
    sizes:dict
    sites:list
    groups:list
    aux:object
    reverse:bool=False
    def design(self,v,prior=None):
        if v not in self.sizes:
            if v not in ('prior','integrated') or self.stage=='part':raise ValueError(v)
            n=self.sizes['recent'if v=='prior'else 'history']
            var=prior_values(prior,self.aux,v)
            return np.column_stack([self.x[:,:n],var])
        return self.x[:,:self.sizes[v]]
    def mask(self,omit):
        return np.array([(g[0] if self.stage=='part'else g[1])!=omit for g in self.groups])
    def sample(self,omit=None,valid=False):
        return mass(self.groups,self.sites,self.stage,self.mask(omit),valid)
    def score(self,v,fit,prior=None):
        return probs(self.design(v,prior),np.asarray(fit['beta']))
def tables(rows,part=False,reverse=False):
    components=['part']if part else list(policy.HYP[:-1])
    tabs={k:Table(k,[],[],[],{},[],[],[],reverse) for k in components}
    for i,r in enumerate(rows):
        h=restore_order(policy.restore(r['hist']),reverse)
        for q in r['labels']:
            m=q['m'];y=q['y'];phase=q['phase']if part else y
            if part and len(q['cur'])not in (2,3):continue
            assert m in policy.targets(h[-1],r['b'],r.get('pcs'))
            geom=policy.slots(h,r,m)if not part else None
            for k,s in tabs.items():
                if k in ('delay','fullness')and not y or k=='fullness' and len(q['group'])not in (2,3):continue
                if part:
                    a,b,c=policy.role_features(h,r,m,phase,tuple(q['cur']))
                    g=(r['family'],r['group']);t=y
                    assert (q['state']=='rested')==(t==2)
                else:
                    a,b,c=policy.timing_features(h,r,m,geom,k,phase);s.aux.append(sum(geom,[]))
                    g=(r['id'][0],r['player'])
                    t=int(y>0)if k=='vacancy' else int(y==2)if k=='delay'else int(len(q['group'])==3)
                sizes=dict(distance=len(a),recent=len(a+b),history=len(a+b+c))
                if s.sizes:assert s.sizes==sizes
                s.sizes=sizes
                s.p.append((r,q));s.x.append(a+b+c);s.y.append(t)
                s.sites.append(i);s.groups.append(g)
    for s in tabs.values():
        s.x=np.asarray(s.x,float);s.y=np.asarray(s.y,int)
        if s.aux:s.aux=np.asarray(s.aux,float)
    return tabs
def settings(tr,dev,aux,omit=None,shuffle=False,baseline=None):
    train,shares=tr.sample(omit);test,_=dev.sample(omit,True)
    assert len(test)>0
    y=tr.y.copy()
    if shuffle:
        rg=np.random.default_rng(90099);by=defaultdict(list)
        for j,g in enumerate(tr.groups):by[g[0]if tr.stage=='part'else g].append(j)
        for js in by.values():y[js]=y[rg.permutation(js)]
    fits={};grid={};selected='recent'
    names=list(tr.sizes) if tr.stage=='part'else list(policy.VARIANTS)
    for v in names:
        x=tr.design(v,aux);xt=dev.design(v,aux)
        options={}
        for lam in (2,20):
            f=fit(x,y,train,lam,3 if tr.stage=='part'else 2)
            ls=loss(probs(xt,np.asarray(f['beta'])),dev.y)
            val=float(test@ls);options[lam]=dict(f,dev=val)
        fits[v]=min(options.values(),key=lambda f:f['dev'])
        grid[v]={str(k):q['dev']for k,q in options.items()}
        if v not in ('distance','recent')and fits[v]['dev']+.002<fits[selected]['dev']:
            selected=v
    return dict(fits=fits,selection=grid,selected=selected,mass={'/'.join(map(str,k)):v for k,v in shares.items()},
                train=int(sum(train>0)),dev=int(sum(test>0)))
def quantiles(tr,omit):
    keep=np.array([bool(y) for y in tr.y])&tr.mask(omit)
    w,_=mass(tr.groups,tr.sites,'delay',keep)
    ts=np.array([q['at']for _,q in tr.p],float)
    order=np.argsort(ts,kind='stable')
    ix=np.searchsorted(np.cumsum(normalized(w)[order]),(np.arange(41)+.5)/41)
    vals=ts[order[ix]]
    assert min(vals)>=.24999 and max(vals)<=.88
    return vals.tolist()
def join(part,heads,aux,pulses):
    out=dict(history=policy.DEPTH,intervals=policy.INTERVALS,
             prior={v:aux[v]for v in ('prior','integrated')},late=pulses)
    fits=dict(part=part,**heads)
    out.update(fits={k:v['fits']for k,v in fits.items()},selected={k:v['selected']for k,v in fits.items()})
    return out
def main():
    check('before-fit')
    aux=prior_fit()
    tr=tables(read('study/score-train.json.gz'),True)['part']
    dev=tables(read('study/score-dev.json.gz'),True)['part']
    def report(name,r):
        print(name,r['selected'],{v:round(f['dev'],5)for v,f in r['fits'].items()},flush=True)
    roles={}
    for source in (None,'jrp','crim','shuffle'):
        label=source or 'all'
        roles[label]=settings(tr,dev,None,source,source=='shuffle')
        report('part '+label,roles[label])
    write('role-fits.json',roles);del tr,dev
    tr=tables(read('study/played-train.json.gz'));dev=tables(read('study/played-dev.json.gz'))
    out={};players=sorted(set(g[1]for g in tr['vacancy'].groups))
    assert len(players)==7
    for key in (None,*players,'Yoshio Sakurai','MuseScore user 5199981','shuffle'):
        omit=key if key in players else None
        selected=aux.get(key,aux['all']);heads={}
        for k,data in tr.items():
            heads[k]=settings(data,dev[k],selected,omit,key=='shuffle')
            if key is None or key=='shuffle':report(k+' '+str(key),heads[k])
        out[key or 'all']=dict(terms=heads,late=quantiles(tr['delay'],omit))
    write('performance-fits.json',out)
    model=join(roles['all'],out['all']['terms'],aux['all'],out['all']['late'])
    print('Selection',model['selected'])
    write('return24.json',model)
if __name__=='__main__':main()
