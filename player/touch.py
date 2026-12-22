"""Timing and relative contour resampling for voicing and single-strand diminutions.
Run python3 touch.py in the package directory to refit the empirical dictionaries.
"""
from collections import Counter
from functools import lru_cache
from pathlib import Path
from zipfile import ZipFile
import numpy as np
import json, math

HERE=Path(__file__).resolve().parent
MODEL=HERE/'models/touch.json'
REPORT=HERE/'results/touch-stats.json'
TRAIN=(1,2,3)

def raw():
    from align import load_midi
    from legacy.score import scores
    score=scores(HERE/'acord.zip')
    takes={}
    with ZipFile(HERE/'acord.zip') as z:
        for f in z.namelist():
            if not f.startswith('ACoRD') or not f.endswith('.mid') or '/Performances/' not in f:continue
            player,k,_,take=Path(f).stem.split('_')
            if int(k) in TRAIN:takes[int(k),player,int(take)]=load_midi(z.read(f))
    for r in json.loads((HERE/'aligned.json').read_text()):
        if r['piece'] not in TRAIN:continue
        tag=(r['piece'],r['player'],r['take'])
        gs=r['groups'];s=score[r['piece']]
        anchor={(e['b'],g['t']) for e,g in zip(s,gs) if g['t'] is not None}
        active={};old=set()
        for i,(e,g,h) in enumerate(zip(s,gs,gs[1:])):
            a,b=g['t'],h['t']
            if a is None or b is None or not .115<b-a<5 or abs(e['on']+e['d']-s[i+1]['on'])>1e-5:continue
            for p,t,d in g['notes']:
                if (p,t) in old or (p,t) in anchor or d<.022 or p<=e['b'] or t<a-.10 or t>=b:continue
                old.add((p,t));active[p,t]=(i,b-a)
        tracks=[]
        for j,(m,t,d) in enumerate(takes[tag]):
            if (m,t) in active:
                i,span=active[m,t]
                tracks.append((m,t,t+d,i,span,j))
        yield tag,tracks

def rolled(ns):
    j=0
    while j<len(ns):
        p,t,u,i,span,idx=ns[j]
        group=[ns[j]]
        for q in ns[j+1:j+5]:
            a=q[1]
            if q[3]!=i or q[0] in [n[0] for n in group]:break
            if a-t>min(.355,.62*span) or a-group[-1][1]>.185 or min(n[2] for n in group)<a+.03:break
            if max([q[0]]+[n[0] for n in group])-min([q[0]]+[n[0] for n in group])>12:break
            group.append(q)
        j+=len(group)
        if len(group)<2 or group[-1][1]-t<.017:continue
        pts=sorted(n[0] for n in group)
        yield [pts.index(n[0]) for n in group],[round(n[1]-t,6) for n in group],round(span,4),idx

def contour(ns):
    # Seek a moving strand even when a separate key is held above it.
    # The nearest in-band attack following a given note must be connected
    # to the previous release and pass a local step/leap bound.
    for j,n in enumerate(ns):
        current=[n]
        for v in ns[j+1:j+23]:
            last=current[-1]; d=v[1]-last[1]
            if d>.385 or v[1]-n[1]>1.35 or v[3]-n[3]>2:break
            if abs(v[0]-last[0])>4 or d<.038:continue
            gap=v[1]-last[2]
            if v[0]==last[0] or not -.068<=gap<=min(.16,d*.75):break
            if abs(v[0]-last[0])>3 and len(current)>1:break
            if max(q[0] for q in current+[v])-min(q[0] for q in current+[v])>6:break
            current.append(v)
            if len(current)>=10:break
        if len(current)<2:continue
        yield current

def family(deg):
    if len(deg)==2:return 'lean'
    if len(set(deg))==2:return 'return' if len(deg)==3 else 'shake'
    if min(deg)<0<max(deg):
        return 'turn' if 0 in deg[:-1] else 'escape'
    if all(abs(b)<abs(a) for a,b in zip(deg,deg[1:])):return 'steps'
    return 'compound'

def pattern(q):
    # Infer diatonic contour from the actual chromatic distances. Do not
    # transform a chromatic run into repeated strikes on a single degree.
    if len(q)==2 and q[-1][1]-q[0][1]>.17:return
    if q[-1][1]-q[0][1]>.235*(len(q)-1):return
    delta=[n[0]-q[-1][0] for n in q]
    if max(map(abs,delta))>4:return
    deg=[(1 if d>0 else -1)*((abs(d)+1)//2) for d in delta]
    if len(q)==2 and abs(deg[0])>1:return
    if any(not 1<=abs(a-b)<=2 for a,b in zip(deg,deg[1:])):return
    if len(set(deg))!=len(set(delta)):return
    # Avoid using separated melodic notes as a model of tight shakes.
    if len(set(deg))==2 and len(q)>2 and max(b[1]-a[1] for a,b in zip(q[1:],q[2:]))>.225:return
    on=[round(n[1]-q[0][1],6) for n in q]
    release=[round(a[2]-b[1],6) for a,b in zip(q,q[1:])]
    return [deg,on,release,family(deg),round(q[0][4],4),q[0][-1]]

def refit():
    rolls=[];diminutions=[];sources=[]
    for tag,ns in raw():
        sid=len(sources)
        sources.append(tag)
        rolls.extend(list(row)+[sid] for row in rolled(ns))
        diminutions.extend(row+[sid] for q in contour(ns) if (row:=pattern(q)))
    model=dict(sources=sources,rolls=rolls,diminutions=diminutions)
    MODEL.parent.mkdir(exist_ok=True)
    MODEL.write_text(json.dumps(model,separators=(',',':'))+'\n')
    for f in (_model,_roll_table,_orn_table):f.cache_clear()
    return model

@lru_cache(maxsize=1)
def _model():
    # Partial pooling: preserve frequency but soften domination by one
    # player's repeated takes and an overrepresented contour.
    data=json.loads(MODEL.read_text())
    by_player=[s[1] for s in data['sources']]
    rows={}
    for name in ('rolls','diminutions'):
        bank=data[name]
        num=Counter(by_player[r[-1]] for r in bank)
        freq=Counter(tuple(r[0]) for r in bank)
        for r in bank:
            w=num[by_player[r[-1]]]**-.5
            if name=='diminutions':w*=freq[tuple(r[0])]**-.4
            r.append(w)
        rows[name]=bank
    return rows

def _table(weighted):
    rows=[];weights=[]
    for row,w in weighted:
        rows.append(row)
        weights.append(w)
    return rows,np.cumsum(weights)

def _sample(table,rng):
    rows,cdf=table
    if rows:
        return rows[int(cdf.searchsorted(rng.random()*cdf[-1]))]

def _window(d):
    return min(80,int(d*40))

@lru_cache(maxsize=256)
def _roll_table(size,bucket):
    # Sparse five-finger spreads borrow four-finger timings.
    target=(bucket+.5)/40
    def choices():
        for ranks,times,span,_,sid,w in _model()['rolls']:
            if len(ranks)!=size and not (size==5 and len(ranks)==4):continue
            scale=math.log(span/target)
            yield (ranks,times),w*math.exp(-.8*scale**2)*(1 if len(ranks)==size else .18)
    return _table(choices())

def roll(pitches,available_sec,rng):
    """Order each distinct pitch once, using seconds from the first attack."""
    notes=sorted(set(map(int,pitches)))
    size=len(notes)
    if size<2:return [(n,0.) for n in notes]
    ranks,times=_sample(_roll_table(min(size,5),_window(max(0,available_sec))),rng)
    if len(ranks)!=size:
        # Preserve arrival order at the donor's rank landmarks, filling in
        # intermediate keys in proportion to their neighbors' arrival ranks.
        idx=np.linspace(0,len(ranks)-1,size)
        ranks=np.argsort(np.interp(idx,np.arange(len(ranks)),np.argsort(ranks)),kind='stable')
        times=np.interp(idx,np.arange(len(times)),times)
    scale=min(1,max(0,available_sec)*.52/times[-1])
    return [(notes[i],float(t*scale)) for i,t in zip(ranks,times)]

def _onsets(deg,times,scale):
    # Project the sampled rhythm into the keyboard's feasible region.
    # Preserve the other intervals when a return would be too early.
    prev={deg[0]:0.}
    on=[0.]
    for p,a,b in zip(deg[1:],times,times[1:]):
        t=max(on[-1]+max(.064,(b-a)*scale),prev.get(p,-1.)+.15)
        on.append(t)
        prev[p]=t
    return on

@lru_cache(maxsize=512)
def _orn_table(left,right,bucket,direction):
    win=bucket/40.
    bank=_model()['diminutions']
    if win<.1:return [],[]
    def choices():
        for deg,times,release,kind,span,_,sid,w in bank:
            if min(deg)<-left or max(deg)>right:continue
            # Keep the internal preparation, acceleration and ending of
            # one performance together. Avoid radically speeding a donor up.
            scale=min(1.,(win-.055)/times[-1])
            if scale<.67:continue
            on=_onsets(deg,times,scale)
            if on[-1]>win-.05:continue
            # Kernel conditioned on source beat duration and phrase occupancy.
            # The length bias compensates for the many short suffixes.
            wt=w*math.exp(-.42*math.log(span/win)**2-.76*math.log(on[-1]/(.58*win))**2)
            if kind=='lean':wt*=.075
            if direction and direction*deg[-2]<0:wt*=1.45
            yield (deg,on,release,scale),wt
    return _table(choices())

def ornament(pitch,allowed_pitches,available_sec,rng,goal=None):
    """Return one connected gesture resolving to pitch, or [] if infeasible.

    allowed_pitches names available scale notes in MIDI numbers. The pitch
    itself is implicit. Exclude keys occupied by other voices. The final
    pitch remains down to available_sec. All offsets are in seconds.
    """
    pitch=int(pitch)
    notes=sorted(set(map(int,allowed_pitches))|{pitch})
    i=notes.index(pitch)
    left=right=0
    for j in (1,2):
        if i-j<0 or notes[i-j+1]-notes[i-j]>3:break
        left=j
    for j in (1,2):
        if i+j>=len(notes) or notes[i+j]-notes[i+j-1]>3:break
        right=j
    if not (left or right):return []
    direction=0 if goal is None else int(np.sign(goal-pitch))
    table=_orn_table(left,right,_window(available_sec),direction)
    for _ in range(10):
        sample=_sample(table,rng)
        if sample is None:return []
        deg,on,release,scale=sample
        pitches=[notes[i+d] for d in deg]
        if any(abs(a-b)>4 for a,b in zip(pitches,pitches[1:])):continue
        out=[]
        for j,p in enumerate(pitches[:-1]):
            off=max(on[j]+.031,on[j+1]+release[j]*scale)
            if p in pitches[j+1:]:
                off=min(off,on[pitches.index(p,j+1)]-.052)
            out.append((p,on[j],min(off,available_sec)))
        return out+[(pitch,on[-1],float(available_sec))]
    return []

def quantiles_ms(seconds):
    return np.round(np.quantile(seconds,[.1,.5,.9])*1000,2).tolist()

def spread_crps(model,piece):
    """Leave one training score out. Compare predictive distributions of
    first-to-last elapsed time with and without bass-span conditioning.
    The same player weighting and timing cap apply to both estimators.
    """
    sources=model['sources']
    scores=[]
    def score(x,w,y):
        # Sorted x. CRPS = E|X-y| - E|X-X'|/2 in milliseconds.
        prob=w/w.sum()
        return 1000*np.dot(prob,abs(x-y)-x*(2*np.cumsum(prob)-prob-1))
    # Exclude the five wide rolls backed off to smaller gestures.
    for n in (2,3,4):
        subset=[r for r in model['rolls'] if len(r[0])==n]
        train=sorted((r for r in subset if sources[r[-1]][0]!=piece),
                     key=lambda r:r[1][-1])
        counts=Counter(sources[r[-1]][1] for r in train)
        times=np.array([r[1][-1] for r in train])
        spans=np.array([r[2] for r in train])
        base=np.array([counts[sources[r[-1]][1]]**-.5 for r in train])
        for _,on,span,_,sid in subset:
            if sources[sid][0]!=piece:continue
            target=(_window(span)+.5)/40
            conditioned=base*np.exp(-.8*np.log(spans/target)**2)
            x=np.minimum(times,.52*span)
            scores.append([score(x,w,on[-1]) for w in (base,conditioned)])
    a,b=np.mean(scores,axis=0)
    return dict(rows=len(scores),by_size_ms=round(float(a),3),
                by_size_and_span_ms=round(float(b),3))

def validation(model):
    """Contour transfer across the three training scores and local safety stress.
    Extracted windows can overlap. These are proxies, not annotated ornaments.
    """
    rolls=model['rolls']
    ornaments=model['diminutions']
    sources=model['sources']
    assert {piece for piece,_,_ in sources}==set(TRAIN)

    def per_work(bank,k):
        test=[tuple(row[0]) for row in bank if sources[row[-1]][0]==k]
        other={tuple(row[0]) for row in bank if sources[row[-1]][0]!=k}
        return dict(candidates=len(test),unique=len(set(test)),
                    rows_with_shape_also_in_other_works=sum(x in other for x in test))

    rng=np.random.default_rng(738)
    spread=[]
    for size in [2,3,4,5,6]:
        chord=[50+3*i for i in range(size)]
        for _ in range(1000):
            win=rng.uniform(.12,1.8)
            out=roll(chord,win,rng)
            assert sorted(k for k,t in out)==chord
            assert out[0][1]==0 and out[-1][1]<win
            assert all(a[1]<=b[1] for a,b in zip(out,out[1:]))
            if size==3:spread.append(out[-1][1])

    by_window={}
    starts=[];release=[];pairs=0;attempts=0;successes=0
    for win in [.15,.25,.4,.6,1.,1.6]:
        counts=Counter();shapes=set();strokes=[]
        for scale in ([59,62],[57,59,62,64],[62,63],[57,58], [56,58,61,63]):
            for j in range(500):
                attempts+=1
                out=ornament(60,scale,win,rng,goal=(None,59,62)[j%3])
                if not out:continue
                successes+=1
                assert out[0][1]==0 and out[-1][0]==60 and out[-1][2]==win
                prev={}
                for key,on,off in out:
                    assert key in scale or key==60
                    assert 0<=on<off<=win
                    if key in prev:
                        a,b=prev[key]
                        pairs+=1
                        starts.append(on-a);release.append(on-b)
                        assert on-a>=.145 and on-b>=.048
                    prev[key]=(on,off)
                for a,b in zip(out,out[1:]):
                    assert a[0]!=b[0] and b[1]-a[1]>.06
                if scale==[57,59,62,64]:
                    shape=tuple(p-60 for p,on,off in out)
                    shapes.add(shape);counts[family(shape)]+=1
                    strokes.append(len(out))
        by_window[win]=dict(full_scale_draws=len(strokes),attacks=sorted(Counter(strokes).items()),
                            contours=len(shapes),types=counts)
    return dict(
        interpretation='Overlapping candidate windows inferred from connected upper-voice motion. Shape overlap uses other scores and can share players. Local timing tests omit conflicts between gestures and do not measure listener preference.',
        works={k:dict(rolls=per_work(rolls,k),diminutions=per_work(ornaments,k),
                      leave_one_score_out_spread_crps_lower_is_better=spread_crps(model,k)) for k in TRAIN},
        takes=len(sources),players=len({p for k,p,t in sources}),
        roll_candidates=len(rolls),diminution_candidates=len(ornaments),
        contour_counts=Counter(q[3] for q in ornaments),
        distinct_contours=len(set(tuple(q[0]) for q in ornaments)),
        three_note_spread_ms_p10_p50_p90=dict(observed=quantiles_ms([q[1][-1] for q in rolls if len(q[0])==3]),
                                             sampled=quantiles_ms(spread)),
        stress=dict(seed=738,rolls=5000,ornament_attempts=attempts,ornaments_played=successes,
                    same_key_pairs=pairs,minimum_return_ms=round(1000*min(starts),3),
                    minimum_reset_ms=round(1000*min(release),3),full_scale_by_seconds=by_window))

if __name__=='__main__':
    report=validation(refit())
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text(json.dumps(report,indent=2)+'\n')
    print(f"{report['takes']} takes, {report['roll_candidates']} spreads, "
          f"{report['diminution_candidates']} motions. Audit in {REPORT}.")
