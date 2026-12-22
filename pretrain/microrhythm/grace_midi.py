"""MR04. Signed onsets and raw key releases of short approaches and clashes.
Run from the project root with the local ACoRD archive linked read-only.
No ornament, sounding voice, finger or intention is annotated in these rows.
"""
from bisect import bisect_left, bisect_right
from collections import Counter
import json
from pathlib import Path
from statistics import median

from pair_scan import (ROOT, ARCHIVE, SPLIT, align, scores, bar_map, metric,
                       verified, spans, digest)
import corpus

WORK=ROOT/'local/work'
OUT=ROOT/'local/rhythm/micro-04/midi'


def proposals(raw,j,near,pcs,lo,hi,bass,counts):
    """Use index order [graces...,principal], even for late brief contacts."""
    p,t,d=raw[j]
    candidates=[]
    for i in near:
        q,s,v=raw[i]
        if (abs(q-p) not in (1,2) or q%12 in pcs or q<bass+2 or
            not .010<=v<=.200 or not lo-.160<=s<hi-.010 or
            s+v>hi+.025 or s+v+.040>t+d):
            continue
        lead=round(t-s,6)
        if lead>.020:
            if lead>.160 or not -.060<=s+v-t<=.110:
                continue
            if any(abs(raw[k][0]-p)<=2 and s+.008<raw[k][1]<t-.008 for k in near):
                counts['intervening']+=1
                continue
            # Allow a consonant starting key on a two-step approach.
            prior=[]
            for k in near:
                z,a,h=raw[k]
                if (1<=abs(z-q)<=2 and (q-z)*(p-q)>0 and z>=bass+2
                    and .012<=s-a<=.160 and .010<=h<=.200 and a>=lo-.250
                    and -.060<=a+h-s<=.110 and t-a<=.285 and a+h+.040<=t+d
                    and not any(abs(raw[m][0]-q)<=2 and a+.008<raw[m][1]<s-.008 for m in near)):
                    prior.append(k)
            if len(prior)>1:
                counts['multiple_start']+=1
                continue
            ix=prior+[i,j]
            kind='double' if prior else 'single'
            mode='overlap' if any(raw[m][1]+raw[m][2]>raw[n][1] for m,n in zip(ix,ix[1:])) else 'sequential'
        else:
            if v>.160 or s<lo-.075:
                continue
            if min(t+d,s+v)-max(s,t)<.010:
                continue
            mode='simultaneous' if lead>=-.020 else 'held'
            kind='crush'
            ix=[i,j]
            # Require a second upper harmony contact sounding over the clash.
            if not any(k!=j and raw[k][0]%12 in pcs and raw[k][0]!=p and
                       raw[k][1]<=max(s,t)+.012 and raw[k][1]+raw[k][2]>=max(s,t)+.010
                       for k in near):
                counts['no_chord_support']+=1
                continue
        # Suppress nearby alternating returns and re-strikes. Distinct remote
        # voices are allowed to move while the grace is played.
        start=min(s,raw[ix[0]][1])
        end=max(s,t)
        keys={raw[m][0] for m in ix}
        if any(k not in ix and raw[k][0] in keys and start-.190<=raw[k][1]<=end+.190
               for k in near):
            counts['repeat_or_return']+=1
            continue
        candidates.append((kind,mode,ix))
        counts['proposed_'+kind]+=1
    return candidates


def measure(raw,ix):
    keys,on,durations=map(list,zip(*(raw[i] for i in ix)))
    off=[round(a+d,6) for a,d in zip(on,durations)]
    return dict(keys=keys,indices=ix,on=on,off=off,durations=durations,
                grace_keys=keys[:-1],principal_on=on[-1],onset=min(on),
                gaps=[round(b-a,6) for a,b in zip(on,on[1:])],
                signed_onsets=[round(a-on[-1],6) for a in on[:-1]],
                overlaps=[round(u-a,6) for u,a in zip(off,on[1:])],
                concurrent=[round(max(0,min(u,v)-max(a,b)),6)
                            for a,b,u,v in zip(on,on[1:],off,off[1:])])


def collect(take,score,raw,bars,counts):
    w,p,t=take['piece'],take['player'],take['take']
    ids,times=verified(score,take['groups'],raw)
    bass={j for j in ids if j is not None}
    clock=dict(spans(score,times))
    counts['verified_spans']+=len(clock)
    counts['unverified_or_rest']+=len(score)-1-len(clock)
    upper=[j for j,(k,a,d) in enumerate(raw) if j not in bass and k>=48]
    ts=[raw[j][1] for j in upper]
    ends=[raw[j][1]+raw[j][2] for j in upper]
    history=[]
    opportunities={}
    proposals_by_host={}
    for i,(a,b,q,written) in clock.items():
        e=score[i]
        if e['d']!=written:
            raise ValueError(i)
        for h,part in enumerate(e['parts']):
            lo=a+(b-a)*part['off']/written
            hi=lo+(b-a)*part['d']/written
            pcs=sorted(set(part['tones']+[e['b']%12]))
            bar,beat,meter=metric(bars,q+part['off'])
            for j in upper[bisect_left(ts,lo-.050):bisect_left(ts,hi-.050)]:
                k,at,d=raw[j]
                if k<e['b']+3 or k%12 not in pcs or d<.085:
                    continue
                assert j not in opportunities
                # Retain earlier held contacts for the chord-support test.
                near=[m for m,x in zip(upper,ends) if x>=at-.50 and raw[m][1]<=min(at+d+.20,hi+.20)]
                near=[m for m in near if raw[m][0]>e['b']+1]
                proposals_by_host[j]=proposals(raw,j,near,pcs,lo,hi,e['b'],counts)
                pulse=[v for end,v in history if end<=at]
                opportunities[j]=dict(work=w,player=p,take=t,split=SPLIT[w],track=f'acord-{w:03}-{p}-{t}',
                    position=i,score_id=e['id'],beat=beat,accent=beat==0,bar=bar,meter=meter,
                    bass=e['b'],bass_pc=e['b']%12,chord_pcs=pcs,principal=k,principal_pc=k%12,
                    pulse=round(median(pulse[-6:]),6) if pulse else .7,pulse_known=bool(pulse),
                    anchor_index=ids[i],anchor_on=a,anchor_off=round(a+raw[ids[i]][2],6),
                    next_anchor_index=ids[i+1],next_anchor_on=b,alignment=take['source'],
                    figure=part['fam'],figure_index=h,explicit=part['explicit'],multi=bool(e['multi']),
                    figure_on=round(lo,6),figure_end=round(hi,6),figure_duration=part['d'])
        history.append((b,(b-a)/written))
    # Reject competing hosts and ambiguous contacts. Never reuse an onset as
    # an independent principal exposure if it served as an earlier grace.
    claims=Counter(m for cand in proposals_by_host.values() for _,_,ix in cand for m in ix)
    for j,row in opportunities.items():
        candidates=proposals_by_host[j]
        if not candidates and j not in claims:
            kind,mode,ix='none',None,[j]
        elif len(candidates)==1 and all(claims[m]==1 for m in candidates[0][2]):
            kind,mode,ix=candidates[0]
        else:
            kind,mode,ix='ambiguous',None,[j]
        timing=measure(raw,ix)
        strict=mode is not None and max(timing['durations'][:-1])<=.160 and (
            min(timing['on'][:-1])>=row['figure_on']-.075)
        yield dict(**row,kind=kind,mode=mode,strict=strict,**timing)


def controls():
    def classify(raw,host):
        return [(k,m) for k,m,ix in proposals(raw,host,range(len(raw)),
                {0,4,7},0.,1.,48,Counter())]
    assert classify([(62,.01,.02),(64,.06,.35)],1)==[('single','sequential')]
    assert classify([(62,.01,.09),(64,.06,.35)],1)==[('single','overlap')]
    assert classify([(60,.01,.03),(62,.05,.03),(64,.10,.30)],2)==[('double','sequential')]
    assert classify([(60,.01,.06),(62,.05,.06),(64,.10,.30)],2)==[('double','overlap')]
    assert classify([(67,.0,.5),(64,.10,.35),(62,.103,.015)],1)==[('crush','simultaneous')]
    assert classify([(67,.0,.5),(64,.10,.35),(62,.22,.015)],1)==[('crush','held')]
    assert not classify([(64,.10,.35),(62,.11,.05)],0)
    assert not classify([(64,.0,.08),(62,.10,.10),(64,.20,.35)],2)
    assert not classify([(67,.04,.08),(64,.10,.35)],1)


def verify(r, raw):
    assert r['split']==SPLIT[r['work']]
    assert raw[r['anchor_index']][:2]==[r['bass'],r['anchor_on']]
    assert raw[r['next_anchor_index']][1]==r['next_anchor_on']
    assert r['principal']==r['keys'][-1] and r['principal_pc'] in r['chord_pcs']
    for k,t,d,u,j in zip(r['keys'],r['on'],r['durations'],r['off'],r['indices'],strict=True):
        assert raw[j]==[k,t,d] and round(t+d,6)==u and t<u
    if not r['grace_keys']:
        return
    assert r['grace_keys'][-1]%12 not in r['chord_pcs']
    assert max(r['off'][:-1])+.040<=r['off'][-1]+1e-6
    assert all(1<=abs(x-y)<=2 for x,y in zip(r['keys'],r['keys'][1:]))
    if r['kind']=='double':
        x,y,z=r['keys']
        assert (y-x)*(z-y)>0
    if r['kind']=='crush':
        assert min(r['concurrent'])>=.01
        assert (r['mode']=='simultaneous')==(abs(r['gaps'][0])<=.020)
    else:
        assert max(r['signed_onsets'])<-.020
        assert (r['mode']=='overlap')==(max(r['concurrent'])>0)


def describe(rows):
    return dict(n=len(rows),players=Counter(r['player'] for r in rows),
                works=Counter(r['work'] for r in rows),tracks=len({r['track'] for r in rows}),
                positions=len({(r['work'],r['position']) for r in rows}),
                strict=sum(r['strict'] for r in rows),
                held_bass=sum(r['anchor_on']<=r['on'][0]<r['anchor_off'] for r in rows),
                very_brief=sum(max(r['durations'][:-1])<=.080 for r in rows))


def main():
    controls()
    archive=WORK/'acord.zip'
    assert digest(archive)==ARCHIVE
    takes=json.loads((WORK/'aligned.json').read_text())
    music={k:corpus.prepare(seq,corpus.SIG[k]) for k,seq in scores(archive).items()}
    midi=align.readzip(archive)[1]
    bars=bar_map(archive)
    assert len(takes)==len(midi)==175
    assert {(u['piece'],u['player'],u['take']) for u in takes}==set(midi)
    rows=[]
    counts=Counter()
    for take in takes:
        w=take['piece']
        raw=midi[w,take['player'],take['take']]
        seen=set()
        for r in collect(take,music[w],raw,bars[w],counts):
            verify(r,raw)
            if r['kind']!='ambiguous':
                assert not seen.intersection(r['indices'])
                seen.update(r['indices'])
            rows.append(r)
    OUT.mkdir(parents=True,exist_ok=True)
    events=[r for r in rows if r['kind'] in ('single','double','crush')]
    hashes={}
    for name,subset in [('exposures',rows),('graces',events)]:
        path=OUT/(name+'.jsonl')
        path.write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in subset))
        hashes[name]=digest(path)
    print(len(events),len(rows),counts)
    print(Counter((r['split'],r['kind'],r['mode']) for r in rows))
    print(Counter((r['kind'],r['player']) for r in events))
    groups={}
    for split in ('train','dev','test'):
        subset=[r for r in rows if r['split']==split]
        g=[r for r in events if r['split']==split]
        groups[split]=dict(exposures=Counter(r['kind'] for r in subset),events=describe(g))
        for kind,mode in sorted({(r['kind'],r['mode']) for r in g}):
            groups[split][kind+' '+mode]=describe([r for r in g if r['kind']==kind and r['mode']==mode])
    examples=[]
    for kind,mode in sorted({(r['kind'],r['mode']) for r in events}):
        subset=[r for r in events if r['kind']==kind and r['mode']==mode and r['split']=='train']
        r=sorted(subset,key=lambda r:r['durations'][0])[len(subset)//2]
        raw=midi[r['work'],r['player'],r['take']]
        examples.append(dict(row=r,nearby=[(j,*raw[j]) for j in
            range(max(0,min(r['indices'])-3),min(len(raw),max(r['indices'])+3))]))
    (OUT/'examples.json').write_text(json.dumps(examples,indent=2)+'\n')
    report=dict(hashes=hashes,archive=ARCHIVE,alignment=digest(WORK/'aligned.json'),
        scripts={str(x.relative_to(ROOT)):digest(x) for x in [Path(__file__).resolve(),
            Path(__file__).resolve().with_name('pair_scan.py'),ROOT/'player/align.py',
            ROOT/'player/corpus.py',ROOT/'player/legacy/score.py']},counts=counts,groups=groups,
        notes=[
            'ACoRD CC BY-NC-SA 4.0. See player/SOURCES.md. Original MIDI indices follow align.load_midi. Seconds for key timing, quarters for written durations and beat. Players recur across works. These are detected motions, not genre, historical sign, intention, hand or fingering labels.',
            'Exposure is an attacked upper key of at least 85 ms, MIDI 48 or higher and three semitones or more above an actual matched bass key, in the interpreted chord. Its attack lies in the estimated figure interval shifted 50 ms early. Neighboring aligned bass notes must match raw key-downs and bound contiguous written time. Last bass notes and rests are omitted.',
            'Multiple figures over one bass use proportional timing by written length. Accent marks the written figure on the bar line, not a verified downbeat for the attack. Pulse is the median of up to six completed bass intervals at the principal onset, with a 700 ms fallback. It can follow a grace attack. Do not use retrospective observations as prospective features.',
            'An approach has one or two steps of 1 or 2 semitones in one direction. Only the last approaching pitch must fall outside the chord. Last lead exceeds 20 ms and is at most 160 ms. An extra step leads the next by 12 to 160 ms. Total lead up to 285 ms. Grace contacts 10 to 200 ms, up to 60 ms silence or 110 ms overlap. Any adjacent overlap marks the entire group overlap.',
            'The crush tag requires an additional upper harmony key at the clash and at least 10 ms actual concurrency. The nonchord note lasts 10 to 160 ms. Simultaneous means within 20 ms. Held means the earlier principal lasts through a subsequent nonchord touch, which can be far into the figure. Its onset is not an approach interval. Neither class establishes a deliberate acciaccatura.',
            'Each grace lifts at least 40 ms before its host. Exclude repeated body pitches within 190 ms, intervening nearby keys in approaches, and competing claims on a grace or host. Ambiguous records are excluded from the event set. None means no accepted proposal within these bounds. It may hide rejected motion, another voice or a missed ornament. Descriptive rates are conditional on observed long-enough host attacks.',
            'The lead into a figure is limited to 160 ms for a single, 250 ms for the start of a double and 75 ms for a clash. Strict also caps every grace at 160 ms and its anticipation at 75 ms. None of the seven observed doubles survive this narrower guard. Scalar divisions, chord rolls, mis-strikes, releases and voice crossings can resemble these classes.',
            'Arrays list grace contacts then principal even for later touches. Gaps are signed next attack minus attack. Signed_onsets are grace minus principal. Overlaps are release minus next attack in that order. Concurrent stores actual pairwise intersections. For a later touch use concurrent to measure the sounding clash. Examples are training cases near each observed class median by first contact duration.'
        ])
    (OUT/'audit.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    main()
