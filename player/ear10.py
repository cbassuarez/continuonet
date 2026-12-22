"""Inspect register continuity and short answers from MIDI keys alone.

Analyzes the engine's four-track format-1 exports. Requires only keyaudit.py
and the standard library. No knowledge of inferred voices, seed or action
labels. python3 -B ear10.py --test or python3 -B ear10.py listening/*.mid
"""
from bisect import bisect_right
from collections import defaultdict, Counter
from pathlib import Path
from typing import NamedTuple
import json, sys
import keyaudit

METHOD = dict(
    cut='Distinct written bass onsets after the first. Optional extra figure changes in quarter notes. Counts of links and chains are distinct boundaries per register.',
    rank='Number of other RH keys above a key 95 ms after attack or 8 ms before its release if sooner. Track consecutive attacks of equal rank only. Rank zero is top. Every other rank is counted as inner.',
    link='Step of 1 or 2 semitones with attacks at least 55 ms apart. Allow up to 42 ms overlap or 180 ms gap. Incoming attack within 190 ms after the boundary. A chain crosses the boundary with at least two successive links.',
    neighbor='A–B–A, with middle attack away from bass by 65 ms, two steps taking 650 ms or less in total and at most 310 ms on the second step. Consecutive trills count once. Omit passing windows that simply extend a counted neighbor by one attack. Longer scalar windows may overlap.',
    passage='A–B–C in one direction with the same limits. The lower register always requires one specific higher key held across all three attacks. A top cell can be exposed without support.',
    continued='A further distinct step in this rank following the third attack, including at least one step across a boundary in the resulting four notes. A repeated two-note trill alone does not qualify.',
    partner='One other RH key held from within 45 ms of the first attack through at least 22 ms after the third. Must stay above all three pitches for inner, below all three for top.',
    dialog_opportunities='Destination cells with a held partner, and an earlier cell in the opposite register with the same shape class, a different bass window, roots 3–12 semitones apart in the expected direction and up to 6 quarters after the previous third attack.',
    dialog_relaxed='Destination neighbor where both onset spacings match within a factor of 1.5. Same direction or inverted. dialog_pass counts passing answers separately.',
    dialog='Both cells under held partners and both have a fourth step to a fresh pitch. All three signed step directions agree and individual onset spacings match within a factor of 1.4. Counts destinations, including passing cells.',
    dialog_control='Same opportunities and timing as dialog but every signed direction inverted. Inversion can be musically intentional. More than one match to a destination is possible. Do not sum overlapping counts.',
    limit='These are local coincidences in key-down data. Rank changes, exchanges, unmarked figure changes, larger leaps and delayed answers can be missed. Key position alone cannot identify intended voices, ornaments or causal influence.',
    time='Seconds include 130 ms of preroll. q denotes quarters from MIDI zero. Pitches are MIDI key numbers.')

class Key(NamedTuple):
    on:float
    off:float
    pitch:int
    tick:int

def ranks(keys):
    # A spread often contributes several distinct ranks at the probe.
    # If a late finger obscures an earlier one the overlap test also applies.
    live = []
    streams = defaultdict(list)
    for i,x in enumerate(keys):
        live = [y for y in live if y.off>x.on]
        higher = []
        probe = min(x.off-.008,x.on+.095)
        for y in live:
            if y.pitch>x.pitch and y.off>probe:higher.append(y)
        for j in range(i+1,len(keys)):
            y=keys[j]
            if y.on>probe:break
            if y.pitch>x.pitch and y.off>probe:higher.append(y)
        streams[len(higher)].append(x)
        live.append(x)
    return streams

def step(x,y):
    dt=y.on-x.on
    return (1<=abs(y.pitch-x.pitch)<=2 and dt>=.055
        and -min(.042,.40*dt)<=y.on-x.off<=min(.180,.66*dt))

def _audit(notes,tempos,ppq,boundaries_q=()):
    clock=keyaudit.clock(tempos)
    def sec(t):return clock(t)/(ppq*1e6)
    bass=sorted(set(a for a,b,m,h in notes if h==0))
    if not bass:raise ValueError('Written bass required')
    keys=sorted(Key(sec(a),sec(b),m,a) for a,b,m,h in notes if h==2)
    extra={round(q*ppq) for q in boundaries_q}
    end=max(b for a,b,m,h in notes)
    cuts=sorted(set(bass[1:])|{t for t in extra if bass[0]<t<end})
    beats=[sec(t) for t in bass]
    # Partner candidates by attack, including rolled attacks around the first note.
    partners={};live=[];j=0
    for x in keys:
        while j<len(keys) and keys[j].on<=x.on+.045:
            live.append(keys[j]);j+=1
        live=[y for y in live if y.off>x.on]
        partners[x]=tuple(live)
    def held(seq,rank):
        lo=min(x.pitch for x in seq);hi=max(x.pitch for x in seq)
        return sorted(y.pitch for y in partners[seq[0]]
            if y.off>=seq[-1].on+.022 and (y.pitch>hi if rank else y.pitch<lo))

    examples=defaultdict(list)
    crossed=defaultdict(set)
    counts=Counter(bass_boundaries=len(bass)-1,boundaries=len(cuts),right=len(keys),
             dialog_opportunities=0,dialog=0,dialog_control=0,dialog_relaxed=0,
             dialog_pass=0,dialog_neighbors=0,dialog_passes=0)
    cells=[]
    for reg in ('top','inner'):
        counts.update({reg+'_'+name:0 for name in
             ('links','chains','neighbors','passes','continued','pass_continued','supported_neighbors','supported_passes')})
    def describe(seq,rank):
        return dict(rank=rank,seconds=round(seq[0].on+.130,4),pitches=[x.pitch for x in seq],
            q=[round(x.tick/ppq,4) for x in seq],held=held(seq[:3],rank))
    def add(name,example):
        if len(examples[name])<6:examples[name].append(example)
    for rank,stream in ranks(keys).items():
        reg='inner_' if rank else 'top_'
        edges=[]
        for x,y in zip(stream,stream[1:]):
            edge=None
            if step(x,y):
                k=bisect_right(cuts,x.tick)
                if k<len(cuts) and cuts[k]<=y.tick and y.on-sec(cuts[k])<=.190:
                    edge=cuts[k]
                    crossed[reg+'links'].add(edge)
            edges.append(edge)
        last_trill=-10;skip_pass=-1
        for i,(x,y,z) in enumerate(zip(stream,stream[1:],stream[2:])):
            if not step(x,y) or not step(y,z):continue
            for edge in edges[i:i+2]:
                if edge is not None:crossed[reg+'chains'].add(edge)
            if z.on-x.on>.650 or z.on-y.on>.310:continue
            j=bisect_right(beats,y.on)
            if any(abs(y.on-t)<.065 for t in beats[max(0,j-1):j+1]):continue
            pitches=(x.pitch,y.pitch,z.pitch)
            if x.pitch==z.pitch:
                # Count one beginning for an uninterrupted oscillation.
                if i<=last_trill:
                    continue
                last_trill=i
                while last_trill+3<len(stream):
                    a,b,c=stream[last_trill+1:last_trill+4]
                    if c.pitch!=a.pitch or not step(b,c) or c.on-b.on>.310:break
                    last_trill+=1
                kind='neighbors'
            elif (y.pitch-x.pitch)*(z.pitch-y.pitch)>0:kind='passes'
            else:continue
            seq=[x,y,z];support=held(seq,rank)
            if rank and not support:continue
            if kind=='passes' and i==skip_pass:continue
            if kind=='neighbors':skip_pass=last_trill+1
            counts[reg+kind]+=1
            counts[reg+'supported_'+kind]+=bool(support)
            if i+3<len(stream):
                w=stream[i+3]
                if w.pitch not in pitches and step(z,w):
                    seq.append(w)
                    if any(e is not None for e in edges[i:i+3]):
                        name=reg+('continued' if kind=='neighbors' else 'pass_continued')
                        counts[name]+=1
                        add(name,describe(seq,rank))
            add(reg+kind,describe(seq,rank))
            cells.append((x.tick,rank,kind,seq,bool(support)))

    for name,v in crossed.items():counts[name]=len(v)
    cells.sort(key=lambda c:c[0])
    def rhythm(a,b,n,limit):
        return all(1/limit<=(a[k].on-a[k-1].on)/(b[k].on-b[k-1].on)<=limit
                   for k in range(1,n))
    for j,(t,rank,kind,b,supported) in enumerate(cells):
        if not supported:continue
        hits=set()
        for i in range(j-1,-1,-1):
            s,old,typ,a,support=cells[i]
            if bool(rank)==bool(old) or typ!=kind:continue
            if b[0].on-a[2].on<.115 or t-a[2].tick>6*ppq:continue
            if bisect_right(cuts,s)==bisect_right(cuts,t):continue
            if not 3<=(a[0].pitch-b[0].pitch)*(1 if rank else -1)<=12:continue
            hits.add('dialog_opportunities')
            if not rhythm(a,b,3,1.5):continue
            def record(key):
                if key in hits:return
                hits.add(key)
                add(key,dict(source=describe(a,old),answer=describe(b,rank)))
            record('dialog_relaxed' if kind=='neighbors' else 'dialog_pass')
            if not support or len(a)<4 or len(b)<4 or b[0].on<=a[3].on:continue
            if not rhythm(a,b,4,1.4):continue
            signs=[(a[k].pitch-a[k-1].pitch)*(b[k].pitch-b[k-1].pitch) for k in (1,2,3)]
            if min(signs)>0:
                record('dialog')
                hits.add('dialog_'+kind)
            if max(signs)<0:record('dialog_control')
        counts.update(hits)
    return dict(summary=dict(counts),examples=dict(examples))

def analyze(data,boundaries_q=()):
    """Accept bytes or file path. Optional extra figure onsets are absolute quarters."""
    raw=data if isinstance(data,(bytes,bytearray)) else Path(data).read_bytes()
    return _audit(*keyaudit.decode(raw),boundaries_q)

def survey(files):
    results={};summary=Counter()
    for path in files:
        v=analyze(path)
        results[Path(path).stem]=v
        summary.update(v['summary'])
    return dict(method=METHOD,summary=dict(summary),files=results)

def selftest():
    # One tick per ms. A rhyming exit crosses a new bass on each statement.
    def run(rh,edges=(0,630,1040,1530),extra=()):
        bass=[(t,t+360,44+i,0) for i,t in enumerate(edges)]
        return _audit(sorted(bass+rh),[(0,1000000)],1000,extra)['summary']
    def line(t,pitches,pace=155):
        return [(t+i*pace,t+(i+1)*pace-12,p,2) for i,p in enumerate(pitches)]
    lead=line(180,[72,74,72,71])+[(160,820,63,2)]
    answer=line(1080,[65,67,65,64])+[(1070,1730,72,2)]
    r=run(lead+answer)
    assert r['dialog']==r['dialog_opportunities']==r['dialog_relaxed']==1 and not r['dialog_control'],r
    assert r['top_links']==r['inner_links']==1 and r['top_continued']==r['inner_continued']==1,r
    assert not run(lead,edges=(0,))['top_continued']
    assert run(lead,edges=(0,),extra=[.630])['top_continued']==1
    # Same durations, reversed directions. Exact control qualifies in isolation.
    reverse=line(1080,[65,64,65,67])+[(1070,1730,72,2)]
    r=run(lead+reverse)
    assert r['dialog_control']==r['dialog_relaxed']==1 and not r['dialog'],r
    slow=line(1080,[65,67,65,64],270)+[(1070,2250,72,2)]
    r=run(lead+slow)
    assert r['dialog_opportunities']==1 and not (r['dialog_relaxed'] or r['dialog']),r
    # Withholding the sustained upper key eliminates an inner answer.
    assert not run(lead+answer[:-1])['dialog_opportunities']
    assert run(lead+answer[:-1])['top_neighbors']==2
    assert not run(lead+answer,edges=(0,))['dialog']
    passage=line(180,[72,71,69,67])+[(160,820,63,2)]
    reply=line(1080,[65,64,62,60])+[(1070,1730,72,2)]
    r=run(passage+reply)
    assert r['dialog_pass']==2 and r['dialog_passes']==r['inner_pass_continued']==1 and not r['dialog_relaxed'],r
    spread=[(150+90*i,900,p,2) for i,p in enumerate([60,62,64,65])]
    r=run(spread,edges=(0,240,330))
    assert not sum(r[k] for k in ('top_links','inner_links','top_passes','inner_passes')),r
    r=run(line(180,[72,74,72,74,72,74]))
    assert r['top_neighbors']==1 and not r['top_continued'],r
    r=run(line(180,[72,74,72,67]))
    assert r['top_neighbors']==1 and not r['top_continued'],r
    print('Register, extra figure, inversion, tempo, masking, passage, spread, trill and leap controls passed.')

if __name__=='__main__':
    if sys.argv[1:]==['--test']:selftest()
    else:print(json.dumps(survey(sys.argv[1:] or sorted(Path('listening').glob('*.mid'))),indent=1,allow_nan=False))
