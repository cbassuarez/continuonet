"""Model a directional second sweep, conditional on two valid openings."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from grips import D,read,follow,inside,counts,flipped,double,Counter,defaultdict,digest,json
import numpy as np

ARMS=('score','profile','relation','gesture','no_profile')
def weights(rows):
    c=Counter(r['tag']for r in rows)
    t=Counter(k[:2]for k in c)
    m=Counter(k[0]for k in t)
    w=np.array([1/(len(m)*m[k[0]]*t[k[:2]]*c[k])for k in (r['tag']for r in rows)])
    assert abs(w.sum()-1)<1e-10
    return w

def design(rows,k='gesture',replace=None):
    x=[]
    for i,r in enumerate(rows):
        z=list(r['base'])
        if k not in ('score','no_profile'):z+=r['profile']
        if k in ('relation','gesture','no_profile'):z+=r['shape']
        if k in ('gesture','no_profile'):z.extend(replace[i] if replace is not None else r['gesture'])
        x.append(z)
    return np.array(x,float)

def fit(rows,k,replace=None):
    X=design(rows,k,replace)
    y=np.array([int(r['sw2'])for r in rows])
    w=weights(rows)
    mean=w@X
    scale=np.maximum(.2,np.sqrt(w@(X-mean)**2))
    a=np.column_stack([np.ones(len(X)),(X-mean)/scale])
    b=np.zeros(a.shape[1])
    ridge=np.full(len(b),.01)
    ridge[0]=0
    def value(coef):
        z=a@coef
        return w@(np.logaddexp(0,z)-y*z)+.5*ridge@(coef*coef)
    for step in range(40):
        p=1/(1+np.exp(-(a@b)))
        g=a.T@(w*(p-y))+ridge*b
        if max(abs(g))<1.e-9:break
        h=a.T@((p*(1-p)*w)[:,None]*a)+np.diag(ridge)
        d=np.linalg.solve(h,g)
        t=1.
        while value(b-t*d)>value(b)-1e-4*t*(g@d):
            t/=2
            assert t>1.e-10
        b-=t*d
    assert max(abs(g))<1.e-9
    beta=b[1:]/scale
    return float(b[0]-mean@beta),beta

def predict(model,rows,k,replace=None):
    bias,beta=model
    return 1/(1+np.exp(-bias-design(rows,k,replace)@beta))

def score(rows,p):
    w=weights(rows)
    y=np.array([int(r['sw2'])for r in rows])
    loss=-w@(np.log(p)*y+np.log1p(-p)*(1-y))
    brier=w@((p-y)**2)
    ece=sum(abs(w@((np.floor(p*5)==i)*(y-p)))for i in range(5))
    return dict(loss=round(float(loss),7),brier=round(float(brier),7),
                predicted=round(float(w@p),7),error=round(float(ece),7))

def assess(rows,pred=None,omit=None):
    if not rows:return dict(n=0)
    out=dict(counts(rows),events=sum(r['sw2']for r in rows),rate=round(float(weights(rows)@np.array([r['sw2']for r in rows])),7))
    if pred:out['scores']={k:score(rows,predict(v,rows,k))for k,v in pred.items()}
    if omit:
        matrix={m:[i for i,r in enumerate(rows)if r['tag'][1]==m]for m in omit}
        out['excluded']={}
        for k in ARMS:
            y=np.empty(len(rows))
            for musician,ids in matrix.items():
                if ids:y[ids]=predict(omit[musician][k],[rows[i]for i in ids],k)
            out['excluded'][k]=score(rows,y)
    return out

def shuffle(rows,seed):
    rng=np.random.default_rng(seed)
    groups=defaultdict(list)
    for i,r in enumerate(rows):groups[r['tag'],r['n1']].append(i)
    g=np.array([v['gesture']for v in rows])
    for ids in groups.values():g[ids]=g[rng.permutation(ids)]
    return g

def paired(rows,donors,model):
    sub=[];swap=[]
    for r in rows:
        w,m,k=r['tag']
        alt=[g for t,g in donors[w,m,r['site']-1,r['n1']] if t!=k]
        if alt:
            sub.append(r)
            swap.append(alt)
    mask=np.array([len(a)for a in swap])
    losses=[]
    for j in range(int(max(mask))):
        v=np.array([choices[min(j,len(choices)-1)] for choices in swap])
        p=predict(model,sub,'gesture',v)
        y=np.array([r['sw2'] for r in sub])
        errors=-(np.log(p)*y+np.log1p(-p)*(1-y.astype(float)))
        losses.append(np.where(mask>j,errors/mask,0.))
    original=score(sub,predict(model,sub,'gesture'))
    return dict(n=len(sub),real=original['loss'],other_take=round(float(weights(sub)@np.sum(losses,axis=0)),7))

def evaluate(rows,donors):
    tr=[r for r in rows if r['tag'][0]<4]
    people=sorted({r['tag'][1]for r in rows})
    models={k:fit(tr,k)for k in ARMS}
    excluding={m:{k:fit([r for r in tr if r['tag'][1]!=m],k)for k in ARMS}for m in people}
    random=[fit(tr,'gesture',shuffle(tr,seed))for seed in range(6101,6125)]
    result=dict(train=assess(tr,models),held={})
    gate=True;order=True
    for w in (4,5):
        test=[r for r in rows if r['tag'][0]==w]
        sub={k:assess([r for r in test if condition(r)],models,excluding)for k,condition in (
            ('all',lambda r:True),('previous_sweep',lambda r:r['sw1']),('manual',lambda r:r['manual']),
            ('dyad',lambda r:r['n2']==2),('triple',lambda r:r['n2']==3),
            ('retained',lambda r:r['harmony']==True),('same_bass',lambda r:not r['change']),
            ('changed_bass',lambda r:r['change']),('clean',lambda r:r['clean']))}
        permutes=[score(test,predict(model,test,'gesture',shuffle(test,w*10000+seed)))for seed,model in enumerate(random,6101)]
        shuffled={k:round(float(np.mean([v[k]for v in permutes])),7)for k in ('loss','brier')}
        p=sub['all']['scores']['gesture'];q=sub['all']['scores']['relation']
        check=dict(real=p['loss']<q['loss'],brier=p['brier']<=q['brier'],shuffle=p['loss']<shuffled['loss'])
        for k,part,metric in [('excluded','all','excluded'),('followup','previous_sweep','scores')]:
            table=sub[part][metric]
            check[k]=table['gesture']['loss']<table['relation']['loss']
        gate=gate and all(check.values())
        take=paired(test,donors,models['gesture'])
        order=order and take['real']<take['other_take']
        by_player={m:assess([r for r in test if r['tag'][1]==m],{k:models[k]for k in ('relation','gesture')})for m in people}
        sub.update(shuffle=shuffled,same_player=take,players=by_player,gate=check)
        result['held'][w]=sub
    if gate:
        bias,coeff=models['gesture']
        (D/'sweep61.json').write_text(json.dumps(dict(bias=bias,coeff=coeff.tolist(),source='ACoRD 2025, CC BY-NC-SA 4.0'),indent=1)+'\n')
    result.update(transfer=gate,beats_same_player_swap=order,order_supported=order and gate)
    return result

def split(v):
    return {k:[r for r in v if (r['tag'][0]<4 if k=='train'else r['tag'][0]==int(k))]
           for k in ('train','4','5')}

def timing(rows):
    if len(rows)<8:return {}
    out={}
    for k in ('width1','width2','gap','clearance'):
        out[k]=[round(float(v),2)for v in np.quantile([r[k]for r in rows],[.10,.50,.90])]
    return out

def compact(rows):
    directed=[r for r in rows if double(r)]
    return dict(pairs=len(rows),first=sum(r['sw1']for r in rows),second=sum(r['sw2']for r in rows),
       both=len(directed),reversed=sum(flipped(r)for r in directed),
       up_up=sum(r['kind1']==r['kind2']=='up'for r in directed))

def describe(rows):
    d=[r for r in rows if double(r)]
    reverse=[r for r in d if flipped(r)]
    tables=dict(all=compact(rows),coverage=counts(rows),direction=counts(d),reversal=counts(reverse),quantiles=timing(d),
       prior_to_current=Counter(r['kind1']+'_'+r['kind2']for r in rows))
    for k in ('movement','support','harmony','change','clean','full','released','incoming','carry','old_carry','allowed','shared','reset'):
        tables[k]={str(z):compact([r for r in rows if r[k]==z])for z in sorted({r[k]for r in rows},key=str)}
    tables['sizes']={str(a)+str(b):compact([r for r in rows if r['n1']==a and r['n2']==b])for a in (2,3)for b in (2,3)}
    tables['checks']={key:compact([r for r in rows if cond(r)]) for key,cond in (
        ('window',lambda r:210<=r['gap']<=760),('quick',lambda r:210<=r['gap']<=520),
        ('quick_harmonic',lambda r:210<=r['gap']<=520 and r['allowed']),
        ('quick_lift',lambda r:210<=r['gap']<=520 and r['full']),
        ('clean_hold',lambda r:r['clean'] and r['carry']),
        ('clean_lift',lambda r:r['clean'] and r['full']),
        ('released_grip',lambda r:r['released'] and not r['incoming']),
        ('clean_lift_harmonic',lambda r:r['clean'] and r['full'] and r['allowed']))}
    return tables

def main():
    parts=read()
    rows,donors,exposure=follow(parts)
    inner,c=inside(parts)
    primary={k:describe(v)for k,v in split(rows).items()}
    controls={}
    for label,kw in [('anticipation',dict(anticipate=True)),('short_dyad',dict(threshold=24000))]:
        regular=follow(parts,**kw)[0]
        controls[label]={k:dict(compact(v),flips=counts([r for r in v if flipped(r)]))for k,v in split(regular).items()}
    forecast=evaluate(rows,donors)
    result=dict(source={v.name:digest(v)for v in sorted(D.glob('*.py'))},exposure=exposure,
        adjacent=primary,inside={k:describe(v)for k,v in split(inner).items()},
        within_screen=c,controls=controls,forecast=forecast)
    (D/'results.json').write_text(json.dumps(result,indent=1,allow_nan=False)+'\n')
    for w,r in forecast['held'].items():
        print(w,{k:s['loss']for k,s in r['all']['scores'].items()},r['gate'],r['same_player'],r['shuffle'])
        print(w,'excl',{k:s['loss']for k,s in r['all']['excluded'].items()},'first spread',{k:s['loss']for k,s in r['previous_sweep']['scores'].items()})
    print(controls)
if __name__=='__main__':main()
