"""Soprano recurrence diagnostics from exported keys, independent of policy traces.

This is an operational test of what the highest sounding line repeats at the
same metrical location. It cannot distinguish intention from coincidence.
Pass indices and bars in the examples count from one. Times include 130 ms
of MP3 pre-roll. The coda after the last complete pass is excluded.
"""
from collections import Counter
from pathlib import Path
from statistics import mean,median
import bisect,json,math,sys
import keyaudit

RETURN=.78
LIVE=.62
CARRY=.85
LEAD=.130
METHOD=dict(unit='Aligned bar or final partial bar, without any coda',
            soprano='Right-hand attacks exposed above the sounding keys after brief overlap. Rolls coalesce at their top finger.',
            eligibility='At least 4 attacks, 3 changes and 2 pitches. At least 2 attacks away from a bass attack. Span at least 0.55 quarter.',
            similarity='Monotone onset matching with 0.23 quarter tolerance. F1 coverage times weighted timing, transposed pitch and contour similarity.',
            carry=CARRY, development=LIVE, remote=RETURN,
            absence='At least 2 intervening passes below development threshold at that bar, against both source and target.',
            denominator='All aligned bars in pass 4 onward, even if motion is absent.',
            null='At every target rotate pitch order by one attack, keeping the attacks and their timing. Re-evaluate against the unaltered past.',
            off_position='Compare the target with the next location in each earlier pass, wrapping around. Omitted for one-bar grounds.',
            limit='A match is local. It does not prove deliberate quotation. Interior lines masked by a sustained higher key do not count.')

def _top(notes,time):
    """Collapse overlapping finger spreads. A lower note can emerge from a
    short release overlap but stays masked under a sustained high key."""
    out=[];active=[]
    for a,b,p,tr in sorted(notes,key=lambda n:(n[0],-n[2])):
        if tr!=2:continue
        active=[(u,m) for u,m in active if u>a]
        # Give up to 34 ms to release a preceding note played legato.
        probe=min(time(b)-.001,time(a)+.034)
        exposed=not any(m>p and time(u)>probe for u,m in active)
        active.append((b,p))
        if not exposed:continue
        # Do not collapse an alternating turn just because the two voices
        # overlap briefly. The earlier finger has to remain held for 44 ms.
        start=a
        while out and out[-1][2]<p and time(a)-time(out[-1][3])<=.148 and time(out[-1][1])-time(a)>=.044:
            start=out.pop()[3]
        out.append((a,b,p,start))
    return [(a,p) for a,b,p,_ in out]

def _moving(cell):
    t,p,off=cell
    return (len(t)>=4 and off>=2 and t[-1]-t[0]>=.55
            and sum(a!=b for a,b in zip(p,p[1:]))>=3)

def _match(x,y):
    """Maximum number of monotone onset correspondences, then minimum error."""
    # Entries are count, negative total error and pairs of matched indices.
    prev=[(0,0.,())]*(len(y)+1)
    for i,a in enumerate(x):
        cur=[prev[0]]
        for j,b in enumerate(y):
            z=max(prev[j+1],cur[-1])
            if abs(a-b)<=.23:
                n,d,pairs=prev[j]
                z=max(z,(n+1,d-abs(a-b),pairs+((i,j),)))
            cur.append(z)
        prev=cur
    return prev[-1][-1]

def _similar(x,y):
    t,p,_=x;u,q,_=y
    if len(t)<3 or len(u)<3:return 0.
    pairs=_match(t,u)
    n=len(pairs)
    if n<3:return 0.
    offsets=[p[i]-q[j] for i,j in pairs]
    shift=median(offsets)
    pitch=mean(math.exp(-abs(d-shift)/1.5) for d in offsets)
    timing=mean(math.exp(-max(0.,abs(t[i]-u[j])-.035)/.23) for i,j in pairs)
    motion=0.
    for (i,j),(k,l) in zip(pairs,pairs[1:]):
        a=p[k]-p[i];b=q[l]-q[j]
        motion+=float(a*b>0 or a==b==0)
    coverage=2*n/(len(t)+len(u))
    value=coverage*(.24*timing+.43*pitch+.33*motion/(n-1))
    # Three correspondences alone are too short to establish a return.
    return min(value,.775) if n<4 else value

def _rotated(x):
    t,p,o=x
    return t,p[1:]+p[:1],o

def _rate(n,d):return n/d if d else None

def _summarize(counts):
    result={k:counts.get(k,0) for k in ('passes','bars','moving','eligible_previous','carry',
           'develop','drop','late_windows','late_moving','returns','rotated_returns',
           'off_position_windows','off_position_returns')}
    d=result['late_windows']
    result.update(return_rate=_rate(result['returns'],d),
       adjusted_rate=_rate(result['returns']-result['rotated_returns'],d),
       off_position_rate=_rate(result['off_position_returns'],result['off_position_windows']),
       rate_per_late_moving=_rate(result['returns'],result['late_moving']),
       carry_rate=_rate(result['carry'],result['eligible_previous']),
       development_rate=_rate(result['develop'],result['eligible_previous']),
       drop_rate=_rate(result['drop'],result['eligible_previous']))
    return result

def _remote(y,previous,sim):
    # A phrase must have fallen away from this slot. For each possible source
    # exclude both audible continuations and links via intermediate variants.
    best=None;peak=0.
    for i in reversed(range(len(previous))):
        x=previous[i]
        s=_similar(x,y)
        if s>=RETURN and i<=len(previous)-3 and _moving(x):
            intervening=max([peak]+[sim[i][k] for k in range(i+1,len(previous))])
            if intervening<LIVE and (not best or best[0]<s):
                best=(s,i,intervening)
        peak=max(peak,s)
        if peak>=LIVE:break
    return best

def _audit(notes,tempos,ppq,plans,meter):
    if not plans or meter<=0:raise ValueError('Need pass boundaries and positive meter')
    clock=keyaudit.clock(tempos)
    sec=lambda a:clock(a)/(ppq*1e6)
    starts=[round(r['start']*ppq) for r in plans]
    length=starts[1]-starts[0] if len(plans)>1 else round((plans[0]['end']-plans[0]['start'])*ppq)
    if length<=0 or any(abs(b-a-length)>1 for a,b in zip(starts,starts[1:])):
        raise ValueError('Expected a common repeated ground')
    bass=sorted((a,m) for a,b,m,tr in notes if tr==0)
    left=[]
    for start in starts:
        left.append([(a-start,p) for a,p in bass if start<=a<start+length])
    if not left[0] or any(len(u)!=len(left[0]) or any(p!=q or abs(a-b)>1 for (a,p),(b,q) in zip(u,left[0])) for u in left[1:]):
        raise ValueError('Bass or phase changed across passes')
    lead=_top(notes,sec)
    beats=[a for a,m in bass]
    spans=[]
    for start in starts:
        bars=[]
        for off in range(0,length,round(ppq*meter)):
            a=start+off;b=min(start+length,a+round(ppq*meter))
            ns=[(k,m) for k,m in lead if a<=k<b]
            count=0
            for k,m in ns:
                idx=bisect.bisect_right(beats,k)
                # Roll delays up to 160 ms after bass onsets are not counted
                # as additional melodic motion on the beat.
                if (not idx or sec(k)-sec(beats[idx-1])>.16) and (idx==len(beats) or sec(beats[idx])-sec(k)>.035):
                    count+=1
            bars.append(([(k-a)/ppq for k,m in ns],[m for k,m in ns],count))
        spans.append(bars)
    positions=len(spans[0])
    histories=[list(row) for row in zip(*spans)]
    similar=[]
    for column in histories:
        mat=[[0.]*len(starts) for _ in starts]
        for i,x in enumerate(column):
            for j in range(i):
                mat[j][i]=mat[i][j]=_similar(x,column[j])
        similar.append(mat)
    counts=Counter(passes=len(starts),bars=len(starts)*positions)
    examples=[];transitions=[]
    def at(i,j):
        t,p,_=spans[i][j]
        return dict(pass_number=i+1,bar=j+1,seconds=round(LEAD+sec(starts[i]+round(j*ppq*meter)+round(t[0]*ppq)),3),
                    pitches=p,onsets_q=[round(z,4) for z in t])
    for i,row in enumerate(spans):
        for j,y in enumerate(row):
            moving=_moving(y)
            counts['moving']+=moving
            if i and _moving(spans[i-1][j]):
                counts['eligible_previous']+=1
                value=similar[j][i-1][i]
                name='carry' if moving and value>=CARRY else 'develop' if moving and value>=LIVE else 'drop'
                counts[name]+=1
                transitions.append(dict(source=at(i-1,j),response=at(i,j) if y[0] else None,
                                        variation=i+1,bar=j+1,kind=name,similarity=round(value,4)))
            if i<3:continue
            counts['late_windows']+=1
            counts['off_position_windows']+=positions>1
            if not moving:continue
            counts['late_moving']+=1
            ret=_remote(y,histories[j][:i],similar[j])
            counts['rotated_returns']+=bool(_remote(_rotated(y),histories[j][:i],similar[j]))
            if positions>1:
                other=(j+1)%positions
                counts['off_position_returns']+=bool(_remote(y,histories[other][:i],similar[other]))
            if ret:
                value,index,gap=ret
                counts['returns']+=1
                examples.append(dict(source=at(index,j),response=at(i,j),passes_between=i-index-1,
                    similarity=round(value,4),strongest_intervening_match=round(gap,4)))
    examples.sort(key=lambda r:(-r['similarity'],-len(r['source']['pitches']),-r['passes_between']))
    return dict(summary=_summarize(counts),examples=examples,transitions=transitions,
                bass_attacks=[(a/ppq,m) for a,m in bass])

def analyze(midi,meta):
    """Read only pass boundaries and meter from meta. Extract bass and line from MIDI."""
    if not isinstance(meta,dict):meta=json.loads(Path(meta).read_text())
    raw=midi if isinstance(midi,bytes) else Path(midi).read_bytes()
    return _audit(*keyaudit.decode(raw),meta['plans'],meta['meter'])

def compare(pairs,dest=None):
    rows=[];totals=[Counter(),Counter()]
    for name,full,control,meta in pairs:
        a,b=analyze(full,meta),analyze(control,meta)
        if a['bass_attacks']!=b['bass_attacks']:
            raise ValueError('Paired bass MIDI differs in '+name)
        rows.append(dict(name=name,full=a,control=b))
        for z,side in zip(totals,(a,b)):
            z.update({k:v for k,v in side['summary'].items() if isinstance(v,int)})
    a,b=map(_summarize,totals)
    changes={}
    for key in ('return_rate','adjusted_rate','carry_rate','development_rate','drop_rate'):
        delta=[r['full']['summary'][key]-r['control']['summary'][key] for r in rows
               if None not in (r['full']['summary'][key],r['control']['summary'][key])]
        if delta:
            changes[key]=dict(mean_change=mean(delta),pairs=len(delta),wins=sum(x>0 for x in delta),
                              ties=sum(x==0 for x in delta),losses=sum(x<0 for x in delta))
    result=dict(method=METHOD,full=a,control=b,paired=changes,files=rows)
    if dest:Path(dest).write_text(json.dumps(result,indent=1,allow_nan=False))
    return result

def selftest():
    def simulate(patterns,phase=0,hidden=False):
        notes=[];plans=[]
        for i,pat in enumerate(patterns):
            t=i*3000
            plans.append(dict(start=i*3,end=(i+1)*3))
            notes.extend([(t,t+2800,45,0),(t,t+2800,55,2),(t+40,t+2800,59,2)])
            if hidden:notes.append((t,t+2850,82,2))
            if pat is None:
                notes.append((t+120,t+2800,64,2))
            else:
                for j,p in enumerate(pat):
                    n=t+j*500+int((phase if i==len(patterns)-1 and j%2 else 0))
                    notes.append((n,n+352,p,2))
        return _audit(notes,[(0,600000)],1000,plans,3)
    a=[69,72,71,69,74];b=[74,71,72,74,69]  # contour inversion
    assert simulate([None]*5)['summary']['moving']==0
    # Held lower voices leave the top exposed. A sustained high key masks it.
    assert simulate([a,None,b,a],hidden=True)['summary']['moving']==0
    assert simulate([a]*5)['summary']['carry']==4
    assert simulate([a]*5)['summary']['returns']==0
    assert simulate([a,None,a])['summary']['returns']==0
    assert simulate([a,None,a,a])['summary']['returns']==0
    result=simulate([a,None,b,[p-2 for p in a]],phase=83)
    z=result['summary']
    assert z['returns']==1 and z['rotated_returns']==0 and z['drop']>=1,z
    assert result['examples'][0]['passes_between']==2
    assert result['examples'][0]['source']['pitches']==a
    assert simulate([a,[69,72,67,72,74]])['summary']['develop']==1
    print('Soprano controls passed. Repeated block chords, masking, continuation, variation, absence and delayed transposed return.')

if __name__=='__main__':
    if sys.argv[1:]==['--test']:selftest()
    elif len(sys.argv)==3:
        print(json.dumps(analyze(*sys.argv[1:]),indent=1))
    elif len(sys.argv)==4:
        print(json.dumps(compare([('pair',*sys.argv[1:])]),indent=1))
    else:raise SystemExit('python3 ear.py --test | performance.mid [control.mid] metadata.json')
