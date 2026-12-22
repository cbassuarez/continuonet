"""Causal pulse, expressive midpoint deviations, and an optional inequality prior.

The empirical observations come from the released ACoRD MIDI files. They are
not labeled examples of notes inégales. The separate French prior uses the
published aggregate measurements in Moelants (2011), pp. 452–454.
"""
from functools import lru_cache
from pathlib import Path
import json, math
import numpy as np

ROOT=Path(__file__).resolve().parent
MODEL=ROOT/'models/rhythm.json'
REPORT=ROOT/'results/rhythm-fit.json'
MOELANTS=dict(source='https://biblio.ugent.be/publication/2913928',
    paper='https://backoffice.biblio.ugent.be/download/2913928/6774376',
    study='D. Moelants (2011). The performance of notes inégales, Music Perception 28(5), 449–459. See 452–454.',
    half_bar_mm=[40,60,80],ratio=[1.68,1.61,1.60],quarter_position=[1.76,1.49,1.79,1.51],
    individual_mean_range=[1.33,1.89],
    scope='Aggregate observations from French gavotte eighth notes. A held preference, transfer to other meters and shorter pairs, eligibility criteria and frequency are modeling choices.')

def features(previous,x):
    # Missing history means no local pulse displacement. Process lengths
    # and accents as written. Do not read future donor or played attacks.
    return [1.,previous*10.,x[0],x[1]*2.,x[2]*2.,x[3],x[5],x[7],x[15],x[19]]

def examples(pieces):
    from trajectories import inputs,state
    scores,takes,midi=inputs()
    contexts=[];targets=[];pairs=[];high=[];num=0
    for r in takes:
        k=r['piece']
        if k not in pieces:continue
        num+=1
        seq,g=scores[k],r['groups']
        # Every anchor must be an actual written-key MIDI attack.
        raw=midi[k,r['player'],r['take']]
        attacks={(m,t):d for m,t,d in raw}
        anchors={(e['b'],u['t']) for e,u in zip(seq,g)}
        periods={}
        for i,(e,a,b) in enumerate(zip(seq,g,g[1:])):
            if (e['b'],a['t']) not in attacks or (seq[i+1]['b'],b['t']) not in attacks:continue
            d=b['t']-a['t']
            if e['do'] is None or not .115<d<5:continue
            periods[i]=d/e['d']
        if not periods:continue
        center=float(np.median(list(periods.values())))
        z={i:max(-.23,min(.23,math.log(v/center))) for i,v in periods.items()}
        prev=None
        for i,value in z.items():
            e=seq[i]
            contexts.append(features(z.get(i-1,0.),state(seq,i)))
            targets.append(value)
            # Midpoint of pairs of equally notated short bass values.
            d=e['d']
            if (i+1 in z and d<=.5 and d==seq[i+1]['d']
                and abs(e['on']/(2*d)-round(e['on']/(2*d)))<1e-5):
                mid=periods[i]/(periods[i]+periods[i+1])
                if .35<mid<.65:
                    last=0 if not prev or prev[0]!=i else prev[1]-.5
                    pairs.append((mid, last, e['accent'],int(abs(e['do']) in (1,2))))
                    prev=i+2,mid
        # Candidate upper strand timing. Require a connected step leading
        # to a second step or skip, no same-pitch trill, no rolled overlap.
        notes=sorted((a,m,a+d) for m,a,d in raw if (m,a) not in anchors and d>=.035)
        for j,(t,n,end) in enumerate(notes):
            nxt=[q for q in notes[j+1:j+15] if .12<=q[0]-t<=.52 and 0<abs(q[1]-n)<=2
                 and -.035<q[0]-end<.09]
            if len(nxt)!=1:continue
            a,m,u=nxt[0]
            following=[q for q in notes[j+2:j+23] if .12<=q[0]-a<=.52 and 0<abs(q[1]-m)<=3
                       and q[1]!=n and -.035<q[0]-u<.09]
            if len(following)!=1:continue
            b=following[0][0]
            if min(abs((b-t)/center-v)/v for v in (.5,1.))>.17:continue
            frac=(a-t)/(b-t)
            if .36<frac<.64:high.append(frac)
    return np.asarray(contexts),np.asarray(targets),np.asarray(pairs),np.asarray(high),num

def fit_ridge(x,y,lam):
    p=np.eye(x.shape[1])*lam;p[0,0]=0
    return np.linalg.solve(x.T@x+p,x.T@y)

def fit():
    x,y,p,h,n=examples((1,2,3))
    beta=fit_ridge(x,y,90.)
    base=fit_ridge(np.delete(x,1,axis=1),y,90.)
    err=y-x@beta
    # Resample from a measured donor after removing the conditional
    # expectation for current score features. No residual noise generator.
    donor_scale=float(np.std(err)/np.std(y))
    design=np.c_[np.ones(len(p)),p[:,1]*20,p[:,2:]]
    b=fit_ridge(design,p[:,0]-.5,55.)
    residual=p[:,0]-.5-design@b
    treble=h-h.mean() if len(h) else []
    # Keep source and application distinct. Upper movements can include
    # unequal written values. Use these only as a small residual component.
    data=dict(pulse=beta.tolist(),baseline=base.tolist(),donor_scale=donor_scale,
              midpoint=b.tolist(),errors=np.round(residual,7).tolist(),
              melody=np.round(treble,7).tolist(),source=MOELANTS)
    MODEL.write_text(json.dumps(data,indent=1))
    _load.cache_clear()
    def report(z):
        xx,yy,pp,hh,count=z
        xx0=np.delete(xx,1,axis=1)
        def rmse(a):return float(np.sqrt(np.mean(np.square(a))))
        prediction=xx@beta
        return dict(takes=count,pulse_intervals=len(yy),
            pulse_log_period_rmse=dict(at_score_tempo=rmse(yy),score_context=rmse(yy-xx0@base),
                last_bass=rmse(yy-xx[:,1]/10),score_and_last_bass=rmse(yy-prediction)),
            written_pairs=len(pp),connected_upper_candidates=len(hh),
            pair_quantiles=np.quantile(pp[:,0],[.1,.5,.9]).tolist(),
            midpoint_rmse=dict(equal=rmse(pp[:,0]-.5),context=rmse(pp[:,0]-.5-np.c_[np.ones(len(pp)),pp[:,1]*20,pp[:,2:]]@b)))
    result=dict(training_001_003=report((x,y,p,h,n)),holdout_004=report(examples((4,))),
                holdout_005=report(examples((5,))),french_prior=MOELANTS,
                interpretation='One-step expected log period relative to the take median, with observed previous timing. Midpoints are estimated from written bass pairs. Whole takes are distinct, players are shared between works. Only the explicit style prior uses French inequality measurements.')
    result['controls']=controls()
    REPORT.write_text(json.dumps(result,indent=1))
    return result

@lru_cache(None)
def _load():
    return json.loads(MODEL.read_text())

def pulse(dev,dv,x):
    """Return performed log period. dv is a freshly sampled measured deviation."""
    data=_load()
    context=features(dev,x)
    mean=sum(float(u)*v for u,v in zip(context,data['pulse']))
    fitted=sum(float(u)*v for u,v in zip(context[:1]+context[2:],data['baseline']))
    innovation=data['donor_scale']*(dv-fitted)
    # Attenuate independent donor jumps between performers. Keep local drift.
    return max(-.155,min(.155,float(mean+.57*innovation)))

def shape(line,quarters,bpm,rng,mode='auto',meter=3,previous=None,boundaries=()):
    """Apply one beat-preserving map to an entire monophonic unornamented line.

    Pass the previous diagnostics to carry the interpretation across a repeat.
    The straight condition is exactly quantized. 'micro' keeps measured
    midpoint errors alone. 'inegal' adds the French prior to eligible pairs.
    'auto' chooses a single tendency for this pass with persistence across passes.
    """
    if mode not in ('straight','micro','auto','inegal'):raise ValueError('Unknown timing mode '+str(mode))
    if bpm<=0 or quarters<=0 or meter<=0:raise ValueError('Positive tempo and lengths required')
    data=_load()
    prior=data['source']
    last=previous or {}
    # Persistent preference in ratio units. Individual tempo slopes varied
    # in the experiment. These random effects are hypotheses, not player IDs.
    pref=last['preference'] if 'preference' in last else float(rng.uniform(-.17,.17))
    slope=last['slope'] if 'slope' in last else float(rng.uniform(-.06,.06))
    auto_p=.24 if not previous else (.75 if last.get('feel') else .14)
    feel=mode=='inegal' or (mode=='auto' and rng.random()<auto_p)
    diag=dict(mode=mode,feel=feel,preference=pref,slope=slope,pairs=[],eligible=0,unequal=0,moved=0)
    if not line:return [],diag
    line=[tuple(row) for row in line]
    guard=sorted(set(float(x) for x in boundaries))
    out=list(line)
    prev=last.get('residual',0.)
    for j,(a,b,p) in enumerate(line[:-1]):
        c,d,q=line[j+1]
        width=2*(c-a)
        if not (abs(width-1.)<1e-6 or abs(width-.5)<1e-6):continue
        if abs(a/width-round(a/width))>1e-6:continue
        edge=a+width
        if edge>quarters+1e-6:continue
        if any(a+1e-6<u<edge-1e-6 for u in guard):continue
        # Only binary subdivisions. Keep syncopation, ties, notated
        # dotted rhythms, tuplets and interrupted gestures untouched.
        if j+2<len(line) and line[j+2][0]<edge-1e-6:continue
        if b>c+1e-6 or d>edge+1e-6 or min(b-a,d-c)<.29*width:continue
        step=0<abs(p-q)<=2
        strong=abs(a%meter)<1e-6
        can=step and bpm/width<=260
        uneven=bool(can and feel)
        diag['eligible']+=int(can)
        alpha=data['midpoint']
        bias=alpha[0]+alpha[1]*20*prev+alpha[2]*strong+alpha[3]*step
        err=data['errors'][int(rng.integers(len(data['errors'])))]
        if step and data['melody']:
            err=.78*err+.22*data['melody'][int(rng.integers(len(data['melody'])))]
        prev=float(np.clip(bias+err,-.062,.062))
        fraction=.5
        if uneven:
            mm=.5*bpm/width
            ratio=float(np.interp(mm,prior['half_bar_mm'],prior['ratio']))
            if width==1 and meter==4:position=prior['quarter_position'][int(a)%4]-1.63
            else:position=(.135 if strong else -.123 if width<1 and abs(a-round(a))>.1 else -.045)
            ratio+=pref+slope*max(-1,min(1,(mm-60)/20))+position
            fraction=ratio/(1+ratio)
        if mode!='straight':
            safe=max(.50,min(.729,1-.114*bpm/(60*width)))
            floor=.522 if uneven and safe>=.522 else 1-safe
            fraction=max(floor,min(safe,fraction+.58*prev))
            uneven=uneven and fraction>.5
            # Same continuous piecewise-linear map for note starts and
            # releases. Do not shift any integer beat or the next pair.
            mid=a+width*fraction
            out[j]=(a,min(mid,a+(b-a)*2*fraction),p)
            out[j+1]=(mid,min(edge,mid+(d-c)*2*(1-fraction)),q)
        diag['pairs'].append([float(a),float(width),float(fraction),bool(step),bool(uneven)])
        diag['unequal']+=int(uneven)
        diag['moved']+=int(abs(fraction-.5)>1e-6)
    diag['residual']=float(prev)
    return out,diag

def controls():
    base=[(i*.5,(i+1)*.5,60+(i%4)*2) for i in range(24)]
    out={}
    for mode in ('straight','micro','auto','inegal'):
        rng=np.random.default_rng(764);ratios=[];phases=[]
        for bpm in (80,120,160):
            acc=[]
            for _ in range(100):
                shaped,d=shape(base,12.,bpm,rng,mode,4)
                assert all(abs(q[0]-t)<1e-9 and abs(shaped[2*t+1][1]-t-1)<1e-9 for t,q in enumerate(shaped[::2]))
                if mode=='straight':assert shaped==base
                for a,w,f,s,u in d['pairs']:
                    acc.append(f/(1-f));phases.append(f)
                if mode!='auto':assert d['unequal']==(12 if mode=='inegal' else 0)
            ratios.append(float(np.mean(acc)))
        out[mode]=dict(mean_ratio_at_80_120_160=ratios,phase_quantiles=np.quantile(phases,[.1,.5,.9]).tolist())
    assert shape(base,12.,90,rng,'inegal',4,boundaries=[i*.5 for i in range(24)])[0]==base
    leaps=[(0.,.5,60),(.5,1.,68)]
    assert shape(leaps,1.,90,rng,'inegal',4)[1]['unequal']==0
    # An eighth followed by a short ornamental subdivision is not
    # an equal-note pair. Keep all its onsets and releases unchanged.
    ornament=[(0.,.5,60),(.5,.625,62),(.625,.75,60),(.75,.875,62),(.875,1.,60)]
    assert shape(ornament,1.,90,rng,'inegal',4)[0]==ornament
    assert max(abs(a-b) for a,b in zip(out['inegal']['mean_ratio_at_80_120_160'],MOELANTS['ratio']))<.075
    assert out['straight']['phase_quantiles']==[.5,.5,.5]
    out['scope']='Only the score-line map. Final MIDI pitches and onsets after fingering constraints require a separate check.'
    out['unchanged_pair_boundaries']=14400
    out['protected_midpoints_unchanged']=True
    out['ornament_unchanged']=True
    out['leaps_receive_no_inequality_prior']=True
    return out

if __name__=='__main__':
    print(json.dumps(fit(),indent=1))
