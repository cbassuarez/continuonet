"""Upper-line timing and release in seconds. Run directly to fit and report."""
from pathlib import Path
from functools import lru_cache
from collections import Counter
import json, math, numpy as np
from rhythm import MOELANTS,fit_ridge

ROOT=Path(__file__).resolve().parent
MODEL=ROOT/'models/gait12.json'
REPORT=ROOT/'results/gait12.json'

def clip(x,a,b):return max(a,min(b,x))

def onset_features(d,e,accent):
    return [1.,float(bool(accent)),float(abs(d)<=2),clip(d/4,-1,1),
            float(d*e<0),float(d*e>0 and abs(e)<=2)]

def release_features(p,d,e,t):
    return [1.,float(d==0),float(0<abs(d)<=2),clip(d/4,-1,1),min(abs(d),7)/7,
            clip(math.log2(t/.32),-2,1.4),clip((p-65)/10,-2,2),
            float(e!=0 and d*e<0),float(0<abs(e)<=2 and d*e>0)]

def exposed_takes():
    """Collapse nearby chord attacks. Keep successive exposed upper keys."""
    import trajectories
    scores,takes,midi=trajectories.inputs()
    for take in takes:
        key=(take['piece'],take['player'],take['take'])
        anchors={(e['b'],u['t']) for e,u in zip(scores[key[0]],take['groups'])}
        groups=[]
        for m,t,g in midi[key]:
            if (m,t) in anchors or m<48 or g<.032:continue
            if not groups or t-groups[-1][0][1]>.058:groups.append([])
            groups[-1].append((m,t,g))
        exposed=[];live=[]
        for group in groups:
            p,a,g=max(group)
            live=[(m,t) for m,t in live if t>a+.035]
            exposed.append(None if any(m>p for m,t in live) else (p,a,g))
            live.extend((m,t+d) for m,t,d in group)
        yield key,exposed,scores[key[0]],take,midi[key]

def release_examples():
    for key,exposed,_,_,_ in exposed_takes():
        for i,(u,v) in enumerate(zip(exposed,exposed[1:])):
            if not u or not v:continue
            p,a,g=u;q,b,_=v;t=b-a
            if abs(p-q)>9 or not .095<=t<=.78:continue
            z=exposed[i+2] if i+2<len(exposed) else None
            e=z[0]-q if z and .095<=z[1]-b<=.78 and abs(z[0]-q)<=9 else 0
            y=clip(1.-g/t,0.,.70)
            yield key,i,release_features(p,q-p,e,t),y,t

def onset_examples():
    import pulse9
    for key,i,accent,bass,_,frac,line in pulse9.triples(range(1,6)):
        if line:
            y,d,e=line
            yield key,i,onset_features(d,e,accent),y-.5,1.

def connected():
    """Unwritten upper runs. Interpolate only between two verified bass keys."""
    from bisect import bisect_right
    for key,exposed,seq,take,raw in exposed_takes():
        marks={(m,t) for m,t,d in raw}
        times=[u['t'] for u in take['groups']]
        good=[(e['b'],t) in marks for e,t in zip(seq,times)]
        valid=[j for j,t in enumerate(times) if t is not None]
        if len(valid)<2:continue
        grid=np.interp(np.arange(len(times)),valid,[times[i] for i in valid]).tolist()
        def stamp(a):
            i=bisect_right(grid,a)-1
            if not 0<=i<len(seq)-1 or not (good[i] and good[i+1]):return None
            if grid[i+1]<=grid[i]+.12 or abs(seq[i]['on']+seq[i]['d']-seq[i+1]['on'])>1.e-5:return None
            return seq[i]['on']+seq[i]['d']*(a-grid[i])/(grid[i+1]-grid[i])
        for i,(u,v,z) in enumerate(zip(exposed,exposed[1:],exposed[2:])):
            if not u or not v or not z:continue
            p,a,g=u;r,b,h=v;w,c,_=z
            if not (.08<=b-a<=.64 and .08<=c-b<=.64 and 0<abs(r-p)<=4 and 0<abs(w-r)<=4 and p!=w):continue
            if not (-.045<=b-a-g<=.15 and -.045<=c-b-h<=.15):continue
            frac=(b-a)/(c-a)
            if not .28<frac<.72:continue
            q,s,j=map(stamp,(a,b,c))
            if None in (q,s,j):continue
            width=1. if j-q>=.75 else .5
            if abs(q/width-round(q/width))>.18 or abs((j-q)/width-1)>.20:continue
            yield key,i,onset_features(r-p,w-r,False),frac-.5,c-a

def run_head(pairs,runs):
    """Shrink the small connected sample toward written-bass-aligned pairs."""
    d,c=[np.array([(k[0],y) for k,i,x,y,t in values]) for values in (pairs,runs)]
    weights=[0.,.25,.5,.75,1.]
    def grade(w):
        r=c[(c[:,0]<=3)&(c[:,0]!=w),1].mean()
        b=d[(d[:,0]<=3)&(d[:,0]!=w),1].mean()
        y=c[c[:,0]==w,1]
        return [float(np.mean((y-(a*r+(1-a)*b))**2)**.5) for a in weights]
    loss=[grade(i) for i in (1,2,3)]
    chosen=int(np.argmin(np.mean(loss,axis=0)))
    y=c[c[:,0]<=3,1]
    beta=weights[chosen]
    intercept=beta*y.mean()+(1-beta)*d[d[:,0]<=3,1].mean()
    m=dict(w=[float(intercept)],beta=0.,noise=np.quantile(y-y.mean(),(np.arange(129)+.5)/129).tolist())
    report=dict(run_weights=weights,validation=loss,selected=chosen,train=Counter(k[0] for k,*_ in runs if k[0]<=3))
    for w in (4,5):
        z=c[c[:,0]==w,1]
        report[str(w)]=dict(n=len(z),fixed=float(np.mean(z**2)**.5),model=grade(w)[chosen],scores=grade(w))
    return m,report

def dataset(rows,step):
    """Features for the previous deviation always precede the current target."""
    recent={}
    data=[]
    for k,i,x,y,t in rows:
        row=recent.get((k,i-step))
        data.append((k,i,x,y,t,row))
        recent[k,i]=len(data)-1
    return data

def fit_head(data,is_release):
    x=np.array([r[2] for r in data])
    y=np.array([r[3] for r in data])
    work=np.array([r[0][0] for r in data])
    durations=np.array([r[4] for r in data])
    lag=np.array([r[5] if r[5]!=None else len(data) for r in data])
    def learn(train):
        # Adjacent residuals share a take. No residual crosses a work boundary.
        out=[]
        for columns,penalty in ((1,1),(len(x[0]),100),(len(x[0]),12)):
            w=np.zeros(x.shape[1])
            w[:columns]=fit_ridge(x[train,:columns],y[train],penalty)
            bias=x@w
            err=y-bias
            previous=np.r_[err,0][lag]
            beta=clip((err[train]@previous[train])/(previous[train]@previous[train]+(.8 if is_release else .04)),0,.55)
            out.append((w,0.,bias,err))
            out.append((w,beta,bias+beta*previous,err-beta*previous))
        return out
    def rmse(err):return float(np.mean(err**2)**.5)
    by_work={}
    for w in (1,2,3):
        if not (work==w).any():continue
        fits=learn((work!=w)&(work<=3))
        by_work[w]=[rmse(v[3][work==w]) for v in fits]
    chosen=int(np.argmin(np.mean(list(by_work.values()),axis=0)))
    train=work<=3
    fits=learn(train)
    w,beta,mean,resid=fits[chosen]
    # Stratified empirical quantiles of innovations rather than Gaussian noise.
    model=dict(w=w.tolist(),beta=float(beta),noise=np.quantile(resid[train],(np.arange(129)+.5)/129).tolist())
    report=dict(columns=['constant','constant_lag','ridge100','ridge100_lag','ridge12','ridge12_lag'],
                validation=by_work,selected=chosen,train=Counter(work[train].tolist()),beta=float(beta))
    for h in (4,5):
        hold=work==h
        idx=np.where(hold)[0]
        fixed=.1 if is_release else 0.
        z=dict(n=len(idx),players=len({data[i][0][1] for i in idx}),lagged=int((lag[hold]<len(data)).sum()),
               fixed=rmse(y[hold]-fixed),constant=rmse(fits[0][3][hold]),model=rmse(resid[hold]))
        if is_release:
            z['release_rmse_ms']={k:round(1000*rmse(err[hold]*durations[hold]),4)
                                 for k,err in [('fixed',y-fixed),('constant',fits[0][3]),('model',resid)]}
            for name,mask in [('carry',(x[:,8]>0)),('turn',(x[:,7]>0)),('step',(x[:,2]>0))]:
                ok=mask&hold
                if ok.any():z[name]=dict(n=int(ok.sum()),fixed=rmse(y[ok]-fixed),constant=rmse(fits[0][3][ok]),model=rmse(resid[ok]))
        report[str(h)]=z
    return model,report

def fit():
    pairs=list(onset_examples())
    pair,pt=fit_head(dataset(pairs,2),False)
    run,ct=run_head(pairs,list(connected()))
    rel,rt=fit_head(dataset(release_examples(),1),True)
    MODEL.write_text(json.dumps(dict(pair=pair,release=rel,run=run),allow_nan=False,indent=1)+'\n')
    load.cache_clear()
    return pt,rt,ct

@lru_cache(1)
def load():return json.loads(MODEL.read_text())

def _prior(position,width,bpm,meter,strong,pref,slope):
    """The external prior supplies its own mean and meter effects."""
    mm=.5*bpm/width
    ratio=float(np.interp(mm,MOELANTS['half_bar_mm'],MOELANTS['ratio']))
    if width==1. and meter==4:
        ratio+=MOELANTS['quarter_position'][round(position)%4]-1.63
    else:
        ratio+=.135 if strong else -.123 if width<1 and abs(position-round(position))>.1 else -.045
    ratio+=pref+slope*clip((mm-60.)/20.,-1.,1.)
    return ratio/(1.+ratio)

def _draw(rng,model):
    return model['noise'][int(rng.random()*len(model['noise']))]

def _mean(model,x):
    return sum(w*v for w,v in zip(model['w'],x))

def phrase(on,keys,span,rng,*,bind=False,timing='auto',feel=False,last=None,bpm=85,meter=3,beat=0,accent=False):
    """Interpret a proposed single line, in seconds. Return None if infeasible.

    The caller supplies the effective tempo, with beat in quarters, and
    commits state only for accepted lines. A bound terminal is a placeholder
    with zero duration at span. An unbound line's last key lifts at span.
    Pairs are [i,i+1] and never shift either endpoint. Nonbinary, dotted
    and off-grid material keeps its attacks. Releases still depend on touch.
    """
    if timing not in ('straight','micro','auto','inegal'):raise ValueError(timing)
    a=list(map(float,on));keys=list(map(int,keys));n=len(a);span=float(span)
    bpm=float(bpm);meter=float(meter);beat=float(beat)
    if n!=len(keys) or not n or min(span,bpm,meter)<=0:return None
    if not all(map(math.isfinite,a+[span,bpm,meter,beat])):return None
    if abs(a[0])>1.e-6:return None
    if bind:
        if abs(a[-1]-span)>1.e-6:return None
        a[-1]=span
    elif a[-1]>=span:return None
    if any(v<=u for u,v in zip(a,a[1:])):return None
    learned=load()
    rm=learned['release']
    previous=last or {}
    pref=float(previous['preference']) if 'preference' in previous else float(rng.uniform(-.17,.17))
    slope=float(previous['slope']) if 'slope' in previous else float(rng.uniform(-.06,.06))
    active=bool(timing=='inegal' or (timing=='auto' and feel))
    micro=timing!='straight'
    pairs=[];changed=unequal=eligible=0
    residual=float(previous.get('residual',0.))
    release=float(previous.get('release',0.))
    nominal=a if bind else a+[span]
    play=list(a)
    end_index=0
    for i in range(len(nominal)-2):
        u,v,z=nominal[i:i+3]
        position=beat+u*bpm/60.
        length=z-u
        width=length*bpm/60.
        # Only complete, metrically aligned pairs in eighth or sixteenth notes.
        if abs(2*v-u-z)>1.e-5 or i<end_index:continue
        w=1. if abs(width-1.)<1.e-4 else .5 if abs(width-.5)<1.e-4 else None
        if not w or abs(position/w-round(position/w))>1.e-4:continue
        if i!=end_index:residual=0.
        end_index=i+2
        strong=bool((accent and i==0) or abs(position/meter-round(position/meter))<1.e-5)
        d=keys[i+1]-keys[i];e=keys[i+2]-keys[i+1] if i+2<n else 0
        head='run' if 0<abs(d)<=4 and 0<abs(e)<=4 and d+e!=0 else 'pair'
        pm=learned[head]
        can=0<abs(d)<=2 and bpm/w<=260.
        eligible+=int(can)
        shift=active and can
        center=.5+_mean(pm,onset_features(d,e,strong))
        if shift:center=_prior(position,w,bpm,meter,strong,pref,slope)
        fraction=.5
        if micro:
            noise=.5*clip(_draw(rng,pm),-.085,.085)
            proposal=center+pm['beta']*residual+noise
            lower=(.148 if d==0 else .081)/length
            upper=1.-(.148 if i+2<n and e==0 else .081)/length
            if upper<lower-1.e-9:
                if min(v-u,z-v)<.08-1.e-9:return None
            else:
                floor=.522 if shift and upper>=.522 else .39
                fraction=clip(proposal,max(lower,floor),min(.729 if shift else .61,upper))
                if fraction>upper+1.e-8 or fraction<lower-1.e-8:fraction=.5
            play[i+1]=u+fraction*length
        residual=fraction-center if micro else 0.
        is_unequal=bool(shift and fraction>.5)
        changed+=int(abs(fraction-.5)>1.e-6);unequal+=int(is_unequal)
        pairs.append(dict(i=i,start=u,end=z,head=head,fraction=fraction,eligible=can,unequal=is_unequal))
    seen={}
    off=[]
    for i,(p,t) in enumerate(zip(keys,play)):
        if p in seen:
            j=seen[p]
            if t-play[j]<.146-1.e-10:return None
            off[j]=min(off[j],t-.050)
            if off[j]-play[j]<.035:return None
        seen[p]=i
        if i==n-1:
            off.append(span);break
        gap=play[i+1]-t
        if gap<.080-1.e-10:return None
        d=keys[i+1]-p;e=keys[i+2]-keys[i+1] if i+2<n else 0
        baseline=_mean(rm,release_features(p,d,e,gap))
        if micro:
            # Measured residuals include hand changes and score rests.
            # Attenuate them for one moving finger line.
            lift=clip(baseline+rm['beta']*release+.55*_draw(rng,rm),.025,.45)
        else:lift=.10
        break_time=clip(gap*lift,.004,min(.15,gap-.037))
        if d==0:break_time=max(.050,break_time)
        release=(break_time/gap-baseline) if micro else 0.
        off.append(play[i+1]-break_time)
    return dict(on=play,off=off,pairs=pairs,eligible=eligible,moved=changed,unequal=unequal,
                state=dict(feel=active,preference=pref,slope=slope,residual=residual,release=release),
                timing=timing)

def controls():
    rng=np.random.default_rng(2306)
    counts=Counter();mins=[2.,2.,2.];ratios={}
    target=[60,62,64,65,64,62,60,59,57]
    for mode in ('straight','micro','inegal','auto'):
        for bpm in (80,120,160):
            observed=[]
            for meters in (3,4):
                for bound in (True,False):
                    for density in (2,4):
                        unit=60./(density*bpm)
                        keys=target if bound else target[:-1]
                        y=[i*unit for i in range(len(keys))]
                        for flag in (False,True):
                            for rep in range(12):
                                q=phrase(y,keys,unit*8,rng,bind=bound,timing=mode,feel=flag,bpm=bpm,meter=meters)
                                assert q and q['off'][-1]==8*unit and len(q['off'])==len(y)==len(q['on'])
                                assert q['on'][::2]==y[::2]
                                if mode=='straight':assert q['on']==y
                                if mode=='inegal' and density==2 and meters==4:
                                    observed.extend(k['fraction']/(1.-k['fraction']) for k in q['pairs'])
                                expected=(mode=='inegal' or (mode=='auto' and flag)) and (density==2 or bpm<=130)
                                assert q['unequal']==(4 if expected else 0)
                                counts['lines']+=1
                                counts['inegal']+=q['unequal']
                                counts['altered']+=q['moved']
                                for j,t in enumerate(q['on'][:-1]):
                                    u=q['off'][j]
                                    assert t+.034<u<q['on'][j+1]
                                    mins[0]=min(mins[0],q['on'][j+1]-t)
                                    for k in range(j+1,len(keys)):
                                        if keys[k]==keys[j]:
                                            mins[1]=min(mins[1],q['on'][k]-t)
                                            mins[2]=min(mins[2],q['on'][k]-u)
            if observed:ratios[bpm]=float(np.mean(observed))
    assert min(mins[0]-.08,mins[1]-.146,mins[2]-.049)>=-1.e-9
    for y in ([0,.75,1],[0,1./3,2./3,1],[0,.25,.75,1],[0,.5,1]):
        q=phrase(y,target[:len(y)],1.,rng,bind=True,timing='inegal',bpm=60,beat=.25 if len(y)==3 and y[1]==.5 else 0.)
        assert q and q['on']==list(y) and q['moved']==0 and q['unequal']==0
    q=phrase([0,.5,1],[60,67,72],1,rng,bind=True,timing='inegal',bpm=60)
    assert q and not q['unequal']
    assert phrase([0,.073,.4],[60,62,64],.4,rng,bind=True) is None
    assert phrase([0,.12,.4],[60,60,64],.4,rng,bind=True) is None
    q=phrase([0,.16,.32],[60,60,60],.32,rng,bind=True)
    assert q and all(u-t>=.049 for u,t in zip(q['on'][1:],q['off']))
    def sample(**opts):
        return phrase([0,.25,.5,.75,1],target[:5],1,np.random.default_rng(816),bind=True,bpm=120,**opts)
    p=sample(timing='inegal')
    assert p==sample(timing='inegal')
    state=json.loads(json.dumps(p['state']))
    first=sample(timing='micro',last=dict(state,release=-.22))
    second=sample(timing='micro',last=dict(state,release=.22))
    assert first['on']==second['on'] and first['off'][0]>second['off'][0]
    assert first['state']['preference']==state['preference']
    assert sample(timing='auto',feel=True)['on']==p['on']
    return dict(counts=counts,inegal_ratio_4_4=ratios,min_interval=mins[0],min_restrike=mins[1],
                min_lift_before_repeat=mins[2],explicit_restrike_test=True,unmodified_nonbinary=True,
                held_release_counterfactual=[first['off'][0],second['off'][0]],example=p)

def report():
    pair,rel,run=fit()
    doc=dict(source='ACoRD performed MIDI. Train on works 001–003. Report works 004 and 005 separately. The same performers recur across works. Some pair, run and release samples can share notes.',
        measured_pairs='Upper attacks exposed near three consecutive equal short bass anchors, following pulse9.triples. Both observed midpoint fractions must fall in the central bands. Work 002 has no eligible written pairs. Upper durations are not notated.',
        measured_runs='Triples of successive exposed upper keys, non-returning intervals up to four semitones, near-connected releases. Interpolate beat position between verified bass anchors. Accept approximate half-quarter or quarter windows starting near their grid. Retain middle fractions .28–.72. These may include written unequal values or other figures.',
        measured_releases='Highest MIDI key in a 58 ms cluster, excluding matched bass anchors, masked attacks, keys below C3 and durations under 32 ms. Keep successive visible attacks 95–780 ms apart and within nine semitones. Target is the fraction of the interval silent after key release, clipped to 0–0.70. Voice switches and rests remain possible.',
        selection='Minimum mean leave-one-training-work-out RMSE selects a ridge term and whether to condition on a previous adjacent residual in the same take. Run estimates shrink toward the pair mean. Candidate indexes start at zero.',
        evaluation='RMSE in interval fractions for conditional means before stochastic rendering or prior. For the release lag use only the preceding measured residual. Absolute release error in ms uses each actual interval. Fixed baselines are an even midpoint and a 90 percent key gate. The fixed gate can win on subsets and the constant release estimate wins in ms on both works. These scores measure proxy prediction only.',
        application='Playback uses empirical residual quantiles at reduced amplitude with key-action limits. A non-returning two-step path with intervals up to four semitones uses the run distribution. Meter-specific inequality is a separate optional prior. No historical style labels are inferred. Only release memory was supported by model selection. Preference and tempo slope are persistent performance settings.',
        prior=MOELANTS,pair=pair,release=rel,run=run,controls=controls())
    REPORT.write_text(json.dumps(doc,indent=1,allow_nan=False)+'\n')
    return doc['controls']

if __name__=='__main__':
    import sys
    print((controls() if '--test' in sys.argv else report())['counts'])
