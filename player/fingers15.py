"""Exact contact-to-finger search for the player. See FINGERING.md for
the assumed hand, contact model and the limits of a feasible witness.
The solver sees only actual MIDI attacks, releases, tracks and tempi.
"""
from functools import lru_cache
from pathlib import Path
from itertools import combinations
import json,sys
import keyaudit

# Mirror pitch order for the left hand. Index zero is unused.
# Thumb, index, middle, ring, little finger. The simultaneous limits
# use practical spans, capped at the octave.
MAX = ((0,0,0,0,0,0),
       (0,0,10,12,12,12),
       (0,0,0,5,7,10),
       (0,0,0,0,4,7),
       (0,0,0,0,0,5))
RELAXED = ((0,0,0,0,0,0),
           (0,0,5,7,9,10),
           (0,0,0,2,4,6),
           (0,0,0,0,2,4),
           (0,0,0,0,0,2))
FINGERS = (1,2,3,4,5)
BLACK = (1,3,6,8,10)
# Tenths of a white-key width, with raised keys half way between naturals.
def pos(p):return 70*(p//12)+(0,5,10,15,20,30,35,40,45,50,55,60)[p%12]

@lru_cache(512)
def _overlap(distance):
    # Row f of the result gives the eligible fingers on the arriving
    # key given a held f. Positive distance is towards the little finger.
    costs=[]
    for f in range(6):
        row=[-1]*6
        if f:
            for g in FINGERS:
                if (g-f)*distance<=0:continue
                i,j=sorted((f,g))
                d=abs(distance)
                if d>MAX[i][j] or ((i,j)==(2,5) and d<2):continue
                row[g]=max(0,d-RELAXED[i][j])**2+max(0,j-i-d)
        costs.append(tuple(row))
    return tuple(costs)

@lru_cache(4096)
def _released(distance,can_reuse,shift):
    # A finger released a few ms earlier is still near the old key.
    # Allow unheld fingers to pass one another between successive steps.
    costs=[]
    for f in range(6):
        row=[-1]*6
        if f:
            for g in FINGERS:
                if f==g:
                    if can_reuse:row[g]=0 if distance==0 else 3
                    continue
                i,j=sorted((f,g))
                d=distance if f<g else -distance
                crossover=(0,0,5,4,3,1)[j] if i==1 else 2
                if -crossover-shift<=d<=MAX[i][j]+1+shift:
                    row[g]=0 if d>0 else 1
        costs.append(tuple(row))
    return tuple(costs)

def _graph(notes,time,unit,orient):
    """Precompute pair restrictions and the last attack needing each finger."""
    last=list(range(len(notes)))
    edges=[]
    # At 127 semitones the flight allowance is below 930 ms. Shorten
    # the lookback to the actual range of this hand where possible.
    span=max((p for a,b,p,h in notes),default=0)-min((p for a,b,p,h in notes),default=0)
    lookback=max(120,34+8*span)*unit
    recent=[]
    for j,(a,b,p,h) in enumerate(notes):
        now=time(a)
        recent=[z for z in recent if z[2]+lookback>now]
        inc=[]
        for i,on,off,q in recent:
            d=orient*(p-q)
            gap=now-off
            if gap<0:rule=_overlap(d)
            else:
                free=(now-on>=120*unit and gap>=(24+abs(pos(p)-pos(q)))*unit)
                shift=gap//(8*unit)
                if free and shift>=abs(d):continue
                rule=_released(d,free,shift)
            last[i]=j
            inc.append((i,rule))
        edges.append(inc)
        recent.append((j,now,time(b),p))
    return edges,last

def _failure(hand,row,reason,notes):
    return dict(hand=hand,tick=row[0],reason=reason,
                attack=list(row),notes=[list(z) for z in notes])

def _hand(hand,notes,time,unit):
    # The frontier contains exactly those earlier fingers with at least
    # one future constraint. Equivalent prefixes share all future options.
    edges,last=_graph(notes,time,unit,1 if hand=='R' else -1)
    states={(): (0,None)}
    active=[]
    for j,note in enumerate(notes):
        a,b,p,h=note
        joins=[(active.index(i),r) for i,r in edges[j]]
        keep=[k for k,i in enumerate(active) if last[i]>j]
        remember=last[j]>j
        future={}
        bias=(0,2,0,0,1,2) if p%12 in BLACK else (0,0,0,0,1,1)
        for key,(cost,path) in states.items():
            rows=[rule[key[k]] for k,rule in joins]
            prev=tuple(key[k] for k in keep)
            for f in FINGERS:
                score=cost+bias[f]
                for row in rows:
                    if row[f]<0:break
                    score+=row[f]
                else:
                    nxt=prev+(f,) if remember else prev
                    top=future.get(nxt)
                    if top is None or score<top[0]:future[nxt]=(score,(path,f))
        if not future:
            live=[notes[i] for i in active if notes[i][1]>a]+[note]
            # Keep recent releases in the witness, including a pivot
            # used as a bridge into a different section of the keyboard.
            related=[notes[i] for i in active]+[note]
            reason='no_continuous_fingering'
            if len(live)>5:reason='finger_count'
            elif max(z[2] for z in live)-min(z[2] for z in live)>12:reason='span'
            elif len(live)>1:
                ps=sorted((z[2] for z in live),reverse=(hand=='L'))
                if not any(all(_overlap((ps[v]-ps[u])*(1 if hand=='R' else -1))[fs[u]][fs[v]]>=0
                               for u,v in combinations(range(len(ps)),2))
                           for fs in combinations(FINGERS,len(ps))):reason='grip'
            return [],_failure(hand,note,reason,related)
        states=future
        active=[active[k] for k in keep]
        if remember:active.append(j)
    path=states[()][1]
    output=[]
    for a,b,p,h in reversed(notes):
        path,f=path
        output.append(dict(tick=a,end=b,pitch=p,track=h,hand=hand,finger=f))
    return output[::-1],None

def solve(notes,tempo,ppq):
    """Return a complete witness or the earliest obstruction per hand.
    The separate keyaudit scan governs the instrument's repetition limits.
    """
    time=keyaudit.clock(tempo)
    notes=sorted(tuple(map(int,z)) for z in notes)
    active=[];parts={'L':[],'R':[]}
    failures=[];assignments=[]
    for row in notes:
        a,b,p,h=row
        hand='R' if h==2 else 'L'
        if a<0 or b<=a or not 0<=p<128 or h not in (0,1,2):
            raise ValueError('Expected positive MIDI intervals on tracks 0, 1 and 2')
        active=[n for n in active if n[1]>a]
        for n in active:
            if p==n[2] or (h==2)!=(n[3]==2) and (p>n[2])!=(h==2):
                reason='key_overlap' if p==n[2] else 'hand_crossing'
                failures.append(_failure(hand,row,reason,[n,row]))
                return dict(passed=False,failures=failures,assignments=[])
        active.append(row);parts[hand].append(row)
    for hand,part in parts.items():
        rows,error=_hand(hand,part,time,1000*int(ppq))
        if error:failures.append(error)
        assignments.extend(rows)
    failures.sort(key=lambda u:u['tick'])
    assignments.sort(key=lambda u:(u['tick'],u['end'],u['pitch'],u['track']))
    return dict(passed=not failures,failures=failures,assignments=[] if failures else assignments)

def verify(notes,tempo,ppq,assignments):
    """Replay a witness against the original conductor and every contact
    pair. Direct check with no frontier, preceding score, DP or cost codes.
    """
    raw=sorted(tuple(n) for n in notes)
    rows=sorted((v['tick'],v['end'],v['pitch'],v['track'],v['finger'],v['hand'])
                for v in assignments)
    if raw!=[n[:4] for n in rows]:return False
    time=keyaudit.clock(tempo)
    clock={t:time(t) for n in raw for t in n[:2]}
    ms=1000*ppq
    for j,(a,b,p,h,f,side) in enumerate(rows):
        if a<0 or b<=a or h not in (0,1,2) or not 0<=p<=127:return False
        if side!=('R' if h==2 else 'L') or f not in FINGERS:return False
        for x,y,q,k,g,other in rows[:j]:
            if side!=other:
                if y>a and (q>=p if side=='R' else q<=p):return False
                continue
            gap=clock[a]-clock[y]
            direction=(p-q) if side=='R' else (q-p)
            if f==g:
                if (clock[a]-clock[x]<120*ms or
                    gap<(24+abs(pos(p)-pos(q)))*ms):return False
                continue
            i,l=min(g,f),max(g,f)
            span=direction if g<f else -direction
            if y>a:
                minimum=2 if (i,l)==(2,5) else 1
                if not minimum<=span<=MAX[i][l]:return False
            else:
                crossing={2:5,3:4,4:3,5:1}[l] if i==1 else 2
                allowance=gap//(8*ms)
                if not -crossing-allowance<=span<=MAX[i][l]+1+allowance:
                    return False
    return True

def releases(notes,tempo,ppq,protected=frozenset(),cut=0,minimum=None):
    """Find the smallest total release advance satisfying the contact
    constraints. Never change an attack, hand, protected endpoint or
    minimum retained duration of 45 ms. Optional minimum maps (attack,
    pitch,track) to an earlier release limit, in ticks. This function
    returns [] if already feasible and None when
    these edits alone cannot solve the input.
    """
    from bisect import bisect_right
    notes=sorted(tuple(map(int,n)) for n in notes)
    status=solve(notes,tempo,ppq)
    if status['passed']:return []
    if any(f['hand']!='R' or f['reason'] in ('hand_crossing','key_overlap')
           for f in status['failures']):return None
    rh=[n for n in notes if n[3]==2]
    time=keyaudit.clock(tempo)
    unit=1000*int(ppq)
    ticks,periods=zip(*tempo)
    starts=[time(t) for t in ticks]
    def floor_tick(when):
        if when<0:return -1
        j=bisect_right(starts,when)-1
        return ticks[j]+(when-starts[j])//periods[j]
    edges,last=_graph(rh,time,unit,1)
    # For each earlier finger and incoming finger, compute the latest
    # feasible release. Future restrictions can only advance it further.
    # A live note may need to become a released note at a later join.
    limit=[]
    for x,y,q,h in rh:
        floor=minimum.get((x,q,h),0) if minimum else 0
        threshold=max(cut,floor,floor_tick(time(x)+45*unit-1)+1)
        limit.append(y if (x,q,h) in protected else min(y,threshold))
    # The path stores only actual edits. The key retains the release
    # and the finger of each earlier note with a remaining constraint.
    states={(): (0,None)}
    active=[]
    span=max(n[2] for n in rh)-min(n[2] for n in rh)
    # Once every subsequent key in this hand is reachable, its old
    # endpoint has no remaining effect on any future transition.
    coast=max(120,34+8*span)*unit
    for j,note in enumerate(rh):
        a,b,p,h=note
        now=time(a)
        joins=[[] for _ in range(6)]
        for i,rule in edges[j]:
            x,y,q,_=rh[i]
            k=active.index(i)
            d=p-q
            reuse=floor_tick(now-(24+abs(pos(p)-pos(q)))*unit)
            if now-time(x)<120*unit:reuse=-1
            for f in FINGERS:
                ends=[-1]*6
                for g in FINGERS:
                    if rule[g][f]>=0:end=y
                    elif f==g:end=reuse
                    else:
                        lo,hi=sorted((f,g))
                        crossing=(0,0,5,4,3,1)[hi] if lo==1 else 2
                        span=d if g<f else -d
                        shift=max(0,-crossing-span,span-MAX[lo][hi]-1)
                        end=floor_tick(now-shift*8*unit)
                    if end>=limit[i]:ends[g]=min(y,end)
                joins[f].append((k,i,ends))
        keep=[k for k,i in enumerate(active) if last[i]>j]
        remember=last[j]>j
        future={}
        for key,(cost,path) in states.items():
            for f in FINGERS:
                score=cost;changes=path;candidate=list(key)
                for k,i,latest in joins[f]:
                    g,current=key[k]
                    if not g:continue
                    end=latest[g]
                    if end<0:break
                    if end<current:
                        candidate[k]=(g,end)
                        score+=time(current)-time(end)
                        changes=(changes,i,end)
                else:
                    nxt=tuple((0,0) if z[0] and now-time(z[1])>=coast else z
                              for z in (candidate[k] for k in keep))
                    if remember:nxt+=((f,b),)
                    top=future.get(nxt)
                    if top is None or score<top[0]:future[nxt]=(score,changes)
        if not future:return None
        states=future
        active=[active[k] for k in keep]
        if remember:active.append(j)
    changes=states[()][1];chosen={}
    while changes:
        changes,i,end=changes
        chosen.setdefault(i,end)
    return [(*rh[i],end) for i,end in sorted(chosen.items())]


def test():
    # One tick = one millisecond unless changed by the conductor.
    conductor=[(0,1000000)]
    nchecked=0
    def check(rows,expected,tempo=conductor):
        nonlocal nchecked
        d=solve(rows,tempo,1000)
        assert d['passed']==expected,(rows,expected,d)
        assert bool(d['failures'])!=expected
        if expected:
            assert verify(rows,tempo,1000,d['assignments'])
        else:
            assert not d['assignments']
        nchecked+=1
        return d
    # Finger 2 is the only free finger reaching either interior pitch
    # between the held octave. Each grip separately is possible.
    octave=[(0,830,60,2),(0,830,72,2)]
    lower=(100,344,62,2)
    upper=(360,531,63,2)
    check(octave+[lower],True)
    check(octave+[upper],True)
    check(octave+[lower,upper],False)
    check(octave+[lower,upper],True,[(0,1000000),(340,3000000)])
    check(octave+[(100,303,62,2),upper],True)
    check(octave+[(100,303,61,2)],False)
    check([(0,501,60+p,2) for p in [0,3,5,7,10,12]],False)
    check([(0,500,60,2),(100,600,73,2)],False)
    check([(0,500,60,0),(100,600,59,2)],False)
    check([(0,500,60,1),(100,600,60,2)],False)
    check([(0,500,44,0),(500,1000,44,1)],True)
    check([(0,500,50,2),(505,1000,78,2)],False)
    check([(0,500,50,2),(720,1000,78,2)],True)
    check([(0,320,62,2),(60,380,65,2),(200,400,69,2),(401,500,71,2)],True)
    check([(0,500,60,0),(0,500,48,1),(20,480,59,1)],False)
    check([(0,500,60,0),(0,500,48,1),(20,480,58,1)],True)
    tremolo=[(0,810,60,2),(0,810,64,2)]+[(i*100,i*100+85,69+i%2,2) for i in range(8)]
    d=check(tremolo,True)
    witness=d['assignments']
    witness[-1]['finger']=witness[-2]['finger']
    assert not verify(tremolo,conductor,1000,witness)
    assert not verify(tremolo,conductor,1000,witness[:-1])
    # Hold the outer fingers through an octave and reserve both
    # sounding support keys. At 1 ms per tick natural D and raised
    # E-flat are five tenths of a key apart.
    guarded={(0,60,2),(0,72,2)}
    case=octave+[lower,upper]
    row=releases(case,conductor,1000,protected=guarded)
    assert row==[(*lower,331)],row
    assert releases(case,conductor,1000,protected=guarded,cut=331)==row
    assert releases(case,conductor,1000,protected=guarded,cut=332) is None
    assert releases(case,conductor,1000,guarded,minimum={(100,62,2):332}) is None
    assert releases(case,conductor,1000,protected=guarded|{(100,62,2)}) is None
    assert releases(case,conductor,1000,protected=guarded,cut=501) is None
    assert releases(octave,conductor,1000)==[]
    # No shortening fixes the same finger striking a different key in
    # 98 ms. A sub-45 ms release also cannot be shortened further.
    assert releases(octave+[(262,341,62,2),upper],conductor,1000,guarded) is None
    assert releases(octave+[(328,354,62,2),upper],conductor,1000,guarded) is None
    check(octave+[(100,331,62,2),upper],True)
    check(octave+[(100,332,62,2),upper],False)
    # Compare the optimizer with brute enumeration on small examples.
    import random
    from itertools import product
    rng=random.Random(5962)
    for trial in range(48):
        side='L' if trial%2 else 'R'
        events=[]
        for k in range(4):
            a=rng.randrange(0,350,10)
            events.append((a,a+rng.randrange(50,430,10),rng.randrange(52,68),
                           2 if side=='R' else rng.randrange(2)))
        feasible=any(verify(events,conductor,1000,
                     [dict(tick=a,end=b,pitch=m,track=h,hand=side,finger=f)
                      for (a,b,m,h),f in zip(events,trial)])
                     for trial in product(FINGERS,repeat=4))
        check(events,feasible)
    # Coarse 20 ms ticks permit exhaustive enumeration of release
    # losses. Check the optimum on small, bounded examples.
    rng=random.Random(64112)
    solved=0
    losses=sorted(product(range(3),repeat=4),key=sum)
    for _ in range(80):
        example=sorted((a,a+rng.randrange(4,10),p,2)
                       for a,p in zip([0,1,5,6],rng.sample(range(55,70),4)))
        floors={(a,p,h):b-2 for a,b,p,h in example}
        fixes=releases(example,conductor,50,minimum=floors)
        actual=sum(b-e for a,b,p,h,e in fixes) if fixes is not None else None
        optimum=None
        for trial in losses:
            proposed=[(a,b-k,p,h) for (a,b,p,h),k in zip(example,trial)]
            if solve(proposed,conductor,50)['passed']:
                optimum=sum(trial)
                break
        assert actual==optimum,(example,fixes,actual,optimum)
        solved+=int(bool(fixes))
    assert solved
    print('Contact fixtures passed',nchecked,'including 48 comparisons with enumeration')
    print('Release optima agreed on 80 bounded cases including',solved,'nonempty solutions')

def survey(paths):
    summary={'files':0,'passed':0,'assigned_attacks':0}
    records={}
    for f in paths:
        notes,tempo,ppq=keyaudit.decode(Path(f).read_bytes())
        out=solve(notes,tempo,ppq)
        if out['passed']:
            if not verify(notes,tempo,ppq,out['assignments']):
                raise ValueError('Witness disagrees with MIDI in '+str(f))
            summary['passed']+=1
            summary['assigned_attacks']+=len(notes)
        summary['files']+=1
        records[str(f)]=out
    return dict(summary=summary,files=records)

if __name__=='__main__':
    if '--test' in sys.argv:test()
    else:print(json.dumps(survey(sys.argv[1:] or sorted(Path('listening').glob('*.mid')))))
