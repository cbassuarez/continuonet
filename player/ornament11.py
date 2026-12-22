"""V11. ACoRD gesture onset and execution, in seconds.

The labels describe key patterns. The performances contain no manually
annotated ornament types. Motion never waits for a future keyboard event.
Run python3 -B ornament11.py to refit or --test for execution constraints.
"""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import json, math
import numpy as np

ROOT=Path(__file__).resolve().parent
WEIGHTS=ROOT/'models/ornament11.json'
REPORT=ROOT/'results/ornament11.json'
FAMILIES=('upper','lower','turn','trill','line')
FEATURES=('bias','log_time','long','accent','bass_register','bass_step','bass_same','cadential','recent')
MIN=.080

def family(steps):
    """The first nonzero step gives a short inflection's direction."""
    s=tuple(steps)
    rep=max((j for j in range(2,len(s)+1) if all(a==b for a,b in zip(s[:j],s[2:j]))),default=0)
    if rep>=4 and abs(s[1]-s[0])==1:return 'trill'
    if len(s)<=3 and (len(s)==2 or s[0]==s[-1]) and len(set(s))==2 and abs(s[0]-s[1])==1:
        return 'upper' if next((k for k in s if k),0)>0 else 'lower'
    if len(s)>=4 and min(s)<0<max(s) and s[-1]==0:return 'turn'
    return 'line'

def design(seconds,bass,next_bass,accent,cadential,recent):
    x=max(-2.3,min(1.9,math.log2(max(.10,seconds)/.72)))
    delta=None if next_bass is None else (next_bass-bass)%12
    return [1.,x,max(0.,x),float(bool(accent)),min(2.,max(-2.,(bass-48)/9)),
            float(delta in (1,2,10,11)),float(delta==0),float(bool(cadential)),float(bool(recent))]

@lru_cache(1)
def model():
    doc=json.loads(WEIGHTS.read_text())
    doc['play']=np.array(doc['play'])
    doc['kind']=np.array(doc['kind'])
    return doc

def softmax(z):
    t=np.exp(z-z.max(axis=-1,keepdims=True))
    return t/t.sum(axis=-1,keepdims=True)
def predict(seconds,bass=48,next_bass=None,accent=False,cadential=False,recent=False):
    """Occurrence per anchored, single-part bass segment and type given occurrence."""
    x=np.asarray(design(seconds,bass,next_bass,accent,cadential,recent))
    m=model()
    p=float(softmax(x@m['play'])[1])
    q=softmax(x@m['kind'])
    t=m['typical']
    return dict(play=p,prior=m['prior'],log_bias=math.log(p/(1-p))-math.log(t/(1-t)),
                families=dict(zip(FAMILIES,q.tolist())))

def shape_list(aux):
    q=[]
    for d in (1,-1):
        q.extend([(0,d,0), (0,d,0,-d,0), (0,d,0,d,0)])
        for n in (7,9,11,13):
            z=tuple(d*(j%2) for j in range(n))
            q.append(z)
            q.append(z[:-2]+(-d,0))
        if aux:
            q.extend([(d,0),(d,0,-d,0)])
            for n in (4,6,8,10,12):
                q.append(tuple(d*((j+1)%2) for j in range(n)))
    return tuple(q)

@lru_cache(None)
def _shapes(aux):return shape_list(aux)

def shapes(seconds,aux=False):
    """Additional contour vocabulary. Positive indices ascend diatonically."""
    return [s for s in _shapes(aux) if .084*(len(s)-1)+.090<=seconds]

def _length(seconds):
    return min(2,max(0,int(seconds>=.64)+int(seconds>=1.20)))

def weight(steps,seconds):
    """A smoothed relative weight for length given family and available time.

    Counts describe individual observed chains. Extra-long trills continue
    their terminal survival probability geometrically with a shorter-window
    discount. Extended contours are extrapolations, not additional examples.
    """
    n=len(steps);fam=family(steps)
    m=model()['lengths'][fam]
    p=m[_length(seconds)]
    y=p[min(len(p)-1,n)]
    if n>=len(p):y*=.61**(n+1-len(p))
    if fam=='trill' and n>5 and seconds>1.25:y*=1.+min(1.,(seconds-1.25)*1.9)
    if fam=='trill' and len(set(steps))>2:y*=.55
    return float(y)

def _connected(notes):
    """Resolve competing local release matches greedily, one predecessor per attack."""
    edges=[]
    for j,(m,a,b,idx) in enumerate(notes):
        for k in range(j+1,len(notes)):
            p,c,d,_=notes[k]
            if c-a>.58:break
            if not .045<=c-a or abs(p-m) not in (1,2,3,4):continue
            if not -min(.072,.62*(c-a))<=c-b<=min(.132,.67*(c-a)):continue
            if any(a+.035<e<c-.035 and abs(x-m)<=2 for x,e,u,_ in notes[j+1:k]):continue
            z=abs(c-b+.007)+.12*(c-a)+.012*abs(p-m)+.035*(abs(p-m)>2)
            edges.append((z,j,k))
    prev=set();nxt={}
    for _,j,k in sorted(edges):
        if k not in prev and j not in nxt:
            prev.add(k);nxt[j]=k
    for j in range(len(notes)):
        if j in prev or j not in nxt:continue
        q=[notes[j]]
        while j in nxt:j=nxt[j];q.append(notes[j])
        yield q

def _shape(notes,tones,start,end):
    """Take a single maximal connected figure at each location."""
    candidates=[]
    for chain in _connected(notes):
        for h in range(len(chain)-1):
            for size in range(2,min(16,len(chain)-h)+1):
                s=chain[h:h+size]
                p=[m for m,*_ in s]
                gaps=[b[1]-a[1] for a,b in zip(s,s[1:])]
                if size==2:
                    if not (p[0]%12 not in tones and p[-1]%12 in tones and abs(p[1]-p[0])<=2 and gaps[0]<=.165):continue
                if size>2 and (max(gaps[1:])>.265 or sum(gaps[1:])/(size-2)>.212):continue
                if not any(m%12 not in tones for m in p):continue
                if not any(start+.055<=t<end-.035 for m,t,b,_ in s[1:]):continue
                if any(tj-ti<.097 and pi==pj for i,(pi,ti,*_) in enumerate(s) for pj,tj,*_ in s[i+2:]):continue
                # Infer relative degrees only where semitone spans and
                # spellings are unambiguous within the chain.
                steps=[0]
                for x,y in zip(p,p[1:]):steps.append(steps[-1]+(1 if y>x else -1)*(1+int(abs(y-x)>2)))
                seen=sorted(set(zip(steps,p)))
                if any((b[0]-a[0])*(b[1]-a[1])<=0 for a,b in zip(seen,seen[1:])):continue
                if max(steps)-min(steps)>4 or min(abs(a-b) for a,b in zip(p,p[1:]))>2:continue
                home=0 if p[0]%12 in tones else next((k for k,u in enumerate(p) if u%12 in tones),None)
                if home is None:continue
                rel=[q-steps[home] for q in steps]
                kind=family(rel)
                if size==2 and kind=='line':continue
                if kind=='line' and size==3 and not all(abs(a-b)<=2 for a,b in zip(p,p[1:])):continue
                # Prefer one long local gesture to a cluster of bites
                # obtained by slicing that very gesture.
                priority=(size,kind!='line',p[-1]%12 in tones,-max(gaps[1:] or gaps))
                row=dict(kind=kind,steps=rel,indices=[v[-1] for v in s],
                         gaps=[round(v,6) for v in gaps],
                         releases=[round(b[1]-a[2],6) for a,b in zip(s,s[1:])],
                         start=round(max(0.,s[0][1]-start),6),window=round(end-start,6),
                         tail=round(min(end,s[-1][2])-s[-1][1],6))
                candidates.append((priority,row))
    if candidates:return max(candidates,key=lambda q:q[0])[1]

def examples():
    from trajectories import inputs
    from bisect import bisect_left
    scores,takes,midi=inputs()
    for take in takes:
        tag=(take['piece'],take['player'],take['take'])
        score=scores[tag[0]]
        groups=take['groups'];raw=midi[tag]
        times=[t for m,t,d in raw]
        present={(m,t) for m,t,_ in raw}
        anchor={(e['b'],g['t']) for e,g in zip(score,groups)}
        prior=None
        for j,(e,g,h) in enumerate(zip(score,groups,groups[1:])):
            t=g['t'];u=h['t'];b=e['b'];n=score[j+1]['b']
            if (b,t) not in present or (n,u) not in present or e['multi'] or e['do'] is None:continue
            if not .25<=u-t<=4.8 or abs(e['on']+e['d']-score[j+1]['on'])>1.e-5:continue
            inds=range(bisect_left(times,t-.040),bisect_left(times,u-.040))
            notes=[(m,a,a+d,k) for k in inds for m,a,d in (raw[k],)
                   if (m,a) not in anchor and m>=max(48,b+4) and d>=.016]
            tones=set(e['parts'][0]['tones'])|{b%12}
            result=_shape(notes,tones,t,u)
            if result:result.update(source=[*tag,j,result.pop('indices')])
            x=design(u-t,b,n,e['accent'],(n-b)%12==5,prior==j-1)
            yield (*tag,j,x,result)
            if result:prior=j

def _fit(X,y,k,cols,penalty):
    # Smooth rare directions and the unobserved family in sparse folds.
    x=X[:,:cols]
    counts=np.bincount(y,minlength=k)+.6
    w=np.zeros((cols,k));w[0]=np.log(counts/counts.sum())
    x=np.vstack([x,np.eye(cols)[0]])
    Y=np.vstack([np.eye(k)[y],np.full((1,k),.6)])
    mass=Y.sum(axis=1,keepdims=True)
    ridge=np.diag([.0]+[penalty]*(cols-1))
    for _ in range(12):
        p=softmax(x@w)
        g=x.T@(mass*p-Y)+ridge@w
        hess=np.empty((k-1,cols,k-1,cols))
        for a in range(k-1):
            for b in range(k-1):
                weight=mass[:,0]*p[:,a]*((a==b)-p[:,b])
                hess[a,:,b,:]=x.T@(x*weight[:,None])+(ridge if a==b else 0.)
        step=np.linalg.solve(hess.reshape((k-1)*cols,-1),g[:,:-1].T.ravel()).reshape(k-1,cols).T
        w[:,:-1]-=step
        if np.max(abs(step))<1e-6:break
    return np.pad(w,((0,X.shape[1]-cols),(0,0)))

def _fit_all(x,y,k):
    return np.array([_fit(x,y,k,1,1),_fit(x,y,k,3,6),_fit(x,y,k,len(FEATURES),18)])

def _loss(z,y):
    p=softmax(z)
    return -np.log(p[np.arange(len(y)),y].clip(1.e-12))

def _selector(data,which):
    xy=[(w,who,x,int(bool(d)) if which=='play' else FAMILIES.index(d['kind'])) for w,who,n,j,x,d in data if which=='play' or d]
    k=2 if which=='play' else len(FAMILIES)
    work,person,X,y=map(np.asarray,zip(*xy))
    scores=[]
    for h in (1,2,3):
        train=(work!=h)&(work<=3);test=work==h
        scores.append([_loss(X[test]@v,y[test]).mean() for v in _fit_all(X[train],y[train],k)])
    scores=np.asarray(scores)
    chosen=int(np.argmin(scores.mean(0)))
    train=work<=3
    candidates=_fit_all(X[train],y[train],k)
    report=dict(columns=['intercept','duration','context'],loow=scores.tolist(),selected=chosen,
                train=int(train.sum()),train_classes=np.bincount(y[train],minlength=k).tolist())
    for h in (4,5):
        test=work==h
        loss=np.stack([_loss(X[test]@v,y[test]) for v in candidates],axis=1)
        people=sorted(set(person[test]))
        diffs=[np.mean((loss[:,chosen]-loss[:,0])[person[test]==p]) for p in people]
        report[str(h)]=dict(n=int(test.sum()),counts=np.bincount(y[test],minlength=k).tolist(),
               nats=loss.mean(0).tolist(),player_count=len(people),
               better_players=int(sum(x<0 for x in diffs)))
    return candidates[chosen].tolist(),report

def _lengths(rows):
    # Hierarchical count smoothing across short, medium and long segments.
    sizes={}
    for kind in FAMILIES:
        pool=[(len(q['steps']),_length(q['window'])) for q in rows if q['kind']==kind]
        prior=np.bincount([min(n,8) for n,_ in pool],minlength=9).astype(float)
        prior[2:]+=.55
        prior/=prior.sum()
        sizes[kind]=[]
        for t in range(3):
            count=np.bincount([min(n,8) for n,u in pool if t==u],minlength=9)
            sizes[kind].append(((count+7*prior)/(count.sum()+7)).tolist())
    return sizes

def _supplements():
    # Supplemental ordered examples for turns and their inversion. Each raw
    # chain can contribute at most one, regardless of overlapping subwindows.
    import figura10 as f
    from trajectories import inputs
    scores,takes,records=inputs()
    saved=set()
    for q in sorted(f.examples(),key=lambda d:-len(d['steps'])):
        if q['work']>3 or family(q['steps'])!='turn' or q['chain'] in saved:continue
        if len(q['steps'])>6:continue
        saved.add(q['chain'])
        tag=(q['work'],q['player'],q['take'])
        raw=[records[tag][i] for i in q['raw']]
        yield dict(kind='turn',steps=list(q['steps']),
            source=[*tag,q['pos'],q['raw']],gaps=[round(b[1]-a[1],6) for a,b in zip(raw,raw[1:])],
            releases=[round(b[1]-a[1]-a[2],6) for a,b in zip(raw,raw[1:])],
            start=0,window=q['span'],tail=raw[-1][2],supplement=True)

def _direction(steps):
    return next((int(z>0)*2-1 for z in steps if z),0)

@lru_cache(4096)
def _pool(kind,n,sign,aux,bucket):
    rows=model()['donors'][kind]
    # A common player or one succession of similar takes should have
    # sublinear weight. Retain each donor's inseparable timing and releases.
    w=[]
    for q in rows:
        s=q['steps']
        z=1.*(sign!=_direction(s))+.40*abs(min(8,n)-len(s))
        z+=.83*(aux!=bool(s[0]))+.49*abs(math.log(max(.2,q['window'])/bucket))
        w.append(math.exp(-z)/math.sqrt(q['group']))
    return rows,np.cumsum(w)

def _warp(a,n):
    if len(a)==n:return np.array(a,dtype=float)
    if n==1:return np.array([a[0]])
    return np.interp(np.linspace(0,1,n),np.linspace(0,1,len(a)),a)

def _clamp_gaps(gaps,total):
    if gaps.sum()<=total:return gaps
    # Keep the slow/quick pattern while projecting onto the recovery limit.
    excess=gaps-MIN
    return MIN+excess*((total-MIN*len(gaps))/max(1.e-8,excess.sum()))

def execute(steps,seconds,rng,*,bind=False,pace=1.,recent=None,delay=None,final_pad=.085,profile='auto'):
    """Plan one contour, returning key times relative to this finger's first slot.

    steps are signed scale offsets from the principal, with the last pitch
    included. 0 starts on the principal. 1 starts on its upper auxiliary.
    seconds is the available time. pace > 1 is faster. recent supplies a
    previous list of inter-onset seconds or one typical pulse in seconds.
    delay is extra principal preparation, or a rest if auxiliary-first.
    Setting delay=0 removes extra preparation. bind reserves the last
    attack for the exact boundary, with a zero-duration placeholder there.
    An infeasible shape returns None before consuming a donor draw.
    """
    s=tuple(int(v) for v in steps);n=len(s)
    seconds=float(seconds);pace=float(pace)
    if profile not in ('auto','steady','arch','gather','relax'):raise ValueError('Unknown timing profile')
    if not math.isfinite(seconds) or not math.isfinite(pace) or pace<=0:raise ValueError('Expected finite seconds and positive pace')
    if n<2 or any(a==b for a,b in zip(s,s[1:])):return None
    aux=bool(s[0]);kind=family(s)
    pad=0. if bind else max(.055,float(final_pad))
    free=seconds-pad
    if free<MIN*(n-1)-1.e-9:return None
    bucket=round(min(4.,max(.25,seconds))*8)/8
    rows,cdf=_pool(kind,n,_direction(s),aux,bucket)
    q=rows[min(len(rows)-1,int(cdf.searchsorted(rng.random()*cdf[-1])))]
    source=np.array(q['gaps'])
    common=float(np.median(source[1:] if len(source)>1 else source))
    # Isolate preparation from the rapid oscillation. Interpolate the
    # measured phase envelope only over the active attacks.
    excess=max(0.,float(source[0])-max(1.4*common,.133))
    source[0]-=excess
    gaps=_warp(source,n-1)
    expected=float(np.median(gaps))
    if recent is not None:
        prior=np.atleast_1d(np.asarray(recent,float))
        prior=prior[np.isfinite(prior)&(prior>.034)&(prior<.37)]
        if len(prior):
            speed=float(np.median(prior))
            prior=np.clip(_warp(prior,n-1),.06,.25)
            gaps=.69*gaps+.31*prior*min(1.12,max(.88,expected/speed))
    if profile!='auto':
        phase=np.linspace(0,1,n-1)
        if profile=='gather':ratio=1.26-.52*phase
        elif profile=='relax':ratio=.76+.49*phase
        elif profile=='arch':ratio=1.19-.40*np.sin(np.pi*phase)
        else:ratio=np.ones(len(phase))
        gaps=.40*gaps+.60*max(.085,common)*ratio
    # Scale the whole gesture, preserving a donor's long/short alternation.
    # A faint asymmetric motor fluctuation prevents a frozen long extension.
    x=np.arange(n-1)
    phase=math.pi*rng.random()
    air=.021*np.sin(2.*math.pi*x/5.25+phase)+.025*(-1.)**x*np.sin(phase)
    gaps*=rng.uniform(.94,1.055)*(1.+air)/pace
    # Smooth floor for the fastest auxiliaries. A literal cut at .08 s
    # would make the final strokes of a gathering trill exactly equal.
    gaps=.080+.009*np.logaddexp(0,(gaps-.080)/.009)
    gaps=np.minimum(gaps,.170)
    gaps=_clamp_gaps(gaps,free)
    slack=max(0.,free-float(sum(gaps)))
    if bind:prep=slack
    elif delay is not None:prep=min(slack,max(0.,float(delay)))
    elif aux:prep=0.
    else:
        # Some examples place the whole gesture late on an already occupied
        # principal. Retain a blend of the donor's absolute and relative wait.
        wait=max(0.,q['start']-.040)+excess
        prep=min(slack,.65*wait+.35*min(.87,wait/max(.20,q['window']))*seconds)
    on=np.r_[0.,np.cumsum(gaps)]
    on[(0 if aux else 1):]+=prep
    if bind:on[-1]=seconds
    signed=_warp(q['releases'],n-1)
    # Physical attack model is nonlegato for adjacent fingers. Retain the
    # donor-specific separation when positive, minimize gaps on overlaps.
    rests=np.clip(signed+.007,.005,np.minimum(.041,.36*np.diff(on)))
    off=np.r_[on[1:]-rests,seconds]
    active=float(gaps.sum())
    return dict(steps=list(s),on=on.tolist(),off=off.tolist(),source=q['source'],
                family=kind,profile=profile,pace=pace,auxiliary_first=aux,
                delay=prep,rate=(n-1)/active,extent=active,motion=float(on[-1]-on[0]),
                gaps=gaps.tolist(),releases=rests.tolist(),terminal=seconds-float(on[-1]),
                extrapolated=n>max(len(d['steps']) for d in rows))

def train():
    data=list(examples());trainset=[q for w,p,n,i,x,q in data if w<=3 and q]
    play,play_eval=_selector(data,'play')
    kind,kind_eval=_selector(data,'kind')
    # Count any matching raw attack sequence once in this execution bank.
    pooled=[];seen=set()
    for q in trainset+list(_supplements()):
        src=q['source'];key=tuple(src[:3]+src[-1])
        if key not in seen:pooled.append(q)
        seen.add(key)
    actors=Counter((q['kind'],q['source'][1]) for q in pooled)
    donors={k:[] for k in FAMILIES}
    for d in pooled:
        d['group']=max(1,actors[(d['kind'],d['source'][1])])
        donors[d['kind']].append(d)
    base=np.array(kind_eval['train_classes'],float)+.6
    doc=dict(play=play,kind=kind,donors=donors,lengths=_lengths(trainset),
             typical=sum(play_eval['train_classes'][1:])/play_eval['train'],
             prior=dict(zip(FAMILIES,(base/base.sum()).tolist())))
    WEIGHTS.write_text(json.dumps(doc,separators=(',',':'),allow_nan=False))
    model.cache_clear();_pool.cache_clear()
    print('Occurrence',play_eval)
    print('Conditional shape',kind_eval)
    print('Donors', {k:len(v) for k,v in donors.items()})
    return data,play_eval,kind_eval

def _crps(observed,samples):
    # Marginal continuous ranked probability score, averaged over intervals.
    samples=np.sort(np.asarray(samples),axis=0)
    n=len(samples)
    coeff=(2*np.arange(n)+1-n)/n
    return float(np.mean(abs(samples-observed))-np.mean(samples*coeff[:,None]))

def timing_check(data,work):
    """Can the model time each already-observed shape on a new work?

    Conditioning inputs are the known degrees and full bass duration. There
    is no test-player tempo or observed ornament duration in the forecast.
    """
    rng=np.random.default_rng(80326+work)
    donors=[d for rows in model()['donors'].values() for d in rows]
    pool=np.concatenate([np.array(d['gaps']) for d in donors])
    center=np.median(pool)
    results=[];excluded=0
    for w,user,take,i,x,item in data:
        if w!=work or not item:continue
        s=item['steps'];seconds=item['window'];y=np.array(item['gaps'])
        # Only actual durations that accommodate the generated last hold.
        if seconds<.080*(len(s)-1)+.085:
            excluded+=1;continue
        n=len(s)-1
        same=min(abs(len(q['gaps'])-n) for q in donors)
        d=[q for q in donors if abs(len(q['gaps'])-n)==same]
        flat=np.full((1,n),min(center,(seconds-.085)/n))
        naive=np.array([_clamp_gaps(np.maximum(.08,_warp(q['gaps'],n)),seconds-.085) for q in d])
        played=[execute(s,seconds,rng) for _ in range(32)]
        pred=np.array([np.diff(r['on']) for r in played])
        observed=np.array([item['start']+sum(y)])
        scores=[_crps(y,q) for q in (flat,naive,pred)]
        arrival=_crps(observed,np.array([[k['on'][-1]] for k in played]))
        release=_crps(np.array(item['releases']),np.array([k['releases'] for k in played]))
        results.append((item['kind'],[*scores,arrival,release]))
    def tally(seq):
        return dict(n=len(seq),seconds=np.mean([m for k,m in seq],axis=0).tolist() if seq else None)
    return dict(excluded=excluded,all=tally(results),types={k:tally([x for x in results if x[0]==k]) for k in FAMILIES})

def training_ablation(data):
    """Use each of works 1, 2 and 3 as a validation fold for the timing bank.

    Retain paired draws when suppressing the principal preparation. On
    auxiliary-first figures no preparation is added by the default policy.
    The count baseline ignores direction, family, release and player.
    """
    m=model()
    full=m['donors']
    results={}
    try:
        for held in (1,2,3):
            train={k:[q.copy() for q in bank if q['source'][0]!=held] for k,bank in full.items()}
            for bank in train.values():
                counts=Counter(q['source'][1] for q in bank)
                for q in bank:q['group']=counts[q['source'][1]]
            m['donors']=train
            _pool.cache_clear()
            pool=[q for bank in train.values() for q in bank]
            rng=np.random.default_rng(80326+held)
            trials=[]
            for w,_,_,_,_,item in data:
                if w!=held or not item:continue
                s=item['steps'];seconds=item['window'];n=len(s)-1
                if seconds<MIN*n+.085 or not train[item['kind']]:continue
                nearest=min(abs(len(v['gaps'])-n) for v in pool)
                raw=[v for v in pool if abs(len(v['gaps'])-n)==nearest]
                baseline=np.array([_clamp_gaps(np.maximum(MIN,_warp(v['gaps'],n)),seconds-.085) for v in raw])
                played=[execute(s,seconds,rng) for _ in range(64)]
                generated=np.array([np.diff(v['on']) for v in played])
                omitted=generated.copy()
                if not s[0]:
                    omitted[:,0]-=np.array([v['delay'] for v in played])
                target=np.array(item['gaps'])
                scores=[_crps(target,arr) for arr in (baseline,omitted,(omitted+generated)/2,generated)]
                trials.append((item['kind'],scores))
            results[str(held)]={}
            for group in ('all','bites','trill'):
                scores=[v for k,v in trials if group=='all' or group==k or
                        (group=='bites' and k in ('upper','lower'))]
                results[str(held)][group]=dict(n=len(scores),crps=np.mean(scores,axis=0).tolist())
    finally:
        m['donors']=full
        _pool.cache_clear()
    macro={g:np.mean([fold[g]['crps'] for fold in results.values()],axis=0).tolist()
           for g in ('all','bites','trill')}
    return dict(columns=['contour_length_only','no_preparation','half_preparation','execution'],
                method='Leave one training work out of the timing bank. Mean gap CRPS in seconds, 64 paired draws for each eligible chain. Bites include two-attack leans. The macro average weights each work equally.',
                folds=results,macro=macro)

def check():
    m=model()
    p=predict(.95,50,55,True,True,False)
    assert 0<p['play']<1 and abs(sum(p['families'].values())-1)<1.e-7
    assert set(p['families'])==set(FAMILIES)
    assert family((0,1,0))=='upper' and family((-1,0))=='lower'
    assert family((0,-1,0,-1,0,1,0))=='trill'
    assert family((1,0,-1,0))=='turn' and family((0,-1,-2))=='line'
    assert family((1,0,1,0))=='trill'
    assert all(d['source'][0]<4 for rows in m['donors'].values() for d in rows)
    ids=[tuple(q['source'][:3]+q['source'][-1]) for rows in m['donors'].values() for q in rows]
    assert len(set(ids))==len(ids)
    rng=np.random.default_rng(813)
    n=0;mins=[1.,1.,1.]
    for seconds in (.25,.34,.40,.78,1.25,2.2,5.):
        for s in shapes(seconds,aux=True)+[(0,-1,-2),(0,1,2,0)]:
            for bind in [False,True]:
                for pace in (.72,1.,1.36):
                    q=execute(s,seconds,rng,bind=bind,pace=pace,recent=[.12,.088,.095])
                    if seconds<MIN*(len(s)-1)+(.0 if bind else .085)-1.e-8:
                        assert q is None;continue
                    assert q and q['steps']==list(s)
                    n+=1
                    t=q['on'];u=q['off']
                    assert abs(u[-1]-seconds)<1.e-7
                    if bind:assert abs(t[-1]-seconds)<1.e-7
                    else:assert u[-1]-t[-1]>=.084999
                    for j,y in enumerate(t[:-1]):
                        assert u[j]>y+.035 and u[j]<t[j+1]
                        mins[2]=min(mins[2],t[j+1]-y)
                        if j>0 or s[0]!=0:assert u[j]-y<=.17
                        for k in range(j+1,len(s)):
                            if s[j]!=s[k]:continue
                            mins[0]=min(mins[0],t[k]-t[j])
                            mins[1]=min(mins[1],t[k]-u[j])
                            assert t[k]-t[j]>=.146 and t[k]-u[j]>=.049
    assert execute((0,1,0,1,0),.2,rng) is None
    assert execute((0,0),1.,rng) is None
    trial=(0,1,0,1,0,1,0,-1,0)
    def one(**opts):return execute(trial,2.4,np.random.default_rng(336),**opts)
    assert one(pace=.8)['rate']<one(pace=1.15)['rate']
    a=one(delay=.3);b=one(delay=0)
    assert abs(a['on'][1]-b['on'][1]-.3)<1.e-7
    assert one()['on']==one()['on']
    profiles={kind:one(profile=kind)['gaps'] for kind in ('gather','relax','steady','arch','auto')}
    assert len(set(tuple(x) for x in profiles.values()))==5
    print('Execution tests',n, [round(q,4) for q in mins])
    return dict(generated=n,min_restrike=mins[0],min_reset=mins[1],min_gap=mins[2],
                example_steps=trial,phase_examples=profiles)

def report():
    data,onset,kind=train()
    raw=model()['donors']
    banks={}
    for k,v in raw.items():
        l=Counter(len(q['steps']) for q in v)
        banks[k]=dict(timing_donors=len(v),distinct_players=len(set(q['source'][1] for q in v)),
            lengths=dict(sorted(l.items())),median_gap=float(np.median([g for q in v for g in q['gaps']])),
            supplements=sum(bool(q.get('supplement')) for q in v))
    rep=dict(source='ACoRD original performance MIDI, works 001–003 fit. Work 004 and 005 held out. See SOURCES.md. Each donor identifies work, player code, take, zero-based score position and zero-based recorded note indices in align.load_midi order.',
       extraction='Eligible windows have consecutive bass anchors, one written figure group and 0.25–4.8 seconds of performed time. Direction and release constraints join neighboring keys in each window. At least one pitch falls outside the figured harmony. Only the longest eligible chain per window contributes to the classifiers. Same-beat movement, passing notes and mistakes can fit these labels.',
       families=FAMILIES,definitions='Upper or lower is a step into or away from the principal in a two-attack lean or three-attack bite. Trill starts with at least four alternating attacks. Turn visits both sides and lands at home. Line covers other short step chains.',
       model='Ridge categorical fits for onset and family, with feature set selected by mean leave-one-training-work-out log loss. Lower values are better. Cadential is a bass-motion proxy. Observed bass duration is available to the retrospective test. Online duration is the planned pulse. Repeated takes are dependent.',
       features=FEATURES,occurrence=onset,conditional_family=kind,donors=banks,
       timing_columns=['fixed_median_gap','contour_length_only','execution','final_attack','release_to_next'],
       timing='Mean marginal CRPS in seconds. The first three columns compare successive inter-onset gaps, including a held principal. The length-matched baseline uses donors of the same or nearest attack count with an 80 ms floor. Execution uses 32 draws per known test contour. The last two columns show absolute final attack placement and signed release gap separately. No final hold beyond the written interval is assumed.',
       training_ablation=training_ablation(data),external={w:timing_check(data,w) for w in (4,5)},
       limits='Proxy shapes are not named historical signs. Extra timing examples for turns use deduplicated chains across adjacent figures, only in works 001–003. The isolated occurrence fit is conservative for solo variation use. Selection among legal lengths, embellishment frequency, sustained starts, application of timing profiles and continuation past eight attacks are performance choices. Speeds are limited by the modeled key action. The generator uses interpolated timing patterns from measured examples. It cannot identify a player’s intended ornament.',
       constraints=check())
    REPORT.write_text(json.dumps(rep,indent=1,allow_nan=False))
    for w,r in rep['external'].items():print('Work',w,r['all'],'excluded',r['excluded'])

if __name__=='__main__':
    import sys
    if '--test' in sys.argv:check()
    else:report()
