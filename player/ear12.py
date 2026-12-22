"""Rhythm audit using MIDI attacks, releases, tempo, bass and marker positions.

python3 -B ear12.py --test
python3 -B ear12.py listening/*.mid > results/ear12.json
"""
from bisect import bisect_right
from collections import Counter, defaultdict
from pathlib import Path
from typing import NamedTuple
import json
import sys

import keyaudit
from ear10 import Key, ranks

METHOD = dict(
    source="Four-track MIDI. Track 0 of the three keyboard tracks is written bass, track 2 right hand. Ignore marker contents. q denotes a quarter, times include 130 ms recording lead.",
    cells="Three consecutive attacks of the same register rank, with three distinct keys. Up to a major third then a step. 65 ms minimum spacings, total span 0.22 to 1.17 quarters. Allow 35 ms overlap or 145 ms gap, each also limited by spacing. Middle attack away from quarter and bass attacks by at least 48 ms. Select earliest nonoverlapping pairs of intervals per rank. A landing can begin another pair.",
    rank="Number of higher keys sounding at the earlier of 95 ms after attack and 8 ms before release, using ear10. Inner cells also require one sustained higher key. Pure two-key trills and sustained rolls are excluded.",
    contrast="Spreads are three successively rising or falling attacks within 240 ms, separated by at least 10 ms and held together for 45 ms. Alternations are four or more connected same-rank notes alternating between two keys a step apart, at most 300 ms per interval. Neither establishes intent.",
    subdivisions="Cells roughly filling a half-quarter or quarter (within 14 percent). Count each once. Runs count a cell followed by at least one further connected attack within 0.64 quarter. Count just one run per continuous sequence.",
    timing="For subdivisions measure the first inter-onset interval divided by both, using the performed tempo map. Even is 0.45–0.55, uneven long-first above 0.55 and below 0.70, dotted-like 0.70–0.81, reverse below 0.45 and at least 0.19. These are observed spacings, not notation or attribution to a style.",
    landings="Step from before a new written bass attack to within 110 ms after it. A separate count covers steps to a quarter boundary within 85 ms either side.",
    replies="For each cell consider earlier cells finishing by its onset, allowing 35 ms of asynchrony. Starts must occupy adjacent quarter windows or adjacent written bass windows, at most 3.2 quarters apart. Count destinations once per metric. A reply matches both quarter spacings within a factor of 1.22 and the performed split within 0.055. Transformed is the subset with a changed pitch sequence. Mirrored reverses a distinctly uneven split as a comparison.",
    repeats="Compare the same phase within 0.15 quarter across any earlier marked pass. Require equal marker spacing and identical written bass pitches and times. Ignore any coda. Apply the reply timing test and require matching directions for repeats. Diminution requires matching directions and both quarter spacings near half their previous size, using the same tolerances.",
    returns="Consecutive means a repeat from the previous pass. Return means the most recent matching rhythm and directions are at least three passes back. Retimed counts a matching contour with a comparable span (factor 1.22) but a split changed by at least 0.12. Unmatched intermediate occurrences can be missed.",
    limits="Local register continuity and rhythm coincidences only. Two intervals are weak evidence for recall. Different sources may match one destination. Long notes, off-grid runs, voice crossings, rearticulated accompaniment or unmarked changes over held bass can evade or confuse this audit."
)
FIELDS = """spreads alternations cells inner subdivisions half quarter runs even uneven dotted reverse
            landings beat_landings reply_opportunities replies transformed mirrored
            repeat_opportunities repeats consecutive returns retimed diminutions""".split()


class Cell(NamedTuple):
    rank: int
    keys: tuple
    start: float
    end: float
    gaps: tuple
    split: float
    directions: tuple
    bass: int


def _markers(raw):
    """Read timestamps of marker meta-events in the conductor track only."""
    pos = 22
    end = pos + int.from_bytes(raw[18:22], 'big')
    tick = 0
    def vlq():
        nonlocal pos
        n = 0
        for _ in range(4):
            b = raw[pos]
            pos += 1
            n = n * 128 + (b & 127)
            if b < 128:
                return n
        raise ValueError('Bad meta-event size')
    while pos < end:
        tick += vlq()
        if raw[pos] != 255:
            raise ValueError('Expected conductor meta-events')
        if raw[pos+1] == 6:
            yield tick
        pos += 2
        size = vlq()
        pos += size


def _period(starts, bass):
    if len(starts) < 2:
        return 0
    d = starts[1] - starts[0]
    if d <= 0 or any(abs(t-starts[0]-i*d)>1 for i,t in enumerate(starts)):
        return 0
    def pattern(t):
        return [(a-t,m) for a,m in bass if t <= a < t+d]
    expected = pattern(starts[0])
    if not expected or any(pattern(t) != expected for t in starts[1:]):
        return 0
    return d


def _connected(a,b):
    dt = b.on-a.on
    gap = b.on-a.off
    return (0 < abs(a.pitch-b.pitch) <= 4 and dt >= .065 and
            -min(.035,.35*dt) <= gap <= min(.145,.55*dt))


def _match(a,b,scale=1.,reverse=False):
    gaps = a.gaps[::-1] if reverse else a.gaps
    frac = 1.-a.split if reverse else a.split
    return abs(frac-b.split) <= .055 and all(
        1/1.22 <= y/(scale*x) <= 1.22 for x,y in zip(gaps,b.gaps))


def _audit(notes,tempos,ppq,markers=()):
    clock = keyaudit.clock(tempos)
    def sec(t):
        return clock(t)/(ppq*1e6)
    bass = sorted((t,m) for t,u,m,h in notes if h==0)
    if not bass:
        raise ValueError('Missing written bass')
    cuts = [t for t,m in bass]
    rh = sorted(Key(sec(a),sec(b),m,a) for a,b,m,h in notes if h==2)
    live = []
    partners = {}
    j = 0
    for x in rh:
        while j<len(rh) and rh[j].on<=x.on+.05:
            live.append(rh[j])
            j+=1
        live = [n for n in live if n.off>x.on]
        partners[x] = tuple(live)

    counts = Counter(dict.fromkeys(FIELDS,0))
    examples = defaultdict(list)
    def keys(seq):
        return dict(seconds=round(seq[0].on+.13,4),q=[round(n.tick/ppq,4) for n in seq],
                    midi=[n.pitch for n in seq])
    def describe(c):
        return dict(rank=c.rank,split=round(c.split,4),**keys(c.keys))
    def count(name,c,source=None,extension=()):
        counts[name]+=1
        if len(examples[name])<3:
            row = describe(c)
            if extension:
                row['continuation'] = keys(extension)
            if source:
                row = dict(source=describe(source),answer=row)
            examples[name].append(row)
    def separate(name,seq):
        counts[name]+=1
        if len(examples[name])<3:
            examples[name].append(keys(seq))
    def away(y):
        j = bisect_right(cuts,y.tick)
        near = cuts[max(0,j-1):j+1]+[round(y.tick/ppq)*ppq]
        return all(abs(y.on-sec(t))>=.048 for t in near)

    # Nonoverlapping triples. A spread requires all keys to remain down.
    stop = 0
    for i,(a,b,c) in enumerate(zip(rh,rh[1:],rh[2:])):
        if i<stop or min(b.on-a.on,c.on-b.on)<.010 or c.on-a.on>.240:
            continue
        if min(a.off,b.off,c.off)-c.on<.045: continue
        if (b.pitch-a.pitch)*(c.pitch-b.pitch)>0:
            stop=i+3
            separate('spreads',(a,b,c))

    cells = []
    for rank,stream in sorted(ranks(rh).items()):
        start=0
        for i,(a,b) in enumerate(zip(stream,stream[1:])):
            if not _connected(a,b) or abs(a.pitch-b.pitch)>2 or b.on-a.on>.3:
                start=i+1
            elif i>start and b.pitch!=stream[i-1].pitch:
                start=i
            if i-start==2:
                separate('alternations',stream[start:i+2])
        used = -1
        run_end = -1
        for i,(x,y,z) in enumerate(zip(stream,stream[1:],stream[2:])):
            if i<used or x.pitch==z.pitch or abs(y.pitch-z.pitch)>2:
                continue
            if not (_connected(x,y) and _connected(y,z) and away(y)):
                continue
            if not .22 <= (z.tick-x.tick)/ppq <= 1.17:
                continue
            if rank and not any(n.pitch>max(x.pitch,y.pitch,z.pitch) and
                    n.off>=z.on+.022 for n in partners[x]):
                continue
            used = i+2
            c = Cell(rank,(x,y,z),x.tick/ppq,z.tick/ppq,
                     ((y.tick-x.tick)/ppq,(z.tick-y.tick)/ppq),
                     (y.on-x.on)/(z.on-x.on),
                     (y.pitch>x.pitch,z.pitch>y.pitch),
                     bisect_right(cuts,x.tick)-1)
            cells.append(c)
            count('cells',c)
            if rank:
                count('inner',c)
            # One count per connected run, even when it has several cells.
            if i>=run_end:
                run_end = i+2
                while run_end+1<len(stream):
                    a,b = stream[run_end:run_end+2]
                    if not _connected(a,b) or b.tick-a.tick>.64*ppq:
                        break
                    run_end+=1
                if run_end-i>=3:
                    count('runs',c,extension=stream[i+3:run_end+1])
            k = bisect_right(cuts,y.tick)
            if k<len(cuts) and cuts[k]<=z.tick and z.on-sec(cuts[k])<=.110:
                count('landings',c)
            beat = round(c.end)*ppq
            if y.tick<beat and abs(z.on-sec(beat))<=.085:
                count('beat_landings',c)
            length = c.end-c.start
            if .43<=length<=.57 or .86<=length<=1.14:
                count('subdivisions',c)
                count('half' if length<.6 else 'quarter',c)
                r = c.split
                if .45<=r<=.55: count('even',c)
                elif .55<r<.70: count('uneven',c)
                elif .70<=r<=.81: count('dotted',c)
                elif .19<=r<.45: count('reverse',c)

    starts = tuple(markers)
    period = _period(starts,bass)
    history = defaultdict(list)
    cells.sort(key=lambda c:(c.start,c.rank))
    for i,b in enumerate(cells):
        hits = set()
        def once(name,a):
            if name not in hits:
                count(name,b,a)
                hits.add(name)
        for j in range(i-1,-1,-1):
            a = cells[j]
            if b.start-a.start>3.2: break
            if a.keys[-1].on>b.keys[0].on+.035: continue
            if int(b.start)-int(a.start)!=1 and b.bass-a.bass!=1: continue
            once('reply_opportunities',a)
            if _match(a,b):
                once('replies',a)
                if [n.pitch for n in a.keys]!=[n.pitch for n in b.keys]:
                    once('transformed',a)
            if abs(a.split-.5)>.08 and _match(a,b,reverse=True):
                once('mirrored',a)
        if not period: continue
        p = bisect_right(starts,b.keys[0].tick)-1
        if p<0 or b.keys[-1].tick>starts[p]+period: continue
        phase = (b.keys[0].tick-starts[p])/ppq
        nearest = None
        for k in range(round(phase*4)-1,round(phase*4)+2):
            for old,pos,a in reversed(history[k]):
                if old>=p or abs(phase-pos)>.15: continue
                once('repeat_opportunities',a)
                if a.directions!=b.directions: continue
                if _match(a,b):
                    if nearest is None or nearest[0]<old:
                        nearest=old,a
                if abs(a.split-b.split)>=.12 and 1/1.22<=sum(b.gaps)/sum(a.gaps)<=1.22:
                    once('retimed',a)
                if _match(a,b,.5): once('diminutions',a)
        if nearest:
            old,a=nearest
            once('repeats',a)
            if p-old==1: once('consecutive',a)
            if p-old>=3: once('returns',a)
        history[round(phase*4)].append((p,phase,b))
    return dict(summary={'rhythm_'+k:n for k,n in counts.items()},
                examples={'rhythm_'+k:v for k,v in examples.items()})


def analyze(data):
    raw = data if isinstance(data,(bytes,bytearray)) else Path(data).read_bytes()
    return _audit(*keyaudit.decode(raw),tuple(_markers(raw)))


def survey(files):
    result = {}
    total = Counter()
    for f in files:
        row = analyze(f)
        result[Path(f).stem] = row
        total.update(row['summary'])
    return dict(method=METHOD,summary=dict(total),files=result)


def selftest():
    # 1 ms per tick. These examples do not depend on any performance model.
    def play(rh,bass=(0,1000),tempos=((0,1000000),),markers=()):
        lo=[(t,t+240,45,0) for t in bass]
        s=_audit(sorted(rh+lo),tempos,1000,markers)['summary']
        assert all(type(n)==int for n in s.values())
        return {k.removeprefix('rhythm_'):v for k,v in s.items()}

    def line(t,ns=(67,69,71),gaps=(300,200)):
        assert len(gaps)+1==len(ns)
        seq=[]
        for m,d in zip(ns,(*gaps,150)):
            seq.append((t,t+d-12,m,2))
            t+=d
        return seq

    lead=line(500)
    s=play(lead)
    assert s['cells']==s['half']==s['uneven']==s['landings']==s['beat_landings']==1,s
    assert play(lead+[(410,1290,79,2)])['inner']==1
    assert play(lead,tempos=((0,1000000),(800,500000)))['dotted']==1
    assert play(line(0,gaps=(750,250)))['dotted']==1
    assert play(line(0,gaps=(250,250)))['even']==1
    assert play(line(0,gaps=(125,375)))['reverse']==1
    assert not play(line(0,gaps=(250,250)),bass=(0,250,500))['cells']
    # A genuine run, a sustained spread, two-key oscillation and silence.
    s=play(line(0,(67,69,71,72,74),(250,)*4))
    assert s['cells']==2 and s['runs']==1,s
    for ns in ((67,69,71),(71,69,67)):
        s=play([(80*i,450,m,2) for i,m in enumerate(ns)])
        assert s['spreads']==1 and not s['cells'],s
    s=play(line(0,(67,69)*5,(120,)*9))
    assert s['alternations']==1 and not s['cells'],s
    assert not play([])['cells']
    assert not play(line(0,(67,69,67)))['cells']
    assert not play([(0,30,67,2),*line(0)[1:]])['cells']
    # Same rhythm and changed melody. Reverse the timing in the control.
    s=play(lead+line(1500,(71,69,67)))
    assert s['reply_opportunities']==s['replies']==s['transformed']==1 and not s['mirrored'],s
    s=play(lead+line(1500,(71,69,67),(200,300)))
    assert s['reply_opportunities']==s['mirrored']==1 and not s['replies'],s
    assert not play(lead+line(2500),bass=(0,1000,2000))['replies']
    # Same phase, later statement and a contraction. Moving the marker
    # away from the bass or removing the marks must disable comparison.
    loop=lead+line(2500)+line(4500,gaps=(150,100))
    s=play(loop,bass=(0,2000,4000),markers=(0,2000,4000))
    assert s['repeat_opportunities']==2 and s['repeats']==s['diminutions']==1,s
    assert s['consecutive']==1 and not s['returns'],s
    starts=(0,2000,4000,6000)
    s=play(lead+line(2500,gaps=(200,300))+line(6500),bass=starts,markers=starts)
    assert s['returns']==s['repeats']==1 and not s['consecutive'] and s['retimed']==2,s
    assert not play(loop,bass=(0,2000,4000))['repeat_opportunities']
    assert not play(loop,bass=(0,1900,4000),markers=(0,2000,4000))['repeat_opportunities']
    # Explicit-status conductor and key tracks, encoded independently.
    # Marker descriptions are opaque, including arbitrary non-ASCII bytes.
    def track(data):
        body=bytes.fromhex(data+' 00ff2f00')
        return b'MTrk'+len(body).to_bytes(4,'big')+body
    def fixture(label):
        return (bytes.fromhex('4d546864 00000006 0001 0004 03e8')+
            track('00ff51030f4240 00ff0602 '+label+' 8768ff0602 0001')+
            track('00902d50 64802d00 8704902d50 64802d00')+
            track('')+track('00924550 8170824500 0a924750 8170824700 0a924850 64824800'
                            ' 8310924550 8170824500 0a924750 8170824700 0a924850 64824800'))
    raw=fixture('4131')
    assert list(_markers(raw))==[0,1000]
    s=analyze(raw)
    assert s==analyze(fixture('ff00')) and s['summary']['rhythm_repeats']==1,s
    print('MIDI spacing, tempo, masking, step, spread, alternation, reply, phase, contraction and marker controls passed.')


if __name__=='__main__':
    if sys.argv[1:]==['--test']:
        selftest()
    else:
        paths=sys.argv[1:] or sorted(Path('listening').glob('*.mid'))
        print(json.dumps(survey(paths),indent=1,allow_nan=False))
