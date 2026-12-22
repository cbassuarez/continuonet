"""Fine timing of upper gestures. Refit with python3.14 -B feather13.py.

Read original MIDI intervals. Step patterns are inferred, not historical signs.
Fit the overall spacing separately from changes of speed inside a gesture.
"""
from collections import Counter,defaultdict
from functools import lru_cache
from pathlib import Path
from statistics import median
import math,json
import numpy as np

HOME=Path(__file__).resolve().parent
WEIGHTS=HOME/'models/feather13.json'
REPORT=HOME/'results/feather13.json'
FAMILIES=('lean','bite','trill','scale','turn','other')

def clip(x,a,b):return max(a,min(b,x))

def family(steps):
    s=tuple(steps)
    if len(s)==2:return 'lean'
    if len(s)==3 and s[0]==s[2]:return 'bite'
    if len(s)>=4 and s[0]==s[2] and s[1]==s[3]:return 'trill'
    if all(a<b for a,b in zip(s,s[1:])) or all(a>b for a,b in zip(s,s[1:])):return 'scale'
    if len(s)>=4 and (min(s)<s[-1]<max(s) or s[0]==s[-1]):return 'turn'
    return 'other'

def examples():
    """One longest window per recovered chain, then disjoint single slots."""
    import trajectories,figura10,ornament11
    scores,takes,midi=trajectories.inputs()
    best={}
    for q in figura10.examples():
        if q['chain'] not in best or len(best[q['chain']]['raw'])<len(q['raw']):
            best[q['chain']]=q
    proposals=defaultdict(list)
    for q in best.values():
        proposals[q['chain'][:3]].append((q['pos'],q['raw'],q['steps'],'chain'))
    for w,p,t,i,x,q in ornament11.examples():
        if q:proposals[w,p,t].append((i,q['source'][-1],q['steps'],'slot'))
    for take in takes:
        tag=take['piece'],take['player'],take['take']
        score=scores[tag[0]];raw=midi[tag]
        marks={(m,t) for m,t,d in raw}
        times=take['groups']
        # Only previously observed bass intervals estimate the local pulse.
        periods=[];pulse=[]
        for i,(e,a,b) in enumerate(zip(score,times,times[1:])):
            pulse.append(median(periods[-6:]) if periods else .7)
            if (e['b'],a['t']) not in marks or (score[i+1]['b'],b['t']) not in marks:continue
            sec=(b['t']-a['t'])/e['d']
            if .22<sec<2.2 and abs(e['on']+e['d']-score[i+1]['on'])<1.e-6:periods.append(sec)
        used=set();rows=[]
        for i,ids,s,origin in proposals[tag]:
            if used.intersection(ids):continue
            used.update(ids)
            gaps=[round(raw[v][1]-raw[u][1],6) for u,v in zip(ids,ids[1:])]
            rows.append(dict(steps=list(s),family=family(s),gaps=gaps,origin=origin,
                          source=[*tag,i,ids],window=score[i]['d']*pulse[i],beat=pulse[i]))
        past=[]
        for row in sorted(rows,key=lambda z:z['source'][-1][0]):
            start=row['source'][-1][0]
            prior=next((p for p in reversed(past) if p['source'][-1][-1]<start),None)
            row['previous']=median(prior['gaps']) if prior else None
            yield row
            past.append(row)

def rate_x(steps,window,beat,previous):
    k=family(steps)
    d=[b-a for a,b in zip(steps,steps[1:])]
    return np.array([1.,*(k==q for q in FAMILIES),math.log(len(d)/3),
        sum(abs(x)>1 for x in d)/len(d),d[0]>0,d[-1]>0,
        sum(a*b<0 for a,b in zip(d,d[1:]))/len(d),
        clip(math.log(window/.85),-1.8,1.8),clip(math.log(beat/.68),-1.,1.),
        clip(math.log(previous/.15),-.9,.9) if previous else 0.,previous is None],float)

def shape_x(steps):
    """Zero-center within each gesture so a longer attack leaves less time."""
    d=[b-a for a,b in zip(steps,steps[1:])]
    k=family(steps)
    n=len(d);rows=[]
    for i,v in enumerate(d):
        before=d[i-1] if i else 0
        after=d[i+1] if i<n-1 else 0
        pos=i/max(1,n-1)
        rows.append([i==0,i==n-1,pos,4*pos*(1-pos),i%2,
            v>0,abs(v)>1,before*v<0,after*v<0,v==before,after==v,
            i>1 and steps[i+1]==steps[i-1],i>1 and steps[i+1]==steps[0],
            *[pos*(k==f) for f in FAMILIES],
            *[(i==n-1)*(k==f) for f in FAMILIES],
            *[(i==0)*(k==f) for f in FAMILIES]])
    x=np.asarray(rows,float)
    return x-x.mean(axis=0)

def _warp(v,n):
    if len(v)==n:return np.asarray(v,float)
    if n==1:return np.array([np.mean(v)])
    return np.interp(np.linspace(0,1,n),np.linspace(0,1,len(v)),v)

def _design(rows):
    x=np.stack([rate_x(r['steps'],r['window'],r['beat'],r['previous']) for r in rows])
    y=np.log([np.mean(r['gaps']) for r in rows])
    z=np.vstack([shape_x(r['steps']) for r in rows])
    logs=[np.log(r['gaps']) for r in rows]
    d=np.concatenate([g-g.mean() for g in logs])
    mult=np.repeat([len(g) for g in logs],[len(g) for g in logs])
    return x,y,z,d,mult

def solve(x,y,ridge,intercept=False):
    penalty=np.eye(x.shape[1])*ridge
    if intercept:penalty[0,0]=0.
    return np.linalg.solve(x.T@x+penalty,x.T@y)

def models(rows):
    x,y,z,d,m=_design(rows)
    count=z.shape[1]
    rates=[solve(x,y,v,True) for v in (1.,5.,20.,60.)]
    shapes=[np.pad(solve(z[:,:p]/np.sqrt(m[:,None]),d/np.sqrt(m),l),(0,count-p))
            for p in (5,13,count) for l in (1.,5.,20.,60.)]
    return rates,shapes

def choose(train):
    rf=[];sf=[]
    for w in (1,2,3):
        fitted=models([r for r in train if r['source'][0]!=w])
        x,y,z,d,m=_design([r for r in train if r['source'][0]==w])
        rf.append([float(np.mean((y-x@c)**2)**.5) for c in fitted[0]])
        sf.append([float(np.average((d-z@c)**2,weights=1/m)**.5) for c in fitted[1]])
    i=int(np.argmin(np.mean(rf,axis=0)))
    j=int(np.argmin(np.mean(sf,axis=0)))
    rates,shapes=models(train)
    return rates[i],shapes[j],dict(rate=rf,profile=sf,rate_index=i,profile_index=j)

def make(train):
    wr,ws,cv=choose(train)
    donors=defaultdict(list)
    for r in train:
        s=r['steps']
        lr=float(rate_x(s,r['window'],r['beat'],r['previous'])@wr)
        g=np.log(r['gaps'])
        x=g-g.mean()-shape_x(s)@ws
        donors[r['family']].append(dict(source=r['source'],n=len(s),up=s[1]>s[0],
            rate=round(math.log(np.mean(r['gaps']))-lr,7),change=np.round(x,7).tolist()))
    return dict(rate=wr.tolist(),profile=ws.tolist(),donors=donors),cv

@lru_cache(1)
def load():
    data=json.loads(WEIGHTS.read_text())
    return data

@lru_cache(1024)
def _pool(kind,n,up):
    rows=load()['donors'][kind]
    actors=Counter(r['source'][1] for r in rows)
    weights=[math.exp(-.74*abs(min(n,9)-r['n'])-.52*int(up!=r['up']))/
             math.sqrt(actors[r['source'][1]]) for r in rows]
    return rows,np.cumsum(weights)

def _prediction(data,s,window,beat,previous):
    mu=float(rate_x(s,window,beat,previous)@data['rate'])
    curve=shape_x(s)@data['profile']
    return mu,curve

def _norm(x):
    y=np.exp(x-np.max(x))
    return y/y.mean()

def shape(steps,gaps,rng,*,window,beat,previous=None,pace=1.,amount=1.):
    """One MIDI-backed speed proposal. The caller owns time and action limits.

    steps is the full diatonic contour, gaps the proposed inter-onset times
    in seconds. beat is seconds per quarter, previous the most recently
    played gesture's median spacing in seconds. Larger pace compresses the
    learned timing. amount blends in log time, with zero an exact bypass.
    The same donor contributes its overall speed and its whole trajectory.
    """
    s=list(map(int,steps));n=len(s)
    g=list(map(float,gaps))
    window=float(window);beat=float(beat);pace=float(pace);amount=float(amount)
    if n<2 or len(g)!=n-1:raise ValueError('Need one positive gap per step change')
    if not 0.<=amount<=1.:raise ValueError('amount must be between 0 and 1')
    if previous is not None:previous=float(previous)
    if not all(math.isfinite(t) and t>0 for t in g+[window,beat,pace]+([] if previous is None else [previous])):
        raise ValueError('Expected positive finite intervals and pace')
    kind=family(s)
    src=None;avg=sum(g)/len(g);mu=math.log(avg);extrapolated=False
    if amount:
        data=load()
        mu,curve=_prediction(data,s,window,beat,previous)
        rows,cdf=_pool(kind,n,s[1]>s[0])
        r=rows[min(len(rows)-1,int(cdf.searchsorted(rng.random()*cdf[-1])))]
        src=r['source']
        extrapolated=n>max(q['n'] for q in rows)
        sampled=_warp(r['change'],n-1)
        # Temper timing outliers, retaining measured short-long asymmetries.
        # No synthetic per-note jitter or independent donor splicing.
        rel=curve+.72*np.clip(sampled,-.68,.68)
        local=math.exp(mu+.63*clip(r['rate'],-.52,.52))/pace
        final=math.exp((1.-amount)*math.log(avg)+amount*math.log(local))
        progression=(1.-amount)*np.log(g)+amount*rel
        g=(final*_norm(progression)).tolist()
    return dict(gaps=g,source=src,family=kind,rate=len(g)/sum(g),extent=sum(g),first=g[0],last=g[-1],
                previous=previous,pace=pace,amount=amount,expected_spacing=math.exp(mu),
                longer_than_training=extrapolated)

def fit():
    rows=list(examples())
    train=[r for r in rows if r['source'][0]<=3]
    data,cv=make(train)
    WEIGHTS.write_text(json.dumps(data,allow_nan=False,separators=(',',':'))+'\n')
    load.cache_clear();_pool.cache_clear()
    return rows,cv


def baselines(train,kind,n):
    """Flat global spacing and family-specific spacing with mean profile."""
    members=[r for r in train if r['family']==kind]
    def mean(rows):return float(np.mean([np.mean(r['gaps']) for r in rows]))
    def contour(row):
        g=_warp(row['gaps'],n)
        return g/g.mean()
    return mean(train),mean(members),np.mean([contour(r) for r in members],axis=0)

def scores(test,train):
    data=load()
    flat={}
    out=[]
    for r in test:
        s=r['steps'];g=np.array(r['gaps']);kind=r['family'];n=len(g)
        if (kind,n) not in flat:flat[kind,n]=baselines(train,kind,n)
        global_mean,group_mean,group_profile=flat[kind,n]
        mu,curve=_prediction(data,s,r['window'],r['beat'],r['previous'])
        first,ignored=_prediction(data,s,r['window'],r['beat'],None)
        pred=np.array([global_mean,group_mean,math.exp(mu),math.exp(first)])
        relative=np.array([np.ones(n),group_profile,_norm(curve)])
        joint=relative*pred[:3,None]
        difference=relative-g/g.mean()
        out.append((kind,dict(
            spacing_ms=(1000*(pred-g.mean()))**2,
            rate_hz=(1./pred-1./g.mean())**2,
            intervals_ms=np.mean((1000*(joint-g))**2,axis=1),
            first_ms=(1000*(joint[:,0]-g[0]))**2,
            last_ms=(1000*(joint[:,-1]-g[-1]))**2,
            **(dict(profile=np.mean(difference**2,axis=1),
                first_relative=difference[:,0]**2,
                last_relative=difference[:,-1]**2,
                gradient=np.mean(np.diff(difference,axis=1)**2,axis=1)) if n>1 else {}))))
    def aggregate(values):
        per=defaultdict(list)
        for row in values:
            for k,v in row.items():per[k].append(v)
        return dict(n=len(values),profile_n=len(per.get('profile',[])),
                    **{k:np.sqrt(np.mean(v,axis=0)).tolist() for k,v in per.items()})
    return dict(all=aggregate([row for k,row in out]),by_family={f:aggregate([row for k,row in out if k==f]) for f in FAMILIES})

def _crps(y,x):
    # Mean marginal continuous ranked probability score over gesture positions.
    samples=np.sort(np.atleast_2d(x),axis=0)
    n=len(samples)
    rank=(2*np.arange(n)+1-n)/n
    return float(np.mean(abs(samples-y))-np.mean(samples*rank[:,None]))

def stochastic(test,train,seed):
    """Evaluate the actual unbounded timing sampler at neutral pace and full mix."""
    rng=np.random.default_rng(seed)
    rows=defaultdict(list)
    base={}
    for r in test:
        g=np.asarray(r['gaps']);n=len(g);k=r['family']
        if (k,n) not in base:base[k,n]=baselines(train,k,n)
        clock,group,curve=base[k,n]
        static=np.full(n,clock)
        family_mean=group*curve
        # Use a separate empirical baseline, sampling family trajectories
        # uniformly, with the same linear resampling to requested length.
        empirical=np.array([_warp(q['gaps'],n) for q in train if q['family']==k])
        draws=np.array([shape(r['steps'],static,rng,window=r['window'],beat=r['beat'],
                              previous=r['previous'])['gaps'] for _ in range(48)])
        methods=[static[None,:],family_mean[None,:],empirical,draws]
        rows['spacing_ms'].append([1000*_crps(g.mean(),z.mean(1,keepdims=True)) for z in methods])
        rows['intervals_ms'].append([1000*_crps(g,z) for z in methods])
        if n>1:rows['relative_shape'].append([_crps(g/g.mean(),z/z.mean(1,keepdims=True)) for z in methods])
    return {k:np.mean(v,axis=0).tolist() for k,v in rows.items()}

def controls():
    model=load()
    seen=set();donors=[]
    for family_name in FAMILIES:
        for q in model['donors'][family_name]:
            w,p,t,i,idx=q['source']
            assert w in (1,2,3)
            for j in idx:
                assert (w,p,t,j) not in seen
                seen.add((w,p,t,j))
            donors.append(q['source'])
    samples=[[1,0],[0,-1,0],[0,1,0,-1,0],[1,0,1,0,1,0],
             [0,1,0,1,0,1,0,-1,0],[1,2,3,4,5],[2,1,0,-1,-2,-3,-4,-5,-6],
             [1,3,2,3,1,0],[0,1]*6+[0]]
    count=0;checked=0
    rng=np.random.default_rng(1903)
    for s in samples:
        n=len(s)-1;g=[.112]*n
        for mix in (0,.25,.67,1):
            for recent in (None,.089,.14,.20):
                for pace in (.78,1.,1.27):
                    for _ in range(3):
                        v=shape(s,g,rng,window=1.7,beat=.68,previous=recent,amount=mix,pace=pace)
                        json.dumps(v,allow_nan=False)
                        assert len(v['gaps'])==n and min(v['gaps'])>0
                        assert abs(v['rate']*sum(v['gaps'])-n)<1.e-8
                        if not mix:assert g==v['gaps'] and v['source'] is None
                        else:
                            assert v['source'] in donors
                            if n>1:
                                assert np.ptp(v['gaps'])>1.e-8
                                checked+=1
                        count+=1
    s=samples[4]
    def paired(pace=1.,previous=.14,beat=.70):
        return shape(s,[.109]*(len(s)-1),np.random.default_rng(875),window=1.5,beat=beat,
                     previous=previous,pace=pace)
    assert paired()==paired()
    a,b=paired(.84),paired(1.17)
    assert a['source']==b['source'] and a['rate']<b['rate']
    assert np.allclose(np.array(a['gaps'])/a['extent'],np.array(b['gaps'])/b['extent'])
    a,b=paired(previous=.09),paired(previous=.18)
    assert a['source']==b['source'] and a['rate']>b['rate']
    assert paired(beat=.6)['gaps']!=paired(beat=.9)['gaps']
    return dict(trials=count,nonuniform_multigap_draws=checked,unique_training_attacks=len(seen),
                unique_donors=len(donors),earlier_median_seconds=[.09,.18],resulting_rates=[a['rate'],b['rate']],
                paired_pace_invariant_profile=True,example=paired())

def report():
    rows,cv=fit()
    train=[r for r in rows if r['source'][0]<=3]
    # Recheck each raw MIDI reference and ensure exclusion covers the full set.
    from trajectories import inputs
    _,_,midi=inputs()
    seen=set()
    for r in rows:
        w,p,t,_,ids=r['source']
        raw=midi[w,p,t]
        assert [round(raw[v][1]-raw[u][1],6) for u,v in zip(ids,ids[1:])]==r['gaps']
        for j in ids:
            assert (w,p,t,j) not in seen
            seen.add((w,p,t,j))
    doc=dict(source='ACoRD original performed MIDI. Train works 001–003, assess 004 and 005. Players recur across works. Each source is [work, player code, take, zero-based score position, original zero-based MIDI note indices in align.load_midi order].',
        extraction='Longest eligible window of each figura10 upper strand, followed by ornament11 local chains sharing no selected raw notes. The same key attack appears only once. These are contour proxies, not annotated ornaments. Filtering depends on the performed speed. Samples from the same players and takes are dependent.',
        families='A lean has two attacks. A bite returns after a neighbor. A trill begins with four alternating notes. A scale moves in one direction. A turn returns or finishes inside a figure of at least four attacks. Remaining trajectories are grouped as other.',
        training=dict(gestures=len(train),origin=Counter(r['origin'] for r in train),
                      by_family=Counter(r['family'] for r in train),players=len({r['source'][1] for r in train}),
                      longest_attacks=max(len(r['steps']) for r in train),
                      each_work=Counter(r['source'][0] for r in train)),
        estimator='Ridge regression on log mean interval and separately on centered log intervals. The local pulse is the median of up to six preceding verified bass periods, initially .7 seconds per quarter. Window is the written bass duration times that estimate. Previous spacing comes from the latest completed gesture in this take. Phrase speed uses family, step count, contour, window, pulse and earlier rhythm. Profile uses position, endpoints, parity and local direction changes.',
        selection='Minimum average validation RMSE across three leave-one-training-work-out folds. Penalties 1,5,20,60. Profile candidates use the first 5, then 13, then all 31 features, each crossed with those penalties. Every gesture contributes the same total shape weight, including zero shape error for single intervals in validation. Holdout profile errors exclude single intervals.',
        selection_cv=cv,
        columns=['flat','family','model'],
        point_metrics='Root mean square errors before stochastic sampling. Flat uses global mean seconds and equal spacing. Family uses mean seconds for that contour class and its average relative trajectory interpolated to length. Model uses conditional log predictions. For spacing_ms and rate_hz the fourth entry removes recent timing by marking it missing. Each gesture has equal weight. Profile divides each interval by the mean of its gesture, gradient measures changes of that ratio. First and last mean first and last inter-onset interval. They do not measure placement within a bass window or final release.',
        crps_columns=['flat','family','empirical_family','sampler'],
        crps_method='Mean marginal CRPS, lower is better. Empirical family uses all recorded contours in that class interpolated to target length. Sampler uses 48 draws with neutral pace and full strength. A sampled donor contributes 63% of its bounded log speed residual and 72% of its bounded log profile residual. These playback gains are design choices. User-specified pace, mixing, instrument limits, hand coordination and the rendered result lie outside this assessment.',
        holdout={},controls=controls())
    for w in (4,5):
        test=[r for r in rows if r['source'][0]==w]
        doc['holdout'][w]=dict(players=len({r['source'][1] for r in test}),
            has_previous=sum(r['previous'] is not None for r in test),
            point=scores(test,train),crps=stochastic(test,train,8590+w))
    REPORT.write_text(json.dumps(doc,indent=1,allow_nan=False)+'\n')
    for w,result in doc['holdout'].items():
        print(w,result['point']['all']['spacing_ms'],result['point']['all']['profile'],result['crps'])

if __name__=='__main__':
    import sys
    if '--test' in sys.argv:print(controls())
    else:report()
