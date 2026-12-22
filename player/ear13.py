"""Read performed key motion from the four-track MIDI files.

python3 -B ear13.py --test
python3 -B ear13.py listening/*.mid > results/ear13.json

Requires only the standard library, keyaudit and the rank estimator in ear10.
"""
from bisect import bisect_right
from collections import Counter, defaultdict
from math import log
from pathlib import Path
from statistics import median
import json
import sys

from ear10 import Key, ranks
import keyaudit

METHOD = dict(
    inputs="Written bass and right-hand MIDI attacks and releases, PPQ and the tempo map. Ignore marker text and action labels. No artificial onset from clipping a tie. Example seconds include 130 ms lead-in.",
    links="Consecutive same-rank attacks a semitone or whole tone apart, separated by 58 to 495 ms and at most 0.70 quarter. Allow at most 36 ms overlap and 135 ms gap, additionally limited to 35% and 55% of spacing. Rank counts higher keys at 95 ms or 8 ms before release if sooner. Each inner gesture needs a common held higher pitch within each written bass window.",
    scales="Maximal one-direction chains of four or more attacks. Require a contiguous interval sequence in a rotation of the major or ascending melodic minor scale, in either direction. Reject the whole chain on a failed interval test. Reversals can share their pivot. Long means at least five attacks. Scale notes count unique attacks within each rank.",
    crossing="Cross means the run straddles a written bass onset. Land means the final step crosses a bass onset and arrives within 110 ms after it. Bound requires the exact tick. These are nested counts.",
    shapes="Scan each rank separately after reserving scalar steps. Require each ornamental step within 300 ms. Prefer maximal two-key alternations of at least four attacks, then turns (upper–home–lower–home, optionally preceded by home, or the inverse), then three-attack upper or lower bites. A suffix leaves the alternating pair for the other side of the final pitch and returns to that pitch. It belongs to the alternation. Do not share intervals between ornaments or count a trill as repeated bites.",
    trajectories="Use whole scales, turns and alternating bodies, excluding suffixes, of five or more attacks. For alternations measure overlapping full cycles between successive attacks of the same key, so consistent long–short pairs keep a level pulse. For scales and turns use individual gaps. Compare early, middle and late medians in thirds. Arch means both ends at least 18% longer than the middle. Acceleration or deceleration needs 20% endpoint contrast and a middle within 8% of the endpoint range. Level requires the full range within a factor 1.20. Other paths are mixed. Unqualified counts measure tick spacing relative to the pulse. Physical counts include tempo changes, in actual time. Gap sums always cover the original individual intervals in these trajectories, in microseconds and thousandths of a quarter.",
    pulse="Local samples use microseconds per quarter in force at successive written bass attacks. Macro samples integrate the exact tempo over consecutive full four-quarter windows between first and last bass attacks. For each scale of time, divide change_ppm by pairs and 10000 for mean absolute log change in percent. Fixed written durations cannot by themselves produce a tempo change.",
    limits="These are conservative MIDI shape tests. They cannot identify the sign, intended voice or expressive purpose. Changes of rank or support can hide real lines. Some chord successions can resemble gestures. Adjacent gestures can share a pivot attack. Tempo data include deliberate cadential holds."
)

CURVES = ('accel','decel','arch','level','mixed')
FIELDS = """right bass scales scale_notes scale_long scale_top scale_inner scale_cross
            scale_land scale_bound scale_up scale_down upper_bites lower_bites turns
            alternations suffixes trajectories scale_trajectories alt_trajectories turn_trajectories
            gap_count gap_us gap_milliq local_pairs local_change_ppm macro_pairs
            macro_change_ppm""".split()
FIELDS += [prefix+key for prefix in ('','scale_','alt_','turn_','physical_') for key in CURVES]


def _curve(gaps):
    third = max(1,round(len(gaps)/3))
    left = median(gaps[:third])
    mid = median(gaps[third:-third])
    right = median(gaps[-third:])
    if min(left,right) >= 1.18*mid:
        return 'arch'
    if min(left,right)/1.08 <= mid <= max(left,right)*1.08:
        if left >= 1.20*right:
            return 'accel'
        if right >= 1.20*left:
            return 'decel'
    return 'level' if max(gaps) <= 1.20*min(gaps) else 'mixed'


def _diatonic(seq):
    # Interval strings alone do not identify a key. Accept any compatible
    # mode and transposition. Never trim a chromatic prefix to force a fit.
    gaps = [abs(b.pitch-a.pitch) for a,b in zip(seq,seq[1:])]
    for mode in ((2,2,1,2,2,2,1),(2,1,2,2,2,2,1)):
        for start in range(7):
            if all(g==mode[(start+j)%7] for j,g in enumerate(gaps)):
                return True
    return False


def _link(a,b,ppq):
    space = b.on-a.on
    gap = b.on-a.off
    return (0 < abs(b.pitch-a.pitch) <= 2 and .058 <= space <= .495
            and b.tick-a.tick <= ppq*.70
            and -min(.036,.35*space) <= gap <= min(.135,.55*space))


def _tempo(c,tempos,ppq,bass,clock):
    ticks,periods = zip(*tempos)
    local = [periods[bisect_right(ticks,t)-1] for t in bass]
    width = 4*ppq
    macro = [(clock(t)-clock(t-width))/width
             for t in range(bass[0]+width,bass[-1]+1,width)]
    for name,values in [('local',local),('macro',macro)]:
        for x,y in zip(values,values[1:]):
            c[name+'_pairs']+=1
            c[name+'_change_ppm']+=round(1e6*abs(log(y/x)))


def _audit(notes,tempos,ppq):
    clock=keyaudit.clock(tempos)
    def sec(t):
        return clock(t)/(ppq*1.e6)
    bass=sorted({t for t,u,p,h in notes if h==0})
    if not bass:
        raise ValueError('Written bass required')
    rh=sorted(Key(sec(t),sec(u),p,t) for t,u,p,h in notes if h==2)
    counts=Counter(dict.fromkeys(FIELDS,0))
    counts.update(right=len(rh),bass=len(bass))
    _tempo(counts,tempos,ppq,bass,clock)
    examples=defaultdict(list)

    # A higher key must survive at least 20 ms into the last attack
    # in each bass window. This permits a change of support at a cadence.
    partners={}
    live=[];j=0
    for x in rh:
        while j<len(rh) and rh[j].on<=x.on+.050:
            live.append(rh[j])
            j+=1
        live=[n for n in live if n.off>x.on]
        partners[x]=tuple(live)
    def supported(seq,rank):
        if not rank:
            return True
        i=0
        while i<len(seq):
            k=bisect_right(bass,seq[i].tick)
            j=i+1
            while j<len(seq) and (k==len(bass) or seq[j].tick<bass[k]):
                j+=1
            high=max(n.pitch for n in seq[i:j])
            if not any(p.pitch>high and p.off>=seq[j-1].on+.020 for p in partners[seq[i]]):
                return False
            i=j
        return True

    def record(name,seq,rank):
        counts[name]+=1
        if len(examples[name])<3:
            examples[name].append(dict(
                rank=rank,seconds=round(seq[0].on+.130,4),
                q=[round(n.tick/ppq,5) for n in seq],
                midi=[n.pitch for n in seq],
                ms=[round(1000*(b.on-a.on),2) for a,b in zip(seq,seq[1:])],
                bass_q=[round(t/ppq,4) for t in bass[bisect_right(bass,seq[0].tick):bisect_right(bass,seq[-1].tick)]]))

    def trajectory(prefix,seq,rank):
        if len(seq)<5:
            return
        ticks=[b.tick-a.tick for a,b in zip(seq,seq[1:])]
        seconds=[b.on-a.on for a,b in zip(seq,seq[1:])]
        counts['gap_count']+=len(ticks)
        counts['gap_us']+=round(1.e6*sum(seconds))
        counts['gap_milliq']+=round(1000*sum(ticks)/ppq)
        if prefix=='alt_':
            # A–B–A and B–A–B cycles isolate rate from within-pair inequality.
            ticks=[b.tick-a.tick for a,b in zip(seq,seq[2:])]
            seconds=[b.on-a.on for a,b in zip(seq,seq[2:])]
        kind=_curve(ticks)
        counts['trajectories']+=1
        counts[prefix+'trajectories']+=1
        counts[prefix+kind]+=1
        counts['physical_'+_curve(seconds)]+=1
        record(kind,seq,rank)

    for rank,keys in sorted(ranks(rh).items()):
        linked=[_link(a,b,ppq) for a,b in zip(keys,keys[1:])]
        direction=[(1 if b.pitch>a.pitch else -1) if ok else 0
                   for a,b,ok in zip(keys,keys[1:],linked)]
        # Each signed edge belongs to only one maximal monotone chain.
        i=0
        used=set()
        scalar_steps=set()
        while i<len(direction):
            sign=direction[i]
            j=i+1
            while j<len(direction) and direction[j]==sign:
                j+=1
            seq=keys[i:j+1]
            i=j
            if not sign or len(seq)<4 or not _diatonic(seq) or not supported(seq,rank):
                continue
            used.update(seq)
            scalar_steps.update(range(j-len(seq)+1,j))
            record('scales',seq,rank)
            record('scale_inner' if rank else 'scale_top',seq,rank)
            counts['scale_up' if sign>0 else 'scale_down']+=1
            if len(seq)>=5:
                record('scale_long',seq,rank)
            last=bisect_right(bass,seq[-1].tick)-1
            if last>=0 and seq[0].tick<bass[last]:
                record('scale_cross',seq,rank)
                if seq[-2].tick<bass[last] and seq[-1].on-sec(bass[last])<=.110:
                    record('scale_land',seq,rank)
                    if seq[-1].tick==bass[last]:
                        counts['scale_bound']+=1
            trajectory('scale_',seq,rank)
        counts['scale_notes']+=len(used)

        quick=[ok and k not in scalar_steps and b.on-a.on<=.300
               for k,(a,b,ok) in enumerate(zip(keys,keys[1:],linked))]
        pitch=[x.pitch for x in keys]
        taken=set()
        def free(i,end):
            return all(quick[k] and k not in taken for k in range(i,end-1))
        # end is exclusive. A shared endpoint may start a new gesture.
        def claim(kind,i,end):
            seq=keys[i:end]
            if not supported(seq,rank):
                return False
            record(kind,seq,rank)
            taken.update(range(i,end-1))
            return True
        i=0
        while i+3<len(keys):
            j=i+2
            if quick[i]:
                while j<len(keys) and quick[j-1] and pitch[j]==pitch[j-2]:
                    j+=1
            if j-i<4:
                i+=1
                continue
            extra=(j+1<len(keys) and quick[j-1] and quick[j]
                   and pitch[j+1]==pitch[j-1]
                   and (pitch[j]-pitch[j-1])*(pitch[j-2]-pitch[j-1])<0)
            end=j+2 if extra else j
            if claim('alternations',i,end):
                trajectory('alt_',keys[i:j],rank)
                if extra:
                    record('suffixes',keys[i:end],rank)
            else:
                # A masked trill must not turn into a series of bites.
                taken.update(range(i,end-1))
            i=end-1

        for n in (5,4,3):
            for i in range(len(keys)-n+1):
                end=i+n
                if not free(i,end):
                    continue
                p=pitch[i:end]
                if n==3:
                    if p[0]==p[2]:
                        claim('upper_bites' if p[1]>p[0] else 'lower_bites',i,end)
                elif p[-1]==p[-3] and (n==4 or p[0]==p[-1]):
                    if (p[-4]-p[-1])*(p[-2]-p[-1])<0:
                        if claim('turns',i,end):
                            trajectory('turn_',keys[i:end],rank)

    return dict(summary={'ear_'+k:v for k,v in counts.items()},
                examples={'ear_'+k:v for k,v in examples.items()})


def analyze(data):
    raw=data if isinstance(data,(bytes,bytearray)) else Path(data).read_bytes()
    return _audit(*keyaudit.decode(raw))


def survey(paths):
    files={}
    totals=Counter()
    for f in paths:
        path=Path(f)
        if path.stem in files:
            raise ValueError('Duplicate stem in survey: '+path.stem)
        files[path.stem]=analyze(path)
        totals.update(files[path.stem]['summary'])
    return dict(method=METHOD,summary=dict(totals),files=files)


def selftest():
    # A quarter is 1000 ticks. Initial fixture tempo is one ms per tick.
    def run(rh=(),bass=(0,600),tempo=((0,1000000),)):
        lo=[(t,t+180,45,0) for t in bass]
        v=_audit(sorted(lo+list(rh)),tempo,1000)['summary']
        assert all(k.startswith('ear_') and type(x)==int for k,x in v.items())
        s={k[4:]:x for k,x in v.items()}
        assert s['scales']==s['scale_top']+s['scale_inner']==s['scale_up']+s['scale_down']
        assert s['scale_bound']<=s['scale_land']<=s['scale_cross']<=s['scales']
        assert s['trajectories']==sum(s[k] for k in CURVES)==sum(s['physical_'+k] for k in CURVES)
        assert s['trajectories']==sum(s[p+'_trajectories'] for p in ('scale','turn','alt'))
        return s

    def line(keys,gaps=None,start=0):
        if gaps is None:
            gaps=[120]*(len(keys)-1)
        assert len(gaps)==len(keys)-1
        result=[]
        for m,d in zip(keys,[*gaps,120]):
            result.append((start,start+d-12,m,2))
            start+=d
        return result

    scale=[60,62,64,65,67,69]
    up=line(scale)
    s=run(up)
    assert s['scales']==s['scale_long']==s['scale_bound']==s['level']==1,s
    assert s['scale_notes']==6 and s['scale_up']==1,s
    assert run(up,bass=(0,300))['scale_cross']==1
    assert run(up,bass=(0,300))['scale_land']==0
    assert run(up,bass=(0,540))['scale_land']==1
    assert run(up,bass=(0,540))['scale_bound']==0
    assert run(up+[(0,850,76,2)])['scale_inner']==1
    assert run(up+[(0,570,76,2),(600,850,77,2)])['scale_inner']==1
    assert run(line(scale[::-1]))['scale_down']==1
    assert run(line(scale[:4]))['scales']==1
    assert run(line(scale[:3]))['scales']==0
    for bad in ([60,61,62,63,64],[60,61,62,64,65,67],[60,62,65,67,69],
                [60,62,62,64,65],[60,62,64,62,60],[60,62,64,66,68,70]):
        assert not run(line(bad))['scales'],bad
    assert not run([(90*j,850,m,2) for j,m in enumerate(scale)])['scales']
    assert not run([(0,40,60,2),*line(scale[1:4],start=290)])['scales']
    assert not run([(0,900,60,2),*line(scale[1:4],start=100)])['scales']
    # Two scale directions share only their endpoint. The reversal by
    # itself must not manufacture a turn or either three-note bite.
    s=run(line(scale+scale[-2::-1]))
    assert s['scales']==2 and s['scale_notes']==11,s
    assert not s['turns']+s['upper_bites']+s['lower_bites'],s
    assert run(line([69,71,69]))['upper_bites']==1
    assert run(line([69,67,69]))['lower_bites']==1
    for melody in ([71,69,67,69],[69,71,69,67,69],[69,67,69,71,69]):
        s=run(line(melody))
        assert s['turns']==1 and not s['upper_bites']+s['lower_bites'],s
    s=run(line([69,71]*5+[69,67,69]))
    assert s['alternations']==s['suffixes']==s['trajectories']==1,s
    assert not s['turns']+s['upper_bites']+s['lower_bites'],s
    assert run(line([69,71]*3+[69]))['suffixes']==0
    # A sustained long–short pair has a steady cycle, whichever key begins.
    # Single-gap endpoint comparisons used to report acceleration or slowing.
    for pair in ([200,100],[100,200]):
        for n in (2,4):
            s=run(line([69,71]*n+[69],pair*n))
            assert s['alt_level']==s['level']==s['physical_level']==1,s
            assert s['gap_count']==2*n and s['gap_us']==300000*n,s
    for curve,spacing in [('accel',[230,180,150,110]),('decel',[110,150,180,230])]:
        s=run(line([69,71,69,71,69],spacing))
        assert s['alt_'+curve]==s['physical_'+curve]==1,s
    for curve,spacing in [('arch',[180,140,105,140,180]),
                          ('accel',[180,165,140,120,98]),
                          ('decel',[98,120,140,165,180])]:
        s=run(line(scale,spacing))
        assert s[curve]==s['physical_'+curve]==1,s
    # Actual seconds can speed up without any change in subdivisions.
    tempo=[(0,1000000),(240,700000)]
    s=run(up,tempo=tempo)
    assert s['level']==s['physical_accel']==1,s
    s=run(bass=(0,500,3500,4000,8000))
    assert s['macro_pairs']==1 and s['local_pairs']==4
    assert s['macro_change_ppm']==s['local_change_ppm']==0
    s=run(bass=(0,500,3500,4000,8000),tempo=[(0,1000000),(4000,500000)])
    assert s['macro_change_ppm']==s['local_change_ppm']==round(1e6*log(2)),s
    # Alternating local pulse cancels at the longer timescale.
    s=run(bass=range(0,8001,1000),tempo=[(i*1000,500000+(i%2)*50000) for i in range(9)])
    assert s['local_change_ppm']>0 and s['macro_change_ppm']==0,s

    # Explicit-status fixture built independently of the project writer.
    def track(body):
        data=bytes.fromhex(body+' 00ff2f00')
        return b'MTrk'+len(data).to_bytes(4,'big')+data
    raw=(bytes.fromhex('4d546864 00000006 0001 0004 03e8')+
         track('00ff51030f4240 00ff06056162636465')+
         track('00902d50 64802d00 8204902f50 64802f00')+track('')+
         track('00923c50 6c823c00 0c923e50 6c823e00 0c924050 6c824000 0c924150 6c824100'))
    audit=analyze(raw)
    assert audit==analyze(raw.replace(b'abcde',b'other'))
    assert audit['summary']['ear_scale_bound']==1
    print('Scale, rank, overlap, chromatic, ornament, suffix, curve, pulse and MIDI controls passed.')


if __name__=='__main__':
    if sys.argv[1:]==['--test']:
        selftest()
    else:
        paths=sys.argv[1:] or sorted(Path('listening').glob('*.mid'))
        print(json.dumps(survey(paths),indent=1,allow_nan=False))
