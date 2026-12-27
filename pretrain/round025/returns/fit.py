"""Fixed-budget paired causal-cue experiment. Single-threaded NumPy for training only."""
from collections import Counter
from hashlib import sha256
import json
import numpy as np
from observations import HERE, ROOT, OUT, PINS, by_lag, support, performed, written, verify
import returns25 as model

SEED = 250408
RIDGE = 2.0
SPLITS = ('train','dev','test')


def weights(rows):
    pairs = Counter((r['work'],r['player']) for r in rows)
    artists = Counter(work for work,_ in pairs)
    return np.array([1/(len(artists)*artists[r['work']]*pairs[r['work'],r['player']]) for r in rows])


def values(rows,key):
    return np.array([r[key] for r in rows],dtype=float)


def design(rows):
    return np.array([model.features(r['duration'],r['beat'],r['meter'],r['recent']) for r in rows])


def sigmoid(z):
    return 1/(1+np.exp(-np.clip(z,-40,40)))


def logistic(x,y,w,offset=0.,intercept=True):
    """Effective sample size capped per work to avoid treating takes as independent."""
    coef = np.zeros(x.shape[1])
    penalty = np.eye(len(coef))*RIDGE
    if intercept:
        penalty[0,0]=.1
    for iteration in range(40):
        p=sigmoid(offset+x@coef)
        g=x.T@(w*(p-y))+penalty@coef
        h=x.T@((w*p*(1-p))[:,None]*x)+penalty
        coeff_change=np.linalg.solve(h,g)
        coef-=coeff_change
        if max(abs(coeff_change))<1e-9:
            return coef
    raise ValueError('Unconverged likelihood')


def train(rows, *, shuffled=False, prefix=False):
    x=design(rows)
    y=values(rows,'y')
    if shuffled:
        rng=np.random.default_rng(SEED)
        for tag in sorted(set((r['work'],r['player']) for r in rows)):
            at=[i for i,r in enumerate(rows) if (r['work'],r['player'])==tag]
            y[at]=rng.permutation(y[at])
    w=weights(rows)
    pool=float(w@y)
    mass=w*(100*len({r['work'] for r in rows}))
    score=logistic(x[:,:4],y,mass)
    if prefix:
        x=np.column_stack((x,values(rows,'rate')))
    recent=logistic(x,y,mass)
    cue=values(rows,'old')-sigmoid(x[:,:4]@score)
    slope=logistic(cue[:,None],y,mass,x@recent,False)
    return dict(pool=pool,score=score.tolist(),recent=recent.tolist(),slope=float(slope[0]))


def predictions(rows,parameters,*,slope=None):
    x=design(rows)
    if len(parameters['recent'])>len(model.FEATURES):
        x=np.column_stack((x,values(rows,'rate')))
    score=sigmoid(x[:,:4]@parameters['score'])
    z=x@parameters['recent']
    k=parameters['slope'] if slope is None else slope
    pred=dict(pooled=np.full(len(rows),parameters['pool']),score=score,recent=sigmoid(z))
    for label,key in [('full','old'),('wrong','wrong'),('other_take','other')]:
        if key in rows[0]:
            pred[label]=sigmoid(z+k*(values(rows,key)-score))
    return pred


def measure(rows,p,detail=False):
    w=weights(rows)
    y=values(rows,'y')
    l=-(y*np.log(p)+(1-y)*np.log1p(-p))
    table=[]
    ece=0.
    for k in range(5):
        mask = np.floor(5*p)==k
        if not mask.any():
            continue
        weight=w[mask].sum()
        pred=w[mask]@p[mask]/weight
        rate=w[mask]@y[mask]/weight
        table.append(dict(bin=k,n=int(mask.sum()),pred=pred,actual=rate))
        ece+=weight*abs(pred-rate)
    out=dict(loss=w@l,brier=w@(p-y)**2,ece=ece,pred=w@p)
    if detail:
        out.update(calibration=table,observed=w@y)
    return out


def comparison(rows,parameters,only=False):
    if not rows:
        return None
    pred=predictions(rows,parameters)
    result=dict(**support(rows),rate=weights(rows)@values(rows,'y'))
    for name,prob in pred.items():
        if name in ('wrong','other_take'):
            continue
        if only and name not in ('recent','full'):
            continue
        result[name]=measure(rows,prob,not only)
    result['gain']=result['recent']['loss']-result['full']['loss']
    if only:
        return result
    controls=result['controls']={}
    for label in ('wrong','other_take'):
        if label not in pred:
            continue
        idx=np.isfinite(pred[label])
        pair=[r for r,keep in zip(rows,idx) if keep]
        if not pair:
            continue
        c=controls[label]=dict(n=len(pair),differences=int(sum(pred['full'][idx]!=pred[label][idx])))
        c['false']=measure(pair,pred[label][idx])
        c['true']=measure(pair,pred['full'][idx])
        c['gain']=c['false']['loss']-c['true']['loss']
    return result


def by(rows,key,parameters):
    return {str(x):comparison([r for r in rows if r[key]==x],parameters,True)
            for x in sorted(set(r[key] for r in rows))}


def deletion(train_rows,test_rows):
    out={}
    for key in ('player','work'):
        cases=out[key]={}
        for value in sorted(set(r[key] for r in train_rows)):
            keep=[r for r in train_rows if r[key]!=value]
            held=[r for r in test_rows if key=='work' or r[key]==value]
            if not held:
                continue
            reduced=train(keep)
            cases[str(value)]=dict(slope=reduced['slope'],**comparison(held,reduced,True))
    return out


def cuts(rows):
    return {s:[r for r in rows if r['split']==s] for s in SPLITS}


def split_eval(rows,trained,shuffled,prefix):
    result=comparison(rows,trained)
    result.update(lags=by_lag(rows),by_work=by(rows,'work',trained),
                  by_player=by(rows,'player',trained), by_flag=by(rows,'old',trained),
                  shuffled=measure(rows,predictions(rows,shuffled)['full']))
    if prefix:
        result['extra_prefix']=comparison(rows,prefix,True)
    conditions = dict(lag8=lambda r:r['lag']==8,lag16=lambda r:r['lag']==16,
                      short=lambda r:r['lag']<16,long=lambda r:r['lag']>=16)
    if 'same_context' in rows[0]:
        conditions.update(exact_phase_figures=lambda r:r['same_phase'] and r['same_figures'],
                          same_three=lambda r:r['same_context'])
    result['subsets']={k:comparison([r for r in rows if accept(r)],trained,True)
                       for k,accept in conditions.items()}
    return result


def decide(played,scores):
    gates={}
    for split in ('dev','test'):
        t=played[split]
        recent,full=t['recent'],t['full']
        people=[r['gain'] for r in t['by_player'].values()]
        gates[split]=dict(recent=t['gain']>0,wrong_cues=all(v['gain']>0 for v in t['controls'].values()),
            brier=full['brier']<=recent['brier'],ece=full['ece']<=recent['ece']+.02,
            majority=sum(v>0 for v in people)>len(people)/2,
            prefix=t['extra_prefix']['gain']>0,
            transfer=all(r['gain']>0 for r in scores['transfer'][split].values()))
    gates['stress']=dict(work_deletion=all(x['gain']>0 for x in played['deletion']['work'].values()))
    return gates


def save(path,value):
    path.write_text(json.dumps(value,indent=1,allow_nan=False,sort_keys=True,
                               default=lambda x:x.item())+'\n')


def fit():
    verify()
    raw,stats=performed()
    played,staff=cuts(raw),cuts(written())
    fitted=train(played['train'])
    shuffle=train(played['train'],shuffled=True)
    prefix=train(played['train'],prefix=True)
    score_fit=train(staff['train'])
    shuffled_score=train(staff['train'],shuffled=True)
    out=dict(fit=fitted,shuffled_fit=shuffle,prefix_fit=prefix,eligibility=stats)
    scores=dict(fit=score_fit,transfer={})
    for split in SPLITS:
        out[split]=split_eval(played[split],fitted,shuffle,prefix)
        scores[split]=split_eval(staff[split],score_fit,shuffled_score,None)
        # Apply the learned performed slope as-is to the written baseline.
        # Also report the entire frozen performed model without recentering.
        transfer=dict(score_fit,slope=fitted['slope'])
        scores['transfer'][split]=by(staff[split],'work',transfer)
        scores.setdefault('frozen',{})[split]=comparison(staff[split],fitted,True)
    out['deletion']=deletion(played['train'],played['test']+played['dev'])
    gates=decide(out,scores)
    enabled=all(all(d.values()) for d in gates.values())
    portable=dict(version='returns25',features=model.FEATURES,support=out['train']['lags'],
                  enabled=enabled,score=fitted['score'],recent=fitted['recent'],slope=fitted['slope'])
    save(HERE/'returns25.json',portable)
    model._load.cache_clear()
    for dataset in played.values():
        expected=predictions(dataset,fitted)
        for i,r in enumerate(dataset):
            args=[r['duration'],r['beat'],r['meter'],r['recent']]
            yes=model.predict(*args,r['old'],r['lag'],event=r['event'])
            no=model.predict(*args,None,r['lag'],event=r['event'])
            assert yes['source_event']==r['source_event']==no['source_event']
            assert no['delta_logit']==0 and no['full']==yes['recent']
            assert abs(yes['full']-expected['full'][i])<1.e-12
            assert abs(no['full']-expected['recent'][i])<1.e-12
    OUT.mkdir(parents=True,exist_ok=True)
    save(OUT/'rows.json',dict(performed=played,staff=staff))
    hashes={str(p.relative_to(ROOT)):sha256(p.read_bytes()).hexdigest() for p in (
        *PINS,HERE/'returns25.py',HERE/'returns25.json',HERE/'observations.py',HERE/'fit.py',OUT/'rows.json',
        ROOT/'player/align.py',ROOT/'player/legacy/score.py',ROOT/'pretrain/microrhythm/pair_scan.py',
        ROOT/'pretrain/microrhythm/placement_performance.py')}
    result=dict(played=out,written=scores,gates=gates,enabled=enabled,ridge=RIDGE,shuffle=SEED,hashes=hashes)
    save(HERE/'measurements.json',result)
    print('Gates',gates)
    for label,s in [('performed',out),('written',scores)]:
        print(label,s['fit'])
        for sp in SPLITS:
            row=s[sp]
            print(sp,row['n'],row['rate'],row['recent']['loss'],row['full']['loss'],
                  {k:v['gain'] for k,v in row['controls'].items()})


if __name__=='__main__':
    fit()
