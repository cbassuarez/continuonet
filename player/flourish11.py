"""Cadence-compatible diminution candidates from named source lines and real MIDI.

Use options() while a finger is still free. The caller owns prior key recovery,
required suspensions, register and final release. Times are seconds from the
structural attack. A bound last note belongs to the next segment.
"""
from collections import Counter,defaultdict
from functools import lru_cache
from itertools import groupby
from math import exp,log
from pathlib import Path
from statistics import median,mean
import json
import cadence9

ROOT=Path(__file__).resolve().parent
MODEL=ROOT/'models/flourish11.json'
REPORT=ROOT/'results/flourish11.json'
FAMILIES=('run','turned_run','broken','division')
ALPHABET=(-4,-3,-2,-1,1,2,3,4)
def sign(x):return (x>0)-(x<0)
def delta(a,b):
    d=b-a
    return sign(d)*(1 if abs(d)<=2 else 2 if abs(d)<=4 else 3 if abs(d)<=5 else 4)
def differences(p):return tuple(b-a for a,b in zip(p,p[1:]))
def family(keys):
    d=differences(keys);z=sum(abs(x)>1 for x in d)
    if z==0:return 'run' if min(d)*max(d)>0 else 'turned_run'
    return 'broken' if z*2>=len(d) else 'division'
def contour(p):
    q=[0]
    for a,b in zip(p,p[1:]):q.append(q[-1]+delta(a,b))
    # Exclude inconsistent enharmonic assignments and compressions.
    seen={}
    for s,k in zip(q,p):
        if s in seen and seen[s]!=k:return
        seen[s]=k
    sort=sorted(seen.items())
    if any(not 1<= (n-m)/(j-i) <=2 for (i,m),(j,n) in zip(sort,sort[1:])):return
    if max(q)-min(q)>5 or max(q)>4 or min(q)<-4 or len(seen)<3:return
    if max(q)-min(q)<3 and family(q)!='broken':return
    return tuple(q)

def chains():
    from episodes8 import works,episode_spans
    segments=[(w['group'],w['id'],j,notes) for w in works() for j,notes in enumerate(w['passes'])]
    segments.extend(('couperin3','episodes',j,c['notes']) for j,c in enumerate(episode_spans()))
    unique=set()
    for group,name,j,notes in segments:
        if not notes:continue
        # Omit literal refrain copies. No window crosses a phrase cut.
        key=(group,tuple(sorted(notes)))
        if key in unique:continue
        unique.add(key)
        current=[];active=[]
        for a,chunk in groupby(sorted((a,b,m) for m,a,b in notes),key=lambda q:q[0]):
            attacks=list(chunk)
            active=[x for x in active if x[1]>a+.001]+attacks
            n=max(attacks,key=lambda x:x[2])
            if a<0 or any(x[2]>n[2] for x in active):continue
            if current:
                t,u,p=current[-1]
                if a-t>.501 or a-t<.076 or abs(a-u)>.061 or not 0<abs(n[2]-p)<=7:
                    if len(current)>=5:yield group,name,j,current
                    current=[]
            current.append(n)
        if len(current)>=5:yield group,name,j,current

def fit_motion(rows):
    # Each actual transition occurs once. Avoid counting the same transition
    # once per overlapping extract used in the separate donor bank.
    counts=defaultdict(Counter)
    for g,name,j,chain in rows:
        past=()
        for a,b in zip(chain,chain[1:]):
            step=delta(a[2],b[2])
            for n in range(min(2,len(past))+1):
                counts[past[-n:] if n else ()][step]+=1
            past=(*past[-1:],step)
    return counts
def probability(counts,past,step,order=2):
    u=1./len(ALPHABET)
    for n in range(min(order,len(past))+1):
        row=counts.get(tuple(past[-n:]) if n else (),{})
        alpha=5 if n<2 else 9
        u=(row.get(step,0)+u*alpha)/(sum(row.values())+alpha)
    return u

def held_out(rows):
    out={}
    for group in sorted({w[0] for w in rows}):
        table=fit_motion([w for w in rows if w[0]!=group]);samples=[]
        for g,name,j,chain in rows:
            if group!=g:continue
            seq=[delta(a[2],b[2]) for a,b in zip(chain,chain[1:])]
            samples.extend([[ -log(probability(table,seq[i-2:i],seq[i],r)) for r in (0,1,2)]
                    for i in range(2,len(seq))])
        out[group]=dict(transitions=len(samples),nats=[mean(q) for q in zip(*samples)])
    return out

def clocks():
    import figura10 as fig
    for (w,p,j),rows in fig.voices():
        for line in fig.strands(rows):
            if len(line)<5 or len(set(n.m for n in line))<3:continue
            g=differences([n.t for n in line])
            if max(g)>.29:continue
            yield dict(source=[w,p,j,line[0].raw],gap=[round(q,6) for q in g])
def interp(x,n):
    def point(i):
        r=i*(len(x)-1)/(n-1)
        j=int(r)
        return x[j]+(x[min(len(x)-1,j+1)]-x[j])*(r-j)
    return [point(j) for j in range(n)]
def profiles(rows):
    # Group measured curves by trend and choose a medoid per group.
    groups=defaultdict(list)
    for v in rows:
        if v['source'][0]>3:continue
        x=v['gap'];side=min(2,len(x)//2)
        slope=mean(x[-side:])/mean(x[:side])
        groups['relax' if slope>1.23 else 'quicken' if slope<.82 else 'level'].append(v)
    out=[]
    for name,g in sorted(groups.items()):
        curves=[interp(v['gap'],8) for v in g]
        center=[median(q) for q in zip(*curves)]
        index=min(range(len(g)),key=lambda i:sum(abs(a-b) for a,b in zip(curves[i],center)))
        out.append(dict(name=name,count=len(g),**g[index]))
    return out

def bank(rows,counts):
    histories=defaultdict(list)
    for g,name,j,events in rows:
        for i in range(len(events)-3):
            for size in range(4,min(10,len(events)-i)+1):
                chunk=events[i:i+size]
                steps=contour([x[2] for x in chunk])
                if steps is None or size==4 and family(steps)!="run":continue
                durations=differences([x[0] for x in chunk])
                if sum(durations)>.354*len(durations):continue
                if max(durations)>min(durations)*3.1:continue
                durations=tuple(round(q*96) for q in durations)
                histories[steps].append((g,name,j,round(chunk[0][0],6),durations))
    records=[]
    for steps in sorted(histories,key=lambda x:(len(x)==4,x)):
        donors=histories[steps]
        clock=Counter(x[-1] for x in donors).most_common(1)[0][0]
        source=next(x for x in donors if x[-1]==clock)
        for reflection in [False,True]:
            seq=tuple(-x for x in steps) if reflection else steps
            if reflection and seq in histories:continue
            d=differences(seq)
            loss=mean(-log(probability(counts,d[:i],q,1)) for i,q in enumerate(d))
            weight=(len(donors)**.32)*exp(-.56*loss)*(.46 if reflection else 1.)
            records.append(dict(steps=seq,weight=round(weight,7),ticks=clock,family=family(seq),
                     reflected=reflection,windows=len(donors),source=source[1:-1],id=len(records)))
    return records

@lru_cache(1)
def load():
    d=json.loads(MODEL.read_text())
    for r in d['shapes']:
        r['steps']=tuple(r['steps'])
    return d

@lru_cache(1)
def indexed():
    result=[]
    for r in load()['shapes']:
        s=r['steps']
        needed=set()
        for a,b in zip(s,s[1:]):
            if abs(a-b)>1:needed.update((a,b))
        result.append((r,frozenset(s[:-1]),frozenset(needed),s[-1],s[-2]))
    return result

@lru_cache(8192)
def compatible(valid,chord,goal,force):
    """A leap can only link two chord pitches. Diminutions pass by step."""
    result=[]
    if len(valid)<3 and goal is None:return result
    for r,must,leaps,last,prev in indexed():
        if not must<=valid or not leaps<=chord:continue
        bind=goal==last and abs(prev-last)==1 and not force
        if not bind and (last not in chord or force and last!=0):continue
        result.append((r,bind))
    return result

def relation(steps,prev):
    if len(prev)<3:return 'new'
    if steps==prev:return 'repeat'
    if steps[:3]==prev[:3]:return 'extend' if len(steps)>len(prev) else 'new_tail'
    if steps[:3]==tuple(-x for x in prev[:3]):return 'invert'
    return 'answer'

def choose_timing(r,ps,bind,span,chord,approach,previous):
    """Warp a written rhythm by one observed attack profile, with physical guards."""
    profiles=load()['clocks']
    if approach:clock=next(c for c in profiles if c['name']=='relax')
    else:
        # Keep profile choice deterministic under paired planner draws.
        # A repeated contour can still pick another attack trajectory.
        n=sum(c['count'] for c in profiles)
        z=(17*r['id']+7*len(previous)+round(13*span))%n
        for clock in profiles:
            z-=clock['count']
            if z<0:break
    n=len(ps);rate=median(clock['gap'])
    gaps=interp(clock['gap'],n-1)
    pattern=r['ticks'];pulse=median(pattern)
    gap=[max(.087,min(.166 if m%12 not in chord else .235,
             d**.69*rate**.31*(t/pulse)**.74)) for d,t,m in zip(gaps,pattern,ps)]
    if bind:
        # The actual next figure supplies the last note. Excess span is
        # spent holding the principal tone before starting the diminution.
        cap=span
    else:
        cap=span-.169
    if cap<.087*(n-1):return
    if sum(gap)>cap:
        factor=(cap-.087*(n-1))/(sum(gap)-.087*(n-1))
        gap=[.087+(x-.087)*factor for x in gap]
    elif bind:gap[0]+=span-sum(gap)
    else:
        room=cap-sum(gap)
        delay=.87 if approach else (.0,.22,.49,.79)[(len(previous)+r['id'])%4]
        gap[0]+=room*delay
    on=[0.]
    for delta in gap:on.append(on[-1]+delta)
    if bind:on[-1]=span
    return [round(t,7) for t in on],clock

def options(s,home,dest,valid,span,*,can_bind=False,must_return=False,reserved=(),
            following=(),previous=(),limit=6):
    """Relative-key dictionary from a legal single finger's available pitch range.

    Caller excludes occupied notes and keys awaiting mechanical reset. For a
    bound answer, reserve the final key at the start of the next segment.
    Every unbound item ends on a sounding chord member. All times are seconds.
    """
    if span<.46 or limit<=0 or getattr(s,'terminal',False):return []
    banned=cadence9.excluded(s)
    allowed={k:m for k,m in valid.items() if (m==home or m not in reserved)
             and s.b<m<=84 and m%12 not in banned}
    if allowed.get(0)!=home or len(allowed)<2 or home%12 not in s.pcs:return []
    chord=frozenset(k for k,p in allowed.items() if p%12 in s.pcs)
    goal=None
    if can_bind and not must_return and dest is not None and dest!=home and dest not in allowed.values():
        # The target may be excluded from this harmony. Infer its scale
        # index only when it adjoins an available pitch by a genuine step.
        endpoints={k+sign(dest-m) for k,m in allowed.items() if 1<=abs(dest-m)<=2}
        if len(endpoints)==1:
            target=next(iter(endpoints))
            if target not in allowed:goal=target
    if can_bind and dest!=home and not must_return:
        goal=next((k for k,m in allowed.items() if m==dest),goal)
    available=compatible(frozenset(allowed),chord,goal,bool(must_return))
    proposed=[];previous=tuple(previous or ())
    approach=bool(getattr(s,'approach',False))
    for r,bind in available:
        steps=r['steps'];n=len(steps)
        if span<.087*(n-1)+(.0 if bind else .169):continue
        seq=steps[:-1] if bind else steps
        ps=tuple(allowed[k] for k in seq)
        if any(m in reserved for m in ps[1:]):continue
        if max(ps)-min(ps)>12:continue
        if bind:
            if ps[-1] in following or abs(dest-ps[-1]) not in (1,2):continue
            ps+= (dest,)
        elif dest is not None and ps[-1]!=home and abs(ps[-1]-dest)>4:continue
        if any(d==0 or abs(d)>7 or abs(d)>2 and (u%12 not in s.pcs or v%12 not in s.pcs)
               for u,v,d in zip(ps,ps[1:],differences(ps))):continue
        if any(abs(x)==1 and abs(y)>2 for x,y in zip(differences(steps),differences(ps))):continue
        rel=relation(steps,previous)
        weight=r['weight']*(1.65 if rel in ('extend','new_tail','invert') else 1.)
        if bind:weight*=1.67
        elif dest is not None:weight*=exp(-.16*abs(ps[-1]-dest))
        if home%12 in s.must and home not in ps[1:]:weight*=.58
        length=min(9,4.8+max(0.,span-.57)*2.85)
        weight*=exp(-.27*abs(n-length))
        proposed.append((weight,r,ps,bind,rel))
    selected=[];seen=set()
    for weight,r,ps,bind,rel in sorted(proposed,key=lambda x:-x[0]):
        # Give each available family a hearing before another variant.
        key=(r['family'],bind)
        if key in seen:continue
        seen.add(key);selected.append((weight,r,ps,bind,rel))
        if len(selected)>=limit:break
    if len(selected)<limit:
        for row in sorted(proposed,key=lambda x:-x[0]):
            if row not in selected:selected.append(row)
            if len(selected)>=limit:break
    total=sum(v[0] for v in selected)
    results=[]
    for w,r,ps,bind,rel in selected:
        timing=choose_timing(r,ps,bind,span,s.pcs,approach,previous)
        if not timing:continue
        on,clock=timing
        results.append(dict(keys=ps,steps=list(r['steps']),on=on,bind=bind,weight=w/total,
            family=r['family'],id=r['id'],relation=rel,source=dict(score=r['source'],
              reflected=r['reflected'],timing=clock['source'],profile=clock['name'])))
    return results

def physical_test():
    import figures,poly10,voices
    counter=Counter();seen=set()
    for key,text in (('C','C3:53 F3:53 G2:7 C3:53'),('Dm','D3:53 F3:6 G3:53 A2:54 A2:5#3 D3:53'),
                     ('Gm','G3:b3 F3:6 D3:n3 Eb3:53 C3:b3 C#3:65n3 D3:54 D2:5#3 G2:b3')):
        slots=figures.read(text,key)['slots']
        for first,after in zip(slots,slots[1:]):
            grips=voices.layouts(first.b,tuple(first.pcs),tuple(first.must),first.role,None)
            targets=voices.layouts(after.b,tuple(after.pcs),tuple(after.must),after.role,None)
            for grip,_ in grips:
                home=grip[-1];destgrip=min((g for g,_ in targets),key=lambda g:sum(abs(a-b) for a,b in zip(g,grip)))
                valid={k:m for k,m in poly10.scale(first,home).items() if grip[1]<m<=min(84,grip[0]+12)}
                dest=destgrip[-1];reserved={after.b}
                for span in (.74,1.,1.42,2.):
                    for required in (False,True):
                        use=dest not in grip and dest!=after.b
                        rows=options(first,home,dest,valid,span,can_bind=use,must_return=required,reserved=reserved,following=destgrip)
                        counter['contexts']+=1
                        counter['contexts_with_options']+=int(bool(rows))
                        if rows:assert abs(sum(x['weight'] for x in rows)-1)<1.e-8
                        for f in rows:
                            p=f['keys'];on=f['on'];bind=f['bind']
                            assert len(on)==len(p)==len(f['steps'])
                            assert p[0]==home and on[0]==0
                            assert min(differences(on))>.0869 and len(set(p))>=3
                            assert bind and use and abs(on[-1]-span)<1.e-6 and p[-1]==dest or not bind and span-on[-1]>.1689 and p[-1]%12 in first.pcs
                            assert not required or p[-1]==home and not bind
                            previous={}
                            for i,q in enumerate(p):
                                if q in previous:assert on[i]-previous[q]>.147
                                previous[q]=on[i]
                                if bind and i==len(p)-1:continue
                                assert q==valid[f['steps'][i]] and q%12 not in cadence9.excluded(first)
                                assert q>grip[1] and q-grip[0]<=12
                                if q%12 not in first.pcs:
                                    assert i and i<len(p)-1 and on[i+1]-on[i]<.1661
                                    assert abs(p[i+1]-q)<=2 and abs(q-p[i-1])<=2
                            seen.add(f['id'])
                            counter[f['family']]+=1;counter['options']+=1
                            counter['bound']+=int(bind)
    counter['distinct_contours']=len(seen)
    assert all(counter[k]>0 for k in (*FAMILIES,'bound'))
    s=figures.read('D3:53','Dm')['slots'][0]
    assert not options(s,74,76,{0:74,1:76},.84)
    assert not options(s,74,76,{0:74,1:76,2:77,3:79},.24)
    s.terminal=True
    assert not options(s,74,76,{0:74,1:76,2:77,3:79},1.66)
    return dict(counter)

def clocktest(data,profiles):
    out={}
    for k in (4,5):
        rows=[x for x in data if x['source'][0]==k]
        if not rows:
            out[k]=dict(count=0);continue
        errors=[]
        for v in rows:
            g=v['gap'];n=len(g)
            # Compare a clock without the test span. No endpoint warping
            # or time signature annotation is available for this test.
            avg=median(t for r in data if r['source'][0]<=3 for t in r['gap'])
            expected=[sum(p['count']*interp(p['gap'],n)[j] for p in profiles)/sum(p['count'] for p in profiles) for j in range(n)]
            errors.append((mean((a-avg)**2 for a in g),mean((a-b)**2 for a,b in zip(g,expected))))
        out[k]=dict(count=len(rows),rmse=[mean(q)**.5 for q in zip(*errors)])
    return out

def train():
    rows=list(chains());table=fit_motion(rows)
    collected=list(clocks());profiles_=profiles(collected)
    templates=bank(rows,table)
    MODEL.write_text(json.dumps(dict(shapes=templates,clocks=profiles_),separators=(',',':')))
    load.cache_clear();indexed.cache_clear();compatible.cache_clear()
    original=[x for x in templates if not x['reflected']]
    fit=[c for c in collected if c['source'][0]<=3]
    report=dict(source='Score attacks decoded by episodes8.works and episode_spans. See studies/repeats/README.md and studies/variation/Ground-sources.md. Air, variations, chorales and refrain cuts retain their local score-time offsets.',
        read='Highest newly struck upper-staff note unless a higher one continues. Join attacks whose releases and entries agree to .061 quarter. Keep at least five connected attacks, never crossing a cut or reusing an exact copied phrase. Four attacks allowed only for straight runs inside longer chains.',
        representation='Signed diatonic approximation, collapsing semitone and whole tone to a single step. Discard inconsistent assignments. Donor IDs contain work or episode family, zero-based pass and local quarter. The rhythm donor is the modal relative-duration pattern for each contour. Directional reflections only supplement missing contours.',
        ranking='First-order signed interval probabilities with additive smoothing and unigram backoff, pooled support and a penalty for reflected patterns. The order was chosen after comparison across works. Diminution families are geometric labels. A broken figure requires at least half of the moves to be leaps. A division mixes scalar motion with fewer leaps.',
        pitch_model_check='Mean natural log loss per step in a work omitted from the fit. Columns are unigram, first order and second order. The first two changes of each phrase supply initial context. The comparison informs order selection.',
        timing='Aligned ACoRD works 001–003, using figura10.strands. Retain at least five notes, three distinct pitches and every onset gap at most .29 seconds. Group by ending speed versus opening speed and choose a medoid per group. Mix their gap profile with written subdivisions. Favoring a relaxing profile at a cadence is editorial. Timing RMSE compares a constant training median with the mean profile on omitted works 004 and 005, in seconds.',
        caveat='The four scores are written compositions. Passages are proxies for imitation and may combine adjacent voices. Windows overlap and timing evidence is sparse. The physical test enumerates feasible options before the actual player checks its fingers. It does not measure prevalence or artistic success.',
        source_chains=dict(Counter(r[0] for r in rows)),interval_transitions=sum(len(e[-1])-1 for e in rows),
        omitted_work_loss=held_out(rows),training_windows=sum(r['windows'] for r in original),
        measured_contours=len(original),reflected_contours=len(templates)-len(original),
        training_families=dict(Counter(x['family'] for x in original)),timing_profiles=profiles_,
        timing_training=len(fit),timing_players=len(set(q['source'][1] for q in fit)),
        timing_check=clocktest(collected,profiles_),physical=physical_test())
    REPORT.write_text(json.dumps(report,indent=1))
    print('Source shapes',report['measured_contours'],'+ reflections',report['reflected_contours'],report['physical'])

if __name__=='__main__':
    import sys
    if '--test' in sys.argv:print(physical_test())
    else:train()
