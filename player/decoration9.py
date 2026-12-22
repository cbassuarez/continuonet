"""Estimate a late upper step after a harmonic onset from ACoRD MIDI.
The binary target is a measurable proxy for discretionary upper motion.
It is not a named ornament and does not encode a listener preference.
"""
import json,math
from pathlib import Path
from functools import lru_cache
from statistics import median
import numpy as np

ROOT=Path(__file__).resolve().parent
MODEL=ROOT/'models/decoration9.json'
REPORT=ROOT/'results/decoration9.json'
NAMES=['intercept','log_estimated_time','time_over_0.70s','downbeat',
       'incoming_step','incoming_fourth_fifth','outgoing_step','bass_repeated',
       'dominant_bass_motion','leading_tone_to_next_bass','arrival_after_dominant',
       'next_held_bass_resolution','shared_classes','sixth','seventh_or_suspension']
D=3

def design(score,i,period):
    e=score[i];n=score[i+1]
    b=e['b'];f=e['family']
    now=set(e['parts'][0]['tones'])|{b%12}
    future=set(n['parts'][0]['tones'])|{n['b']%12}
    incoming=e['di'];out=n['b']-b
    dominant=out%12==5
    leading=dominant and (n['b']-1)%12 in now
    same=not out%12 and any((p-q)%12 in (1,2) for p in now-future for q in future-now)
    x=max(-2.,min(1.7,math.log2(e['d']*period/.70)))
    return [1.,x,max(0.,x),int(bool(e['accent'])),
          int(abs(incoming or 0) in (1,2)),int(abs(incoming or 0) in (5,7)),
          int(abs(out) in (1,2)),int(not out%12),int(dominant),int(leading),
          int(incoming is not None and incoming%12==5),int(same),
          len(now&future)/3,int(f=='6'),int(f in ('4','64','7','9','42','43','65'))]

def late_step(window,event,dt):
    tones={(pc-event['b'])%12 for pc in event['parts'][0]['tones']}|{0}
    for m,a,u,h in window:
        if h or not .18<=a<=.83 or not .120<=a*dt<=dt-.080:continue
        if (u-a)*dt<.027 or m<6:continue
        # At least one previous harmonic tone released into a step.
        # Exclude chord fingers that simply remain down during a spread.
        if any(p%12 in tones and abs(p-m) in (1,2) and
               (a-l)*dt>=.09 and -.06<=(a-z)*dt<=.18 for p,l,z,g in window):return 1
    return 0

def examples():
    from trajectories import inputs,take_windows
    scores,takes,midi=inputs()
    data=[]
    for r in takes:
        work=r['piece'];seq=scores[work];marks=r['groups']
        raw=midi[work,r['player'],r['take']]
        anchors={(m,t) for m,t,d in raw}
        # Estimate the prevailing speed only from earlier bass intervals.
        past=[]
        for i,(e,w) in enumerate(zip(seq,take_windows(r,seq,raw))):
            if w is None or (seq[i+1]['b'],marks[i+1]['t']) not in anchors:continue
            dt=marks[i+1]['t']-marks[i]['t']
            if not e['multi'] and len(past)>=3:
                period=median(past[-10:])
                x=design(seq,i,period)
                y=late_step(w,e,dt)
                data.append((work,r['player'],i,x,y))
            past.append(dt/e['d'])
    W,P,I,X,Y=zip(*data)
    return np.array(W),np.array(P),np.array(I),np.array(X),np.array(Y,float)

def logistic(z):
    return 1/(1+np.exp(-z))

def loss(z,y):
    return np.logaddexp(0,z)-z*y

def fit(W,X,Y,d):
    x=X[:,:d]
    # Give each work the same total influence. Coupled observations at
    # identical score locations call for conservative ridge regularization.
    w=np.zeros(d);w[0]=math.log(Y.mean()/(1-Y.mean()))
    by_work={j:len(W)/len(set(W))/np.sum(W==j) for j in set(W)}
    weights=np.array([by_work[j] for j in W])
    penalty=np.diag([0.]+[8.]*min(2,d-1)+[35.]*max(0,d-3))
    for _ in range(20):
        p=logistic(x@w)
        g=x.T@(weights*(p-Y))+penalty@w
        H=x.T@((weights*p*(1-p))[:,None]*x)+penalty
        step=np.linalg.solve(H,g)
        w-=step
        if np.max(np.abs(step))<1e-9:break
    return np.pad(w,(0,len(NAMES)-d))

def models(W,X,Y):
    return np.stack([fit(W,X,Y,d) for d in (1,D,len(NAMES))],axis=1)

def cross_fit(W,X,Y):
    pred=np.zeros((len(X),3))
    for j in (1,2,3):
        train=(W<=3)&(W!=j)
        pred[W==j]=X[W==j]@models(W[train],X[train],Y[train])
    return pred

def calibrate(W,Y,reference,delta):
    # Select an interpolation against held-out training works. Never use
    # works 004 or 005 to fit a coefficient, center or scale.
    grid=np.arange(21)/20
    scores=[]
    for scale in grid:
        err=loss(reference+scale*delta,Y)
        scores.append([float(err[W==j].mean()) for j in (1,2,3)])
    best=int(np.argmin(np.mean(scores,axis=1)))
    if sum(a<b for a,b in zip(scores[best],scores[0]))<2:best=0
    return float(grid[best])

def auc(z,y):
    negative=np.sort(z[y==0])
    positive=z[y==1]
    if not len(negative) or not len(positive):return None
    left=np.searchsorted(negative,positive,side='left')
    right=np.searchsorted(negative,positive,side='right')
    return float((left+right).mean()/(2*len(negative)))

def train():
    W,P,I,X,Y=examples()
    training=W<=3
    cv=cross_fit(W,X,Y)
    w=models(W[training],X[training],Y[training])
    s=calibrate(W,Y,cv[:,0],cv[:,1]-cv[:,0])
    t=calibrate(W,Y,cv[:,0]+s*(cv[:,1]-cv[:,0]),cv[:,2]-cv[:,1])
    cap=.60
    def centered(beta):
        z=X@beta
        # Center after clipping across training locations, weighting works equally.
        lo,hi=min(z[training]),max(z[training])
        for _ in range(50):
            mid=(lo+hi)/2
            delta=np.clip(z-mid,-cap,cap)
            if sum(delta[W==i].mean() for i in (1,2,3))>0:lo=mid
            else:hi=mid
        return dict(coefficients=beta.tolist(),center=float(mid),bound=cap),delta
    time_beta=w[:,0]+s*(w[:,1]-w[:,0])
    model,delta=centered(time_beta)
    context,_=centered(time_beta+t*(w[:,2]-w[:,1]))
    model.update(features=NAMES,duration_scale=s,context_scale=t,training=[1,2,3],
                 default='time_only',experimental_context=context)
    MODEL.write_text(json.dumps(model,indent=1))
    load.cache_clear()
    # Cross-fitted linear predictions in 001–003, final predictions in 004/005.
    cv[~training]=X[~training]@w
    calibrated=cv[:,0]+s*(cv[:,1]-cv[:,0])+t*(cv[:,2]-cv[:,1])
    labels=['rate_only','time_only','score_context','calibrated_context']
    values=np.column_stack((cv,calibrated))
    def group(q):
        if not q.any():return dict(windows=0,gestures=0,rate=None)
        return dict(windows=int(q.sum()),gestures=int(Y[q].sum()),rate=float(Y[q].mean()),
                    shift=float(delta[q].mean()))
    def report(q):
        preds=values[q];obs=Y[q,None]
        conditions={'incoming_fourth_fifth':5,'outgoing_step':6,'bass_held':7,
                    'dominant_motion':8,'leading_to_bass':9,'arrival':10,
                    'same_bass_resolution':11}
        contexts={name:group(q&(X[:,i]>0)) for name,i in conditions.items()}
        contexts.update(compact=group(q&(X[:,1]<math.log2(.42/.70))),
                        longer=group(q&(X[:,1]>=math.log2(.42/.70))))
        return dict(**group(q),players=len(set(P[q])),positions=len(set(zip(W[q],I[q]))),
               context=contexts,log_loss=dict(zip(labels,loss(preds,obs).mean(0).tolist())),
               auc={name:auc(preds[:,i],obs[:,0]) for i,name in enumerate(labels)},
               brier=dict(zip(labels,np.square(logistic(preds)-obs).mean(0).tolist())),
               predicted_rates=dict(zip(labels,logistic(preds).mean(0).tolist())))
    report_data=dict(model=model,training=report(training),
              by_work={str(j):report(W==j) for j in (1,2,3,4,5)},
              heldout=report(~training),raw_coefficients=dict(zip(labels[:3],w.T.tolist(),strict=True)),
              method='Both measured endpoints must be written bass anchors. Single figure segment only, including unfigured harmonies. Need three preceding measured intervals. The label requires a new upper attack at least six semitones above the bass, 18–83% into the interval, at least 120 ms from its start and 80 ms from its end. It must step one or two semitones from a written or implied chord member released within 180 ms before or 60 ms after the upper attack. Minimum onset separation 90 ms and new note duration 27 ms.',
              clock='At fit, estimate a quarter from the median of up to ten completed intervals. At generation use score tempo. Current and later performance timings are excluded from predictors. The next written bass and its harmony are available.',
              validation='Rate, duration and full fits are ridge logistic regressions. Works 001–003 use leave-work-out predictions to select interpolation and 004–005 use frozen estimates. Calibration is internal. Training and evaluation share players. All shift summaries use the final production fit. Context categories overlap.',
              selection='The full score model improved training-fold log loss but discriminated less well than time alone on both other works. The simpler timing fit is used for playback. These held-out pieces informed model choice and are not a fresh confirmation of that choice.',
              limits='This is a proxy for a discretionary late step, including passing notes. It cannot identify ornament intent. Motion by fourth or fifth with leading tone is a local score pattern, not proof of a cadence. Final windows have no confirming next bass. The time and context logit contribution is centered and clipped before use in an existing four-way choice, whose resulting probabilities are not the binary model probabilities.')
    REPORT.write_text(json.dumps(report_data,indent=1))
    print('Scales',s,t)
    for name in ('training','heldout'):
        row=report_data[name]
        print(name,row['windows'],row['gestures'],row['log_loss'],row['context'])
    return model

@lru_cache(None)
def load():
    return json.loads(MODEL.read_text())

def bias(env,k,context=False):
    """Bounded logit adjustment to the ornament option, before drawing it."""
    score=env.score
    if k+1>=len(score) or score[k]['multi'] or score[k]['do'] is None:return 0.
    fit=load()
    if context:fit=fit['experimental_context']
    x=design(score,k,60./env.bpm)
    z=sum(v*w for v,w in zip(x,fit['coefficients'],strict=True))-fit['center']
    return float(max(-fit['bound'],min(fit['bound'],z)))

def selftest():
    from types import SimpleNamespace
    from trajectories import inputs
    scores,_,_=inputs()
    for score in scores.values():
        for j,e in enumerate(score):
            env=SimpleNamespace(score=score,bpm=88)
            z=bias(env,j)
            assert abs(z)<=.6 and abs(bias(env,j,context=True))<=.6
            if e['multi'] or e['do'] is None:
                assert z==0
            assert z==bias(SimpleNamespace(score=score[:j+2],bpm=88),j)
    e=dict(b=48,parts=[dict(tones=[0,4,7])])
    assert late_step([(16,0,.45,0),(17,.5,.8,0)],e,.7)
    assert not late_step([(16,0,.95,0),(17,.5,.8,0)],e,.7)
    assert not late_step([(16,0,.45,0),(17,.5,.8,1)],e,.7)
    assert not late_step([(16,0,.45,0),(17,.95,1,0)],e,.7)
    print('Decoration checks passed for bounds, single segment, one-event lookahead, holds, spread and anticipations.')

if __name__=='__main__':
    import sys
    if '--test' not in sys.argv:train()
    selftest()
