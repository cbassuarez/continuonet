"""Compare sounding MIDI keys with the written bass and figures over time.

There is no assigned voice identity in this file. Nearby releases and attacks
supply possible stepwise paths, never a claim that a specific finger played
both. All thresholds are operational screens. They are not universal laws.
"""
import json,sys
from collections import Counter
from pathlib import Path
from bisect import bisect_left,bisect_right
from itertools import combinations
import keyaudit,figures

METHOD=dict(
    unit='One segment of a written bass. A 4-3 has two separate segments. Slots in examples are zero-based.',
    harmony='Explicit figures plus conventional implied members and the written bass pitch class. Either quality of an unwritten root-position third is provisionally allowed, but a split third is screened even then.',
    duration='Sweep all MIDI note starts and ends. Coverage is integrated through the performed tempo map. Each explicit interval contributes its own duration.',
    weak='Less than 20 percent sounding coverage of an explicit member. Arpeggiation can legitimately produce low coverage.',
    split_third='Both qualities above a common figured root for at least 80 ms when both are not prescribed. Roots use conventional inversion readings.',
    chromatic='A simultaneous semitone-class pair with a note outside the harmony, for at least 200 ms, without a connected stepwise path. Count once per outside note. Other semitone overlaps remain descriptive.',
    unsupported='An outside key held at least 330 ms and half a quarter or at least 250 ms and 60 percent of a segment, with no identified connection. Unfigured slots do not trigger this test.',
    connection='Adjacent hand attacks and releases within 175 ms, allowing 55 ms overlap. Check neighbors, passing motion, scalar chains, preparation, stepwise arrivals and anticipation.',
    resolution='Same bass class 4-3, 7-6, 9-8 and 6-5, plus dominant seventh to tonic third. Require downward step in register at the boundary. Preparation is descriptive when the preceding harmony allows the pitch.',
    hard='Number of distinct segments with a narrow alert. Overlapping alert counts do not add. Semitone-class pairs prescribed by the figure are excluded.',
    limit='Engineering thresholds over key-down intervals. A plausible step connection may involve different voices. Chord coverage, exposed dissonances and preparation are diagnostics, not a style verdict.')
FIELDS=('slots hard explicit missing weak split_third chromatic unsupported unresolved unprepared '
        'outside neighbor passing scale suspension anticipation step_resolution brief sustained '
        'semitone_pairs adjacent_semitone long_semitone wrong_third resolutions prepared '
        'slot_ms explicit_ms covered_ms simultaneous_ms outside_ms').split()

def _resolutions(a,b):
    pairs=[]
    same=a.b%12==b.b%12
    if same:
        for p,q in [(4,3),(7,6),(9,8),(6,5)]:
            if p in a.degrees and p not in b.degrees and q in b.degrees:
                pairs.append((a.degrees[p],b.degrees[q],p in (4,7,9)))
    if a.role=='7' and (b.b-a.b)%12==5 and 7 in a.degrees and 3 in b.degrees:
        pairs.append((a.degrees[7],b.degrees[3],False))
    return [(x,y,prep) for x,y,prep in pairs if (x-y)%12 in (1,2)]

def _root(s):
    degree={'6':6,'65':6,'64':4,'43':4,'42':2}.get(s.role)
    return s.degrees.get(degree,s.b%12)

def _allowed(s):
    tones=set(s.pcs)|{s.b%12}
    if s.role in ('53','7','_') and 3 not in dict(figures.stack(s.text)) and 3 in s.degrees:
        tones.update(((s.b+3)%12,(s.b+4)%12))
    return tones

def audit(notes,tempos,ppq,slots):
    """notes as (start tick, end tick, MIDI pitch, track), score slots from figures.read."""
    clock=keyaudit.clock(tempos)
    def ms(t):return clock(t)/(ppq*1000)
    notes=sorted(notes)
    bass=[(a,p) for a,b,p,h in notes if not h]
    expected=[(round(s.t*ppq),s.b) for s in slots if not s.part]
    if len(bass)!=len(expected) or any(p!=q or abs(a-t)>1 for (a,p),(t,q) in zip(bass,expected)):
        raise ValueError('Written bass disagrees with MIDI')
    stats=Counter(dict.fromkeys(FIELDS,0))
    events=[];alerts=[];harmony=[_allowed(s) for s in slots]
    on=sorted((ms(a),ms(b),p,h) for a,b,p,h in notes if h)
    off=sorted((b,a,p,h) for a,b,p,h in on)
    def adjacent(t,rows,hand,pitch,back):
        lo,hi=(-175,55) if back else (-55,175)
        start=bisect_left(rows,(t+lo,))
        stop=bisect_right(rows,(t+hi,float('inf')))
        return [(p,z) for x,z,p,h in rows[start:stop] if h==hand and 0<abs(pitch-p)<=2]
    def classify(a,b,p,h):
        before=adjacent(ms(a),off,h,p,True)
        after=adjacent(ms(b),on,h,p,False)
        prior=harmony[i-1] if i else set()
        following=harmony[i+1] if i+1<len(slots) else set()
        near=ms(b)>=ms(end)-175
        if near and p%12 in following and (b>end or
                  any(m==p and abs(x-end)<.14*ppq for x,y,m,tr in starts_next if tr==h)):
            return 'anticipation'
        for r,_ in after:
            if r%12 not in allowed and not (near and r%12 in following):continue
            if a<start and p%12 in prior and r<p:return 'suspension'
            for l,_ in before:
                if l%12 in allowed or (ms(a)<=ms(start)+175 and l%12 in prior):
                    if l==r:return 'neighbor'
                    if (p-l)*(r-p)>0:return 'passing'
        if any((p-l)*(r-p)>0 for l,_ in before for r,_ in after):return 'scale'
        if any(r%12 in allowed or (near and r%12 in following) for r,_ in after):return 'step_resolution'
        return ''
    starts=[a for a,b,p,h in notes]
    live=[];pos=0
    for i,s in enumerate(slots):
        start=round(s.t*ppq);end=round((s.t+s.d)*ppq)
        if end<=start:raise ValueError('Empty segment')
        allowed=harmony[i]
        live=[r for r in live if r[1]>start]
        while pos<len(notes) and notes[pos][0]<end:
            if notes[pos][1]>start:live.append(notes[pos])
            pos+=1
        rows=[(a,b,p,h) for a,b,p,h in live if h]
        starts_next=notes[bisect_left(starts,end):bisect_right(starts,end+round(.4*ppq))]
        duration=ms(end)-ms(start)
        stats['slot_ms']+=duration;stats['slots']+=1
        fields=dict(slot=i,event=s.event,bass=s.b,figure=s.text,seconds=round(.13+ms(start)/1000,4))
        flags=[]
        def report(kind,**e):
            stats[kind]+=1
            flags.append(dict(**fields,kind=kind,**e))
        points=sorted({start,end}|{t for a,b,m,h in rows for t in (a,b) if start<t<end})
        coverage=Counter()
        for a,b in zip(points,points[1:]):
            sounding={m%12 for x,z,m,h in rows if x<=a<z and m>s.b}
            d=ms(b)-ms(a)
            if sounding-allowed:stats['outside_ms']+=d
            if s.must and set(s.must)<=sounding:stats['simultaneous_ms']+=d
            for pc in s.must:
                if pc in sounding:coverage[pc]+=d
        for pc in s.must:
            stats['explicit']+=1;stats['covered_ms']+=coverage[pc];stats['explicit_ms']+=duration
            if coverage[pc]==0:report('missing',pc=pc)
            elif coverage[pc]<.2*duration:stats['weak']+=1
        root=_root(s); thirds={(root+3)%12,(root+4)%12}
        overlap={}
        for (a,b,p,h),(x,z,m,r) in combinations(live,2):
            if (p-m)%12 not in (1,11):continue
            split={p%12,m%12}==thirds and not thirds<=set(s.must)
            if {p%12,m%12}<=allowed and not split:continue
            t=max(a,x,start);u=min(b,z,end)
            if u<=t:continue
            dt=ms(u)-ms(t)
            stats['semitone_pairs']+=1
            stats['adjacent_semitone']+=abs(p-m)==1
            stats['long_semitone']+=dt>=200
            if split and dt>=80:
                report('split_third',pitches=[p,m],ms=round(dt,2))
            for key,other in [((a,b,p,h),m),((x,z,m,r),p)]:
                if key[3] and key[2]%12 not in allowed:
                    overlap[key]=max(overlap.get(key,(0,0)),(dt,other))
        for a,b,p,h in rows:
            if p%12 in allowed:continue
            t=max(a,start);u=min(b,end);dt=ms(u)-ms(t)
            long=(dt>=330 and (u-t)>=.5*ppq) or (dt>=250 and dt>=.60*duration)
            role=classify(a,b,p,h)
            collision,other=overlap.get((a,b,p,h),(0,None))
            info=dict(pitch=p,track=h,on_q=round(t/ppq,6),end_q=round(u/ppq,6),ms=round(dt,2),
                  role=role or 'unclassified',clash=other,overlap_ms=round(collision,2))
            events.append(dict(**fields,**info))
            stats['outside']+=1
            if role:stats[role]+=1
            stats['brief']+=dt<200
            stats['sustained']+=long
            if p%12 in thirds and allowed&thirds:stats['wrong_third']+=1
            if not role and s.role!='_':
                if collision>=200:report('chromatic',**info)
                if long:report('unsupported',**info)
        if i+1<len(slots):
            for pc,dest,prep in _resolutions(s,slots[i+1]):
                stats['resolutions']+=1
                froms=[(a,b,p) for a,b,p,h in rows if p%12==pc and p>s.b and
                       ms(end)-220<=ms(b)<=ms(end)+45]
                tos=[m for x,z,m,h in starts_next if h and m%12==dest and
                     ms(x)-ms(end)<=105 and m>slots[i+1].b]
                good=[(a,b,p) for a,b,p in froms if any(p-q in (1,2) for q in tos)]
                if not good:report('unresolved',pc=pc,target=dest)
                elif prep and i and pc in harmony[i-1]:
                    if any(ms(a)<ms(start)-15 and ms(b)>ms(start)+15 for a,b,p in good):
                        stats['prepared']+=1
                    else:
                        stats['unprepared']+=1
                        events.append(dict(**fields,role='unprepared',pc=pc))
        if flags:
            stats['hard']+=1
            alerts.extend(flags)
    if not slots:raise ValueError('Empty score')
    # Report both touched notes and notes that persist into the closing third
    # of the last written segment. These are observations above the final bass.
    window=start+round((end-start)*2/3)
    touched=sorted({p for a,b,p,h in rows})
    closing=sorted({p for a,b,p,h in rows if b>window})
    quality=sorted({(p-s.b)%12 for p in closing if (p-s.b)%12 in (3,4)})
    terminal=dict(bass=s.b,figure=s.text,third_written=3 in dict(figures.stack(s.text)),
           touched=touched,closing=closing,third_above_bass=quality)
    return dict(summary={k:round(v,3) for k,v in stats.items()},alerts=alerts,details=events,terminal=terminal)

def analyze(midi,meta):
    """Use only expanded written figures and key signature from metadata."""
    if not isinstance(meta,dict):meta=json.loads(Path(meta).read_text())
    raw=midi if isinstance(midi,bytes) else Path(midi).read_bytes()
    return audit(*keyaudit.decode(raw),figures.read(meta['expanded'],meta['sig'])['slots'])

def baseline(root):
    root=Path(root)
    totals=Counter();files={}
    for name in ('six','two','ground','ciaccona','passacaglia','passacaglia-organ','folie'):
        row=analyze(root/'listening'/(name+'.mid'),root/'results'/(name+'.json'))
        totals.update(row['summary']);files[name]=row
    return dict(method=METHOD,summary=dict(totals),files=files)

def selftest():
    def test(line,keys,sig=0):
        chart=figures.read(line,sig)
        notes=[(round(1000*a),round(1000*(a+d)),p,0) for p,a,d,f in chart['events']]
        notes.extend((a,b,p,2) for a,b,p in keys)
        return audit(notes,[(0,600000),(1500,500000)],1000,chart['slots'])
    triad=[(0,1990,64),(60,1950,67)]
    chord='C3:53*2'
    assert not test(chord,triad)['summary']['hard']
    wrong=test(chord,triad+[(310,980,63)])['summary']
    assert wrong['split_third']==wrong['chromatic']==wrong['unsupported']==wrong['hard']==1
    assert test(chord,[(0,940,63),(0,940,67)])['summary']['missing']==1
    assert test(chord,[(0,35,64),(0,1900,67)])['summary']['weak']==1
    # E flat and E natural in a first inversion of C.
    assert test('E3:6*2',[(0,1980,60),(0,1950,63)])['summary']['split_third']==1
    step=[(0,500,64),(510,765,65),(770,1890,64),(0,1990,67)]
    z=test(chord,step)['summary']
    assert z['neighbor']==1 and z['hard']==0
    z=test(chord,[(0,500,60),(510,750,62),(780,1940,64),(0,1900,67)])['summary']
    assert z['passing']==1 and z['hard']==0
    z=test(chord,[(0,440,64),(470,700,65),(720,920,67),
                  (940,1110,69),(1130,1350,71),(1370,1900,72)])['summary']
    assert z['scale']>0 and z['hard']==0
    # Simultaneous C and B are both written over C major seventh.
    z=test('C3:7*2',triad+[(0,1990,71),(0,1980,72)])['summary']
    assert z['chromatic']==z['hard']==z['semitone_pairs']==0
    line='F3:53 C3:4-3*2'
    keys=[(0,980,57),(0,980,60),(0,1975,65),(2000,2900,64)]
    z=test(line,keys)['summary']
    assert z['prepared']==z['resolutions']==1 and z['hard']==0
    z=test(line,keys[:2]+[(1000,1960,65),keys[3]])['summary']
    assert z['unprepared']==1 and z['hard']==0
    z=test(line,keys[:3]+[(2000,2980,76)])['summary']
    assert z['unresolved']==1 and not z['missing']
    z=test('F3:53 C3:53*2',keys+[(1000,2980,67)])['summary']
    assert z['suspension']==1 and not z['hard']
    z=test('C3:5*2',triad,-3)
    assert z['summary']['hard']==0 and z['terminal']['third_above_bass']==[4]
    assert test('C3:5*2',triad+[(0,1900,63)],-3)['summary']['split_third']==1
    assert test('C3:5b3*2',triad,-3)['summary']['wrong_third']==1
    assert test(chord,triad+[(0,1650,70)])['summary']['unsupported']==1
    print('Sonority controls passed for third quality, inversion, coverage, outside motion, preparation and resolution.')

if __name__=='__main__':
    if sys.argv[1:]==['--test']:selftest()
    elif sys.argv[1:]==['--baseline']:
        result=baseline('../v8')
        Path('results/sonority8-baseline.json').write_text(json.dumps(result,indent=1))
        print(result['summary'])
    elif len(sys.argv)==3:print(json.dumps(analyze(*sys.argv[1:]),indent=1))
    else:raise SystemExit('python3 sonority9.py --test | --baseline | take.mid metadata.json')
