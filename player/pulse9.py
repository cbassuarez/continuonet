"""Calibrate the placement of an inner subdivision from performed ACoRD triples."""
from functools import lru_cache
from pathlib import Path
import numpy as np
import json

def triples(pieces,central=True):
    import trajectories as tr
    scores,takes,midi=tr.inputs()
    for r in takes:
        k=r['piece']
        if k not in pieces:continue
        key=(k,r['player'],r['take'])
        s=scores[k];g=r['groups'];raw=midi[key]
        anchors={(e['b'],u['t']) for e,u in zip(s,g)}
        attacks={(m,t):d for m,t,d in raw}
        upper=[(t,m,d) for m,t,d in raw if (m,t) not in anchors and d>=.045]
        visible=[];live=[]
        for t,m,d in upper:
            live=[(u,p) for u,p in live if u>t+.034]
            if not any(p>m for u,p in live):visible.append((t,m))
            live.append((t+d,m))
        for i,e in enumerate(s[:-2]):
            d=e['d']
            if d>.5 or abs(e['on']/(2*d)-round(e['on']/(2*d)))>1e-5 or s[i+1]['d']!=d:continue
            if any(abs(e['on']+q*d-s[i+q]['on'])>1.e-6 or (s[i+q]['b'],g[i+q]['t']) not in attacks for q in range(3)):continue
            a,b,c=[g[i+j]['t'] for j in range(3)]
            if min(b-a,c-b)<=.115 or max(b-a,c-b)>=5:continue
            y=(b-a)/(c-a)
            if central and not .35<y<.65:continue
            treble=[]
            for j,t in enumerate([a,b,c]):
                aa=[(p,u) for u,p in visible if abs(t-u)<=min(.11,.17*(c-a)) and p>=s[i+j]['b']+3]
                if not aa:break
                treble.append(max(aa))
            z=None
            if len(treble)==3:
                (p,l),(q,m),(r_,n)=treble
                if not l<m<n:continue
                mid=(m-l)/(n-l)
                if (not central or .28<mid<.72) and p!=q and q!=r_:z=(mid,q-p,r_-q)
            yield key,i,e['accent'],s[i+1]['b']-e['b'],s[i+2]['b']-s[i+1]['b'],y,z

ROOT=Path(__file__).resolve().parent
WEIGHTS=ROOT/'models/pulse9.json'
REPORT=ROOT/'results/pulse9.json'

def observed(records,voice):
    rows=[]
    for key,i,a,b,_,y,z in records:
        if voice:
            if z is None:continue
            y,b,_=z
        rows.append((key,i,int(a),int(abs(b) in (1,2)),y-.5))
    return rows

def fit_mean(rows):
    import rhythm
    x=np.array([[1,a,b] for _,_,a,b,y in rows],float)
    y=np.array([y for _,_,a,b,y in rows])
    w=rhythm.fit_ridge(x,y,8)
    return w.tolist(),(y-x@w).tolist()

def forecast(w,accent,step):
    return w[0]+w[1]*accent+w[2]*step

def posterior(total,n,strength):
    return min(.025,max(-.025,total/(n+strength)))

def errors(rows,w,strength):
    """Use real earlier observations in this take only. Reset on a new take."""
    import rhythm
    old=rhythm._load()['midpoint']
    last=None;values=[]
    for key,i,a,b,y in rows:
        if key!=last:
            n=0;total=0.;previous=0.;last_i=-10
        previous=previous if last_i==i-2 else 0.
        baseline=old[0]+old[1]*20*previous+old[2]*a+old[3]*b
        expected=forecast(w,a,b)
        adjust=posterior(total,n,strength)
        values.append([y,y-baseline,y-expected,y-expected-adjust])
        last=key;last_i=i
        previous=y;n+=1;total+=y-expected
    return np.array(values)

def evaluation(rows,w,strength):
    values=errors(rows,w,strength)
    cols=['equal','v8_bass_coefficients','upper_context','upper_online']
    def stats(indices):
        x=values[indices]
        return dict(count=len(x),rmse=dict(zip(cols,np.sqrt(np.mean(x*x,axis=0)).tolist())))
    all_rows=stats(slice(None))
    all_rows['steps']=stats([i for i,r in enumerate(rows) if r[3]])
    all_rows['takes']=len(set(r[0] for r in rows))
    all_rows['players']=len(set(r[0][1] for r in rows))
    # Retain player clusters when resampling. Small cohorts make this descriptive.
    ids=sorted({r[0][1] for r in rows})
    ix={p:[i for i,r in enumerate(rows) if r[0][1]==p] for p in ids}
    num=np.array([(values[ix[p]]**2).sum(0) for p in ids])
    den=np.array([len(ix[p]) for p in ids])
    draw=np.random.default_rng(3802).integers(len(ids),size=(5000,len(ids)))
    scores=np.sqrt(num[draw].sum(1)/den[draw].sum(1)[:,None])
    all_rows['online_minus_v8_player_interval']=np.quantile(scores[:,3]-scores[:,1],[.025,.975]).tolist()
    return all_rows

def fit():
    train=list(triples((1,2,3)))
    bass=observed(train,False)
    voice=observed(train,True)
    w,innovation=fit_mean(voice)
    # Estimate pooling on the much larger bass sample because the sparse
    # teacher has very few contiguous upper pairs. Transfer is an assumption.
    bw,_=fit_mean(bass)
    curve={k:float(np.sqrt(np.mean(errors(bass,bw,k)[:,3]**2)))
              for k in (2,4,6,8,12,18,32,64)}
    strength=min(curve,key=curve.get)
    model=dict(weights=w,prior_count=strength,errors=innovation,
                count=len(voice),source='ACoRD 001–003. Work 002 contributes no eligible short pairs.')
    WEIGHTS.write_text(json.dumps(model,indent=1)+'\n')
    load.cache_clear()
    report=dict(train=evaluation(voice,w,strength),bass_train=len(bass),pooling_curve=curve,
                coefficients=w,prior_count=strength,
                selection='Fit accent and step to exposed upper attacks around three successive scored bass attacks. Require verified equal written bass values, three MIDI anchors, a visible upper change at each onset and a central midpoint. Upper notes have no written subdivision labels. Unequal selections are possible.',
                assessment='Predict the observed fraction of a pair at the middle onset. RMSE is in fractions of pair duration before sampling, clipping or the French prior. V8 uses its original bass coefficients and adjacent measured midpoint. Upper online also uses earlier observed residuals in this take, never later events. Selection uses the observed triple, so the estimate applies only within this filtered set.',
                scope='Exploratory work exclusion. The same players appear in multiple works. Pairs within a take overlap at the endpoints. The player interval jointly resamples all observations from each represented performer. The learned data do not supply French style labels. In playback a slot is planned as a block, so the state sees only preceding committed slots.')
    for k in (4,5):
        rows=list(triples((k,)))
        report['holdout_00'+str(k)]=evaluation(observed(rows,True),w,strength)
    # Remove the restrictions on the two measured fractions to expose how
    # much selection on the response contributes to apparent accuracy.
    report['without_fraction_trimming']={
        '00'+str(k):evaluation(observed(triples((k,),central=False),True),w,strength)
        for k in (4,5)}
    report['controls']=controls()
    REPORT.write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')
    return report

@lru_cache(None)
def load():
    return json.loads(WEIGHTS.read_text())

class Player:
    """One independent posterior for each performance. Call after pitch projection."""
    def __init__(self):
        self.n=0;self.total=0.;self.pending=[];self.first=0
        self.model=load()

    def readback(self,kb):
        if not self.pending:return []
        # Only already committed events. A missing, substituted or strongly
        # delayed first key cannot anchor a pair. Never substitute a proposal.
        played=[n for n in kb.notes[self.first:] if n['hand']=='R' and n['kind']=='strand']
        result=[]
        for start,width,lo,hi,center in self.pending:
            attack=[n for n in played if start<=n['a']<start+width]
            if len(attack)!=2 or attack[0]['a']!=start or [n['m'] for n in attack]!=[lo,hi]:
                continue
            mid=attack[1]['a']
            offset=(mid-start)/width-center
            if abs(offset)>.15:continue
            self.total+=offset;self.n+=1
            result.append([int(start),int(mid),int(start+width),int(lo),int(hi),float(center)])
        self.pending=[]
        return result

    def shape(self,line,quarters,bpm,rng,mode='auto',meter=3,previous=None,boundaries=(),*,kb,base):
        import rhythm
        if mode=='auto':
            mode='inegal' if (previous or {}).get('feel') else 'micro'
        if mode=='straight':
            return rhythm.shape(line,quarters,bpm,rng,mode,meter,previous,boundaries)
        if mode not in ('micro','inegal'):raise ValueError(mode)
        committed=self.readback(kb)
        self.first=len(kb.notes)
        # Use the original pair masks and guard logic exactly. Discard V8's
        # sampled bass displacement. No extra RNG draws depend on the feel.
        _,diag=rhythm.shape(line,quarters,bpm,rng,'straight',meter,previous,boundaries)
        diag.update(mode=mode,feel=(mode=='inegal'),unequal=0,moved=0)
        correction=posterior(self.total,self.n,self.model['prior_count'])
        trace=dict(readback=committed,count=self.n,posterior=correction,targets=[])
        if previous is not None:previous.setdefault('pulse9',[]).append(trace)
        on={a:i for i,(a,b,p) in enumerate(line)}
        out=list(line)
        prior=rhythm.MOELANTS
        for pair in diag['pairs']:
            a,width,_,step,_=pair
            index=on[a]
            _,u,p=line[index]
            c,v,q=line[index+1]
            strong=abs(a%meter)<1.e-6
            uneven=(mode=='inegal' and step and bpm/width<=260)
            weights=self.model['weights']
            bias=forecast(weights,strong,step)
            center=.5+bias
            if uneven:
                mm=.5*bpm/width
                ratio=float(np.interp(mm,prior['half_bar_mm'],prior['ratio']))
                if width==1 and meter==4:position=prior['quarter_position'][int(a)%4]-1.63
                else:position=.135 if strong else -.123 if width<1 and abs(a-round(a))>.1 else -.045
                ratio+=diag['preference']+diag['slope']*max(-1,min(1,(mm-60)/20))+position
                # The French prior supplies its own mean and metrical effects.
                center=ratio/(1+ratio)
            errors=self.model['errors']
            surprise=errors[int(rng.integers(len(errors)))]
            # This is a playback gain, not a measured human response.
            fraction=center+correction+.58*max(-.08,min(.08,surprise))
            safe=max(.50,min(.729,1-.114*bpm/(60*width)))
            floor=.522 if uneven and safe>=.522 else 1-safe
            fraction=max(floor,min(safe,fraction))
            mid=a+width*fraction
            out[index]=(a,min(mid,a+(u-a)*2*fraction),p)
            out[index+1]=(mid,min(a+width,mid+(v-c)*2*(1-fraction)),q)
            pair[2]=float(fraction);pair[4]=bool(uneven and fraction>.5)
            diag['moved']+=int(abs(fraction-.5)>1e-6)
            diag['unequal']+=int(pair[4])
            self.pending.append((base+round(a*960),round(width*960),int(p),int(q),float(center)))
            trace['targets'].append([a,width,float(center),float(surprise),float(fraction)])
        diag['residual']=correction
        return out,diag

def controls():
    import rhythm
    line=[(i*.5,(i+1)*.5,65+i%3) for i in range(8)]
    class Dummy:
        def __init__(self):self.notes=[]
    def probe(second):
        kb=Dummy();run=Player();rng=np.random.default_rng(9051)
        _,diag=rhythm.shape([],4,88,rng,'micro',4)
        p,_=run.shape(line,4,88,rng,'micro',4,diag,kb=kb,base=0)
        for t,m in ((0,65),(second,66)):
            if t is not None:kb.notes.append(dict(a=t,m=m,kind='strand',hand='R'))
        q,_=run.shape(line,4,88,rng,'micro',4,diag,kb=kb,base=3840)
        return p,q,run.n
    a,b,n=probe(390);c,d,m=probe(570);_,_,missing=probe(None)
    assert a==c and n==m==1 and missing==0
    assert b[1][0]<d[1][0]
    for v in (a,b,c,d):
        assert all(v[j][0]==j/2 and v[j+1][1]==j/2+1 for j in range(0,len(line),2))
    run=Player();rng=np.random.default_rng(8605);kb=Dummy()
    p,_=run.shape(line,4,88,rng,'straight',4,kb=kb,base=0)
    q,_=run.shape(line,4,88,rng,'inegal',4,boundaries=[i*.5 for i in range(8)],kb=kb,base=0)
    assert p==line==q
    return dict(identical_prefix=True,withheld_pair_ignored=True,endpoint_invariant=True,
                next_midpoint_ticks=[round(b[1][0]*960),round(d[1][0]*960)])

def verify(midi,p):
    """The trace supplies nominal pair bounds only. Check the exact pitches
    and committed ticks then recalculate every timing posterior in order."""
    import keyaudit
    notes,_,ppq=keyaudit.decode(midi)
    assert ppq==960
    right={(a,m) for a,b,m,tr in notes if tr==2}
    targets={};used=set();n=0;total=0.;peak=0.;past_end=-1;calls=0;live=0
    for rec,plan in zip(p['memory'],p['plans'],strict=True):
        base=round(plan['start']*ppq)
        for slot in rec['timing'].get('pulse9',()):
            calls+=1
            for start,mid,end,lo,hi,expected in slot['readback']:
                assert start<mid<end and (start,lo) in right and (mid,hi) in right
                assert start not in used and targets[start]==(end,expected)
                used.add(start)
                total+=(mid-start)/(end-start)-expected
                n+=1
                past_end=max(end,past_end)
            value=posterior(total,n,load()['prior_count'])
            assert slot['count']==n and abs(slot['posterior']-value)<1e-10
            for a,w,center,surprise,f in slot['targets']:
                start=base+round(a*ppq)
                assert start>=past_end and start not in targets
                targets[start]=start+round(w*ppq),center
                peak=max(peak,abs(value))
                live+=bool(value)
    return dict(slots=calls,targets=len(targets),observed_pairs=len(used),
                conditioned_targets=live,max_posterior_magnitude=peak)

def audit(stems):
    result={}
    for stem in stems or [s.stem for s in sorted((ROOT/'listening').glob('*.mid'))]:
        data=json.loads((ROOT/'results'/(stem+'.json')).read_text())
        result[stem]=verify((ROOT/'listening'/(stem+'.mid')).read_bytes(),data)
    assert sum(r['conditioned_targets'] for r in result.values())>0,'No earlier committed timing was used'
    report=dict(files=result,totals={k:sum(x[k] for x in result.values()) for k in
                                ('slots','targets','observed_pairs','conditioned_targets')},
                interpretation='Readback pitches and ticks were verified against MIDI and used to reproduce the posterior state. Counts are consumed complete strand pairs. The terminating slot needs no feedback. Targets count proposals before keyboard constraints. A conditioned target receives a nonzero estimated offset, which can still be clipped, rounded, or rejected by the keyboard.')
    (ROOT/'results/pulse9-played.json').write_text(json.dumps(report,indent=1)+'\n')
    return report
if __name__=='__main__':
    import sys
    print(json.dumps(audit(sys.argv[2:]) if sys.argv[1:2]==['audit'] else fit(),indent=1))
