"""Count ornamental decisions audible in four-track performance MIDI.
No instructions, voicing plans, source identities or generated gesture labels.
See README.md for assumptions, score references and negative controls.
"""
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from functools import lru_cache
from statistics import median
from typing import NamedTuple
import keyaudit

FIELDS = ('slots room_slots rest_slots held_slots right gestures alternations long '
          'accelerating slowing anchored extended scalar_exits carries inner floor_plateau flat_end '
          'crossings five_even five_continuing five_isolated five_long_tail cycles adjacent distant restated '
          'reshaped shifted scalar_runs').split()

class Note(NamedTuple):
    a: int
    b: int
    p: int
    t: float
    end: float


def _chains(right):
    """Pair adjacent pitches close in release/attack time, without assigning
    permanent ranks. A fresh second cannot have two preceding keys and a
    release cannot predict two successors. Drop edges inside rolled chords.
    """
    edges = []
    for i,x in enumerate(right):
        for j in range(i+1,len(right)):
            y=right[j]
            dt=y.t-x.t
            if dt>740: break
            dy=abs(x.p-y.p)
            if not 1<=dy<=2 or dt<58 or min(x.end-x.t,y.end-y.t)<36: continue
            gap=y.t-x.end
            if not -min(34,.35*dt)<=gap<=min(150,.55*dt): continue
            if any(min(x.p,y.p)<=z.p<=max(x.p,y.p)
                   and x.a<z.a<y.a for z in right[i+1:j]): continue
            edges.append((abs(gap)+.012*dt+dy*4,i,j))
    successor={}
    consumed=set()
    for _,i,j in sorted(edges):
        if i not in successor and j not in consumed:
            successor[i]=j
            consumed.add(j)
    for i in range(len(right)):
        if i in consumed or i not in successor: continue
        line=[right[i]]
        while i in successor:
            i=successor[i]
            line.append(right[i])
        yield line


def _five(line,cuts,ppq,ms):
    """Check five consecutive connected attacks against a score unit,
    including the time left to its end. A–B–A–B–A + a held A is distinct.
    """
    for k in range(len(line)-4):
        group=line[k:k+5]
        start=group[0].a
        idx=bisect_right(cuts,start)-1
        windows={(start//w*w,w) for w in {ppq//2,ppq,2*ppq} if w}
        if 0<=idx<len(cuts)-1:
            windows.add((cuts[idx],cuts[idx+1]-cuts[idx]))
        for a,w in sorted(windows,key=lambda x:x[1]):
            if not 0<=start-a<=.055*w or group[-1].a>=a+w: continue
            if k and line[k-1].a>=a: continue
            if k+5<len(line) and line[k+5].a<a+w: continue
            if group[-1].b<a+.9*w: continue
            taps=[(x.a-a)/w for x in group]+[1.]
            gaps=[v-u for u,v in zip(taps,taps[1:])]
            if max(abs(x-j/5) for j,x in enumerate(taps))<=.05 and min(gaps)>=.136 and max(gaps)<=.265:
                name='five_even'
            elif gaps[-1]>=1.6*median(gaps[:-1]) and max(gaps[:-1])<=1.40*min(gaps[:-1]):
                name='five_long_tail'
            else: continue
            left=line[k-1] if k and group[0].t-line[k-1].t<=310 else None
            right=line[k+5] if k+5<len(line) and line[k+5].t-group[-1].t<=310 else None
            yield dict(kind=name,tick=start,pitches=[x.p for x in group],ticks=[x.a for x in group],
                       before=left.p if left else None,after=right.p if right else None,
                       window=[a,a+w],gaps_ms=[round(ms(y.a)-ms(x.a),2) for x,y in zip(group,group[1:])],
                       remaining_ms=round(ms(a+w)-group[-1].t,2))
            break


def _returns(line,slot,right,times,cuts):
    """Group each full alternating body once, then examine the continuation."""
    k=0
    while k+2<len(line):
        x,y,z=line[k:k+3]
        j=slot(x.a)
        if (z.p!=x.p or j!=slot(z.a) or z.t-y.t>310 or
            (y.t-x.t>310 and x.end-x.t<1.5*(z.t-y.t))):
            k+=1
            continue
        end=k+2
        while (end+1<len(line) and line[end+1].p==line[end-1].p
               and line[end+1].t-line[end].t<=310):
            end+=1
        # Avoid reading the apex alone of ascending and descending scales.
        if (end==k+2 and k>0 and end+1<len(line)
                and (x.p-line[k-1].p)*(y.p-x.p)>0
                and (line[end+1].p-z.p)*(z.p-y.p)>0):
            k+=1
            continue
        body=line[k:end+1]
        last=body[-1]
        after=line[end+1:end+3]
        intervals=[b.t-a.t for a,b in zip(body,body[1:])]
        core=intervals[1:]
        beat=median(core)
        shape='short'
        if len(body)>=6:
            n=len(core)//2
            ratio=median(core[-n:])/median(core[:n])
            shape='accelerating' if ratio<=.86 else 'slowing' if ratio>=1.16 else 'level'
        # A higher contact covering the whole prefix makes the moving part
        # unambiguously internal during those attacks. Retain its key.
        high=[h.p for h in right[:bisect_right(times,x.t+45)]
              if h.p>max(x.p,y.p) and h.end>=last.t+20]
        exit_steps=[b.p-a.p for a,b in zip([last]+after,after)]
        scalar=(len(exit_steps)==2 and exit_steps[0]*exit_steps[1]>0 and
                sum(map(abs,exit_steps))>=3 and after[-1].t-last.t<=800)
        extended=last.end-last.t>=1.5*beat
        anchored=x.end-x.t>=1.5*beat and intervals[0]>=1.55*beat
        carry=j+1<len(cuts) and slot(last.a)==j and last.b>cuts[j+1]
        # Inspect physical time, independently of score duration and the
        # generator's selected rhythm. Keep other flat endings visible too.
        streak=plateau=0
        for gap in intervals:
            streak=streak+1 if 83<=gap<=85 else 0
            plateau=max(plateau,streak)
        flat_end=len(intervals)>=4 and max(intervals[-4:])-min(intervals[-4:])<=2
        yield dict(kind='return',slot=j,tick=x.a,ticks=[n.a for n in body],pitches=[n.p for n in body],
                   length=len(body),above=high,inner=bool(high),direction=1 if y.p>x.p else -1,
                   gaps_ms=[round(g,2) for g in intervals],gate_ms=[round(n.end-n.t,2) for n in body],
                   floor_plateau=plateau>=4,floor_streak=plateau,flat_end=flat_end,
                   beat_ms=round(beat,2),shape=shape,anchored=anchored,extended=extended,
                   scalar_exits=scalar,exit_steps=exit_steps,carries=carry,crossings=slot(last.a)>j)
        k=end+1


def _repeats(total,examples,cycle,bass):
    if cycle is None:return []
    if type(cycle) is not int or cycle<=0:raise ValueError('Expected a positive count of bass attacks per cycle')
    count=len(bass)//cycle
    total['cycles']=count
    out=[dict(index=i,gestures=0,adjacent=0,distant=0,restated=0,reshaped=0,shifted=0) for i in range(count)]
    history={}
    for i,row in enumerate(out):
        if bass[i*cycle:(i+1)*cycle]!=bass[:cycle]:
            raise ValueError('Ground bass differs across complete cycles')
        now={}
        for e in examples:
            if e['kind']!='return':continue
            j,pos=divmod(e['slot'],cycle)
            if j!=i:continue
            row['gestures']+=1
            # One vote per position and orientation in a pass, even if a
            # flurry contains multiple gestures sharing the signature.
            key=(pos,e['direction'],e['inner'],e['length']>=4)
            if key in now: continue
            now[key]=e
            if cycle>1 and ((pos-1)%cycle,*key[1:]) in history:row['shifted']+=1
            if key not in history:continue
            old=history[key]
            lag=i-old['slot']//cycle
            row['adjacent' if lag==1 else 'distant']+=1
            same=all(e[k]==old[k] for k in ('length','shape','anchored','extended','scalar_exits'))
            ratio=e['beat_ms']/old['beat_ms']
            restated=same and .85<=ratio<=1/.85
            row['restated' if restated else 'reshaped']+=1
            e.update(previous_tick=old['tick'],lag=lag,restated=restated)
        history.update(now)
        for field in ('adjacent','distant','restated','reshaped','shifted'):total[field]+=row[field]
    return out


def analyze(data,cycle=None):
    notes,tempo,q=keyaudit.decode(data)
    clk=keyaudit.clock(tempo)
    @lru_cache(None)
    def ms(t):return clk(t)/(q*1000)
    cuts=[a for a,b,p,h in notes if h==0]
    bass=[p for a,b,p,h in notes if h==0]
    if not cuts or cuts[0]!=0 or any(y<=x for x,y in zip(cuts,cuts[1:])):
        raise ValueError('Expected one written bass attack per onset from zero')
    def slot(t):return bisect_right(cuts,t)-1
    right=sorted(Note(a,b,p,ms(a),ms(b)) for a,b,p,h in notes if h==2)
    times=[x.t for x in right]
    total=Counter(dict.fromkeys(FIELDS,0))
    total.update(slots=len(cuts),right=len(right))
    # Leave the first spread alone. Space after a chord includes a held
    # sonority as well as silence. Last slot ends at last actual release.
    for a,b in zip(cuts,cuts[1:]+[max(v for u,v,p,h in notes)]):
        threshold=ms(a)+min(170,.32*(ms(b)-ms(a)))
        if bisect_left(times,threshold)==bisect_left(times,ms(b)):
            total['room_slots']+=1
            mid=ms(a)+.55*(ms(b)-ms(a))
            held=any(x.end>mid for x in right[:bisect_right(times,mid)])
            total['held_slots' if held else 'rest_slots']+=1
    examples=[]
    for line in _chains(right):
        for event in _five(line,cuts,q,ms):
            total[event['kind']]+=1
            if event['kind']=='five_even':
                continuing=event['before'] is not None or event['after'] is not None
                total['five_continuing' if continuing else 'five_isolated']+=1
            event['slot']=slot(event['tick'])
            examples.append(event)
        for event in _returns(line,slot,right,times,cuts):
            total['gestures']+=1
            total['alternations']+=int(event['length']>=4)
            total['long']+=int(event['length']>=6)
            for label in ('anchored','extended','scalar_exits','carries','crossings','inner','flat_end','floor_plateau'):
                total[label]+=int(event[label])
            if event['shape'] in ('accelerating','slowing'):total[event['shape']]+=1
            examples.append(event)
        # A run requires at least four connected attacks in one direction.
        n=0
        sign=0
        for x,y in zip(line,line[1:]):
            d=y.p-x.p
            n=(n+1 if sign*d>0 else 1) if y.t-x.t<=380 else 0
            if n==3:total['scalar_runs']+=1
            sign=d
    examples.sort(key=lambda r:r['tick'])
    cycles=_repeats(total,examples,cycle,bass)
    return dict(summary=dict(total),examples=examples,cycles=cycles)


def compare(a,b):
    """Signed count differences b minus a. Supply matching prompts."""
    if a['summary']['slots']!=b['summary']['slots'] or len(a['cycles'])!=len(b['cycles']):
        raise ValueError('Incompatible bass or cycle counts')
    return {k:b['summary'][k]-a['summary'][k] for k in FIELDS}
