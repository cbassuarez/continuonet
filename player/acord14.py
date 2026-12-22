"""Scan the original ACoRD key streams for complete two-key alternations.

Pitch-pair tracking crosses bass boundaries. No data here identify an
ornament sign, purpose or hand. Each body attack has at most one owner.
The position provides local context only. Use works 1-3 for fitting.
"""
from bisect import bisect_right
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
import json, hashlib

def _linked(x,y):
    # Compare release timing to the next attack. Overlap in the raw MIDI
    # can be substantial, especially at faster speeds.
    m,t,d=x;p,a,g=y
    dt=a-t
    return (.035<=dt<=.45 and min(d,g)>=.014 and
            -min(.078,.85*dt)<=a-t-d<=min(.105,.65*dt))

def _chains(raw,exclude):
    pair=defaultdict(list)
    for j,(p,a,d) in enumerate(raw):
        if p<48:continue
        for step in (1,2):
            for low in (p,p-step):
                if low>=48:pair[low,low+step].append(j)
    candidates=[]
    for (lo,hi),ids in pair.items():
        path=[]
        for j in ids+[None]:
            linked=False
            if path and j is not None and j not in exclude:
                i=path[-1];x=raw[i];y=raw[j]
                linked=(x[0]!=y[0] and _linked(x,y))
                if linked:
                    # A nearby third note between attacks is a competing
                    # route. Never skip a key inside the pair.
                    linked=not any(lo<=p<=hi or
                        (lo-2<=p<=hi+2 and x[1]+.027<t<y[1]-.027)
                        for p,t,d in raw[i+1:j])
            if not linked or (len(path)>1 and raw[j][1]-raw[path[-1]][1]>.255):
                if len(path)>=4:candidates.append(path)
                # A slow held note can prepare the next alternation.
                path=path[-1:] if linked else []
            if j is not None and j not in exclude:path.append(j)
    eligible=[]
    for seq in candidates:
        notes=[raw[j] for j in seq]
        gaps=[b[1]-a[1] for a,b in zip(notes,notes[1:])]
        if median(gaps[1:])>.178 or sum(gaps[1:])/(len(gaps)-1)>.188:continue
        if any(z[1]-x[1]<.082 or z[1]-x[1]-x[2]<.008 for x,z in zip(notes,notes[2:])):continue
        lo,hi=sorted([notes[0][0],notes[1][0]])
        a,b=notes[0][1],notes[-1][1]
        if hi-lo==2 and any(m==lo+1 and t<b+.02 and t+d>a-.02 for m,t,d in raw):continue
        # Inner voices are allowed. Reject apparent alternations formed
        # only by the edge notes of consecutive chord attacks.
        if all(any(j!=i and abs(raw[j][1]-raw[i][1])<.033 and raw[j][0]>=48
                   for j in range(max(0,i-6),min(len(raw),i+7))) for i in seq[1:-1]):continue
        eligible.append(seq)
    used=set();kept=[]
    for seq in sorted(eligible,key=lambda ix:(-len(ix),ix[0])):
        if used.intersection(seq):continue
        used.update(seq);kept.append(seq)
    return sorted(kept)

def _neighbor(raw,i,sign,exclude):
    # One unambiguous continuation, else unspecified. Context notes do
    # not enter the timing fit or the count of independent attacks.
    links=[]
    for j in range(i+sign,len(raw) if sign>0 else -1,sign):
        if abs(raw[j][1]-raw[i][1])>.28:break
        if j in exclude or raw[j][0]<48:continue
        x,y=sorted((i,j));u,v=raw[x],raw[y]
        if abs(u[0]-v[0]) not in (1,2) or not _linked(u,v):continue
        if any(abs(p-u[0])<=2 and u[1]+.025<t<v[1]-.025 for p,t,d in raw[x+1:y]):continue
        links.append(j)
    return links[0] if len(links)==1 else None

def _pulse(score,groups,present):
    periods=[];pulses=[]
    for i,(e,g) in enumerate(zip(score,groups)):
        pulses.append(median(periods[-6:]) if periods else .7)
        if i+1==len(groups):break
        h=groups[i+1]
        if (e['b'],g['t']) not in present or (score[i+1]['b'],h['t']) not in present:continue
        p=(h['t']-g['t'])/e['d']
        if .22<p<2.2 and abs(e['on']+e['d']-score[i+1]['on'])<1.e-6:periods.append(p)
    return pulses

def examples():
    import trajectories
    scores,takes,recordings=trajectories.inputs()
    for take in takes:
        tag=take['piece'],take['player'],take['take']
        raw=recordings[tag];score=scores[tag[0]];groups=take['groups']
        present={(p,t) for p,t,d in raw}
        anchors=[(g['t'],i) for i,(g,e) in enumerate(zip(groups,score)) if (e['b'],g['t']) in present]
        if not anchors:continue
        times=[t for t,i in anchors]
        assert times==sorted(times)
        marks={(score[i]['b'],t) for t,i in anchors}
        bass={i for i,(p,t,d) in enumerate(raw) if (p,t) in marks}
        pulse=_pulse(score,groups,present)
        previous=None
        for seq in _chains(raw,bass):
            keys=[raw[j][0] for j in seq];on=[raw[j][1] for j in seq]
            at=[bisect_right(times,t+.038)-1 for t in on]
            if min(at)<0:continue
            ix=[anchors[j][1] for j in at]
            if any(p<score[i]['b']+3 for p,i in zip(keys,ix)):continue
            i=ix[0];beat=pulse[i]
            if on[0]-times[at[0]]>max(4.,2*beat*score[i]['d']):continue
            if not any(min(abs(t-times[q]) for q in (k,k+1) if q<len(times))>.048 for t,k in zip(on[1:-1],at[1:-1])):continue
            d=1 if keys[1]>keys[0] else -1
            gaps=[round(b-a,6) for a,b in zip(on,on[1:])]
            inner=any(m>max(keys) and t<=on[1]+.030 and t+u>=on[-2]-.030 for m,t,u in raw)
            pre=_neighbor(raw,seq[0],-1,bass);exit=[]
            k=seq[-1]
            for _ in range(3):
                k=_neighbor(raw,k,1,bass)
                if k is None:break
                exit.append(k)
            def context(j):return [j,*raw[j]]
            yield dict(source=[*tag,i,seq],steps=[(j%2)*d for j in range(len(seq))],
                family='trill',origin='acord14',gaps=gaps,beat=beat,window=score[i]['d']*beat,
                previous=previous,keys=keys,on=on,durations=[raw[j][2] for j in seq],inner=inner,
                from_bass=round(on[0]-times[at[0]],6),score_positions=ix,
                before=context(pre) if pre is not None else None,after=[context(j) for j in exit])
            previous=median(gaps)

def summarize(rows,old):
    olds=[q for q in old if q['family']=='trill']
    def ids(q):
        w,p,t,i,ix=q['source']
        return {(w,p,t,j) for j in ix}
    prior=set().union(*(ids(q) for q in old))
    earlier=set().union(*(ids(q) for q in olds))
    matched=set().union(*(ids(q) for q in rows))
    return dict(chains=len(rows),attacks=len(matched),by_work=Counter(q['source'][0] for q in rows),
        by_player=Counter(q['source'][1] for q in rows),by_length=Counter(len(q['keys']) for q in rows),
        takes=len({tuple(q['source'][:3]) for q in rows}),inner=sum(q['inner'] for q in rows),
        across_bass=sum(len(set(q['score_positions']))>1 for q in rows),
        new_vs_all_v13=sum(not ids(q)&prior for q in rows),new_vs_v13_trills=sum(not ids(q)&earlier for q in rows),
        v13_trill_examples=len(olds),v13_trills_recovered=sum(bool(ids(q)&matched) for q in olds),
        has_step_out=sum(bool(q['after']) and q['after'][0][1] not in q['keys'][:2] for q in rows),
        sub145ms=sum(any(x+y<.145 for x,y in zip(q['gaps'],q['gaps'][1:])) for q in rows))
def _tests():
    def scan(keys,gaps,others=(),exclude=()):
        t=0.;notes=[]
        for k,p in enumerate(keys):
            notes.append((p,t,gaps[k] if k<len(gaps) else .4))
            if k<len(gaps):t+=gaps[k]
        data=sorted(notes+list(others),key=lambda n:n[1])
        return [[data[i][0] for i in ix] for ix in _chains(data,exclude)]
    body=[64,62]*4
    assert scan(body,[.116]*7)==[body]
    assert scan(body,[.102]*7,[(70,0,2.)])==[body]
    assert scan(body+[60,62],[.090]*9)==[body]
    assert scan(body[:4],[.354,.102,.121])==[body[:4]]
    assert not scan(body[:3],[.122,.119])
    assert not scan(body[:4],[.130,.120,.100],[(63,.145,.23)])
    assert not scan(body[:4],[.130,.120,.100],[(60,.18,.137)])
    assert not scan(body[:4],[.130,.120,.100],exclude={1})
    assert not scan([64,60]*3,[.102]*5)
    assert not scan(body,[.340]*7)
    assert not scan(body,[.098]*7,[(71,i*.098,.06)for i in range(8)])
    assert not scan(body,[.039]*7)
    assert not _linked((62,.1,.35),(61,.225,.20))

def verify(rows):
    import trajectories
    scores,takes,midi=trajectories.inputs()
    tags={(u['piece'],u['player'],u['take']):u['groups'] for u in takes}
    anchors={k:{(s['b'],g['t']) for s,g in zip(scores[k[0]],groups)}for k,groups in tags.items()}
    used=set();signatures=set();last={}
    for q in rows:
        w,p,t,i,ix=q['source'];k=(w,p,t)
        assert len(ix)>=4 and len(q['gaps'])==len(ix)-1 and ix==sorted(ix)
        assert q['previous']==last.get(k,(None,None))[1]
        if k in last:assert q['on'][0]>last[k][0]
        last[k]=q['on'][-1],median(q['gaps'])
        signature=(tuple(q['keys']),tuple(q['gaps']))
        assert signature not in signatures
        signatures.add(signature)
        for j,z in enumerate(ix):
            m,a,d=midi[k][z]
            assert (k,z) not in used and (m,a) not in anchors[k]
            used.add((k,z))
            assert (m,a,d)==(q['keys'][j],q['on'][j],q['durations'][j])
            assert m==q['keys'][j%2] and m>=48
            if j:
                assert round(a-q['on'][j-1],6)==q['gaps'][j-1]
                assert abs(m-q['keys'][j-1]) in (1,2)
        for y in ([q['before']] if q['before'] else [])+q['after']:
            assert y[1:]==midi[k][y[0]]
    return dict(takes=len(tags),original_attacks=sum(len(m)for m in midi.values()),
        disjoint_body_attacks=len(used),distinct_pitch_gap_signatures=len(signatures))

def main():
    import feather13
    _tests()
    rows=list(examples());old=list(feather13.examples())
    checks=verify(rows)
    summaries={}
    for name,works in [('fit',[1,2,3]),('held_out',[4,5])]:
        group=[r for r in rows if r['source'][0] in works]
        v=summarize(group,[r for r in old if r['source'][0] in works])
        v.update(distinct_bass_positions=len({(r['source'][0],r['source'][3])for r in group}),
            five_or_more=sum(len(r['keys'])>=5 for r in group),long_first_gap=sum(r['gaps'][0]>.255 for r in group))
        summaries[name]=v
        print(name, json.dumps(v))
    report=dict(source='ACoRD original MIDI in acord.zip. Attribution and terms in SOURCES.md.',
        archive_sha256=hashlib.sha256(Path('acord.zip').read_bytes()).hexdigest(),
        method=[
        'Read original key-downs and releases. Each source gives work, player code, take, local score index and zero-based note indices in align.load_midi order. All timings are seconds.',
        'Exclude aligned bass anchors and notes below C3 or less than three semitones above the local bass. A verified bass attack up to 38 ms after an onset may anchor it. Estimate beat from up to six preceding verified score intervals as in feather13. Use 0.7 seconds as the initial fallback.',
        'Track semitone and whole-tone pairs across written boundaries. Keep maximal alternating bodies with at least four attacks. First spacing can include preparation up to 450 ms. Later spacings are 35–255 ms with median at most 178 ms and mean at most 188 ms. Releases, same-key returns, intermediate pitches and coincident chord attacks constrain linkage. Prefer longer bodies in a collision.',
        'An inner designation requires a common upper key supporting the interior within 30 ms. It is evidence of upper support, not a known finger assignment. At least one interior attack is more than 48 ms from a bass anchor.',
        'An adjacent step is reported only when a single release-connected candidate is available. Context arrays hold original note index, pitch, start and duration. Missing context can be ambiguous and cannot label deliberate silence. Context notes are outside each training body. Previous is the median spacing of the last completed retained alternation in the take.',
        'Overlap with the older feather13 extraction means sharing at least one indexed MIDI attack. The new counts supersede the earlier counts for this instrument. Repeated takes of a piece are correlated.',
        'These contours are proxies for trills. The performer did not supply a sign. Some original same-key returns are shorter than the player allows. Transfer shape only within action limits.'],
        checks=checks,summary=summaries,examples=rows)
    Path('results/acord14.json').write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')
if __name__=='__main__':main()
