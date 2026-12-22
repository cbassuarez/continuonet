"""Independent direction check against ACoRD keyboard MIDI, without fitting.

A principal-return label requires both the recorded contour and a compatible
arrival harmony. No pitch alone proves the performer intended an ornament.
The exported context on the far side of a return is retrospective.
"""
from collections import Counter
from pathlib import Path
import json

from pair_scan import (ROOT, ARCHIVE, SPLIT, align, scores, bar_map, metric,
                       verified, extract, digest)
from short_scan import collect
import corpus

WORK = ROOT/'local/work'
OUT = ROOT/'local/rhythm/micro-03/midi'


def contact(raw, i):
    p,t,d = raw[i]
    return dict(index=i, key=p, on=t, off=round(t+d,6))


def adjacent(raw, i, direction, bass):
    """Require a unique release-connected neighbor outside the entire figure.

    The check refers to the endpoint, never to the interior neighbor's pitch.
    A held upper part can coexist with the linked voice. Missing is distinct
    from a repeated pitch. Retain candidate counts to expose uncertainty.
    """
    p,t,d = raw[i]
    choices = []
    for j in range(i+direction,len(raw) if direction>0 else -1,direction):
        k,u,v = raw[j]
        if abs(u-t)>1.2:
            break
        if j in bass or k<48 or v<.025 or abs(k-p)>5 or abs(u-t)<.045:
            continue
        a,b = sorted((i,j))
        x,l,f = raw[a]
        y,r,_ = raw[b]
        if not -.085<=r-l-f<=.16:
            continue
        if any(min(abs(z-x),abs(z-y))<=2 and l+.03<s<r-.03 for z,s,_ in raw[a+1:b]):
            continue
        choices.append(j)
    return (contact(raw,choices[0]) if len(choices)==1 else None), len(choices)


def annotate(r, score, raw, ids, times, bars, alignment):
    i = r['position']
    e = score[i]
    start = times[i]
    stop = times[i+1] if i+1<len(times) else None
    a,b = r['on'][0],r['on'][-1]
    first,other = r['keys'][:2]
    odd = r['keys'][-1]==first
    reasons = []
    if not odd:
        reasons.append('even_length')
    anchor = contact(raw,ids[i])
    following = contact(raw,ids[i+1]) if stop is not None else None
    part = 0
    basis = 'single'
    if stop is None or e['do'] is None or not .16<=(stop-start)/e['d']<=2.5:
        reasons.append('missing_or_unsteady_bass_span')
        basis = 'unknown'
    elif b>=stop-.038:
        reasons.append('changes_bass')
        basis = 'unknown'
    elif len(e['parts'])>1:
        # The endpoint is the hypothesized arrival. A short anticipation can
        # precede the next nominal figure, never the next bass in these rows.
        changes = [start+q['off']*(stop-start)/e['d'] for q in e['parts']]
        part = max(n for n,x in enumerate(changes) if x<=b+.080)
        basis = 'anticipated' if b<changes[part] else 'interpolated'
    h = e['parts'][part]
    pcs = sorted(set(h['tones']+[e['b']%12])) if basis!='unknown' else []
    if pcs and first%12 not in pcs:
        reasons.append('start_not_supported_at_return')
    if pcs and other%12 in pcs:
        reasons.append('second_supported_at_return')
    if r['shared_pair']:
        reasons.append('shared_pair')
    bass = {i for i in ids if i is not None}
    left,right = r['indices'][0],r['indices'][-1]
    before,nleft = adjacent(raw,left,-1,bass)
    after,nright = adjacent(raw,right,1,bass)
    # An extra, rapidly connected strike on the same neighbor can turn a
    # clipped even alternation into an apparent odd return. Do not infer side.
    for j,(pitch,on,dur) in enumerate(raw):
        if j not in bass and pitch==other and (0<a-on<=.255 or 0<on-b<=.255):
            reasons.append('possible_extension')
            break
    eligible = not reasons
    kind = 'return' if len(r['keys'])==3 else 'shake'
    if not odd:
        kind = 'prefix' if pcs and other%12 in pcs and first%12 not in pcs else 'ambiguous'
    elif not eligible:
        kind = 'ambiguous'
    before_key = before['key'] if before else None
    after_key = after['key'] if after else None
    bar,pos,meter = metric(bars,e['on'])
    return dict(work=r['work'],player=r['player'],take=r['take'],track=r['track'],
        split=r['split'],origin='acord',position=i,bar=bar,meter=meter,score_on=e['on'],
        beat=pos,accent=pos==0,written_duration=e['d'],figure=h['fam'] if pcs else None,
        figure_index=part if pcs else None,figure_duration=h['d'] if pcs else None,
        explicit=h['explicit'] if pcs else None,score_id=e['id'],
        alignment=alignment,bass=e['b'],bass_pc=e['b']%12,chord_pcs=pcs,
        bass_anchor=anchor,next_bass_anchor=following,basis=basis,
        kind=kind,eligible=eligible,strict=eligible and basis=='single',reasons=reasons,
        principal=first if eligible else None,neighbor=other if eligible else None,
        d=other-first if eligible else None,up=other>first if eligible else None,
        principal_pc=first%12 if eligible else None,relative_pc=(first-e['b'])%12 if eligible else None,
        before=before_key,after=after_key,has_before=bool(before),has_after=bool(after),
        incoming=first-before_key if before and eligible else None,
        outgoing=after_key-first if after and eligible else None,
        before_contact=before,after_contact=after,before_count=nleft,after_count=nright,
        keys=r['keys'],indices=r['indices'],on=r['on'],gaps=r['gaps'],onset=a,
        off=[contact(raw,j)['off'] for j in r['indices']])


def check(row, raw, seen):
    r=row
    assert r['split']==SPLIT[r['work']]
    assert r['kind'] in ('return','shake') if r['eligible'] else r['up'] is None
    assert r['eligible']==(not r['reasons'])
    for i,k,t,u in zip(r['indices'],r['keys'],r['on'],r['off'],strict=True):
        assert contact(raw,i)==dict(index=i,key=k,on=t,off=u)
        assert t<u and i not in seen
        seen.add(i)
    assert all(k==r['keys'][i%2] for i,k in enumerate(r['keys']))
    assert all(t-u>=.008-1e-6 for u,t in zip(r['off'],r['on'][2:]))
    assert all(round(t-s,6)==g for s,t,g in zip(r['on'],r['on'][1:],r['gaps']))
    for name in ('bass_anchor','next_bass_anchor','before_contact','after_contact'):
        item=r[name]
        if item:
            assert contact(raw,item['index'])==item
    if r['eligible']:
        assert r['principal']==r['keys'][-1]==r['keys'][0]
        assert r['principal_pc'] in r['chord_pcs']
        assert r['neighbor']%12 not in r['chord_pcs']
        assert r['has_before']==(r['incoming'] is not None)
        assert r['has_after']==(r['outgoing'] is not None)
        assert r['next_bass_anchor']['on']>r['on'][-1]


def summary(g):
    return dict(n=len(g),up=sum(r['up'] is True for r in g),down=sum(r['up'] is False for r in g),
        tracks=len({r['track'] for r in g}),positions=len({(r['work'],r['position']) for r in g}),
        players=Counter(r['player'] for r in g),kind=Counter(r['kind'] for r in g),
        up_by_kind=Counter(r['kind'] for r in g if r['up'] is True),
        held_at_return=sum(r['bass_anchor']['off']>r['on'][-1] for r in g),
        basis=Counter(r['basis'] for r in g),before=sum(r['has_before'] for r in g),
        after=sum(r['has_after'] for r in g),both=sum(r['has_after'] and r['has_before'] for r in g))


def exemplars(rows, midi):
    """Descriptive witnesses for audit only, chosen after inspecting counts."""
    cases=[]
    for track,i in [('acord-002-1809-3',335),('acord-002-8780-1',384),
                    ('acord-005-8780-2',582),('acord-005-8780-2',587),
                    ('acord-005-1809-3',477),('acord-001-1809-1',58)]:
        r=next(r for r in rows if r['track']==track and r['indices'][0]==i)
        raw=midi[r['work'],r['player'],r['take']]
        cases.append(dict(row=r,local_contacts=[contact(raw,j) for j in
                          range(max(0,i-3),min(len(raw),r['indices'][-1]+4))]))
    a,b,c,d,e,f=[q['row'] for q in cases]
    assert a['before']==b['before']==59 and a['principal']==b['principal']==58
    assert a['position']==b['position'] and a['up']!=b['up']
    assert c['bass_anchor']==d['bass_anchor'] and c['bass_anchor']['off']>d['on'][-1]
    assert c['principal']==d['principal']==70 and c['up']!=d['up']
    assert e['strict'] and f['kind']=='prefix' and f['up'] is None
    return cases


def main():
    archive=WORK/'acord.zip'
    assert digest(archive)==ARCHIVE
    takes=json.loads((WORK/'aligned.json').read_text())
    raw_scores=scores(archive)
    music={k:corpus.prepare(seq,corpus.SIG[k]) for k,seq in raw_scores.items()}
    midi=align.readzip(archive)[1]
    bars=bar_map(archive)
    assert len(midi)==len(takes)==175
    assert {(t['piece'],t['player'],t['take']) for t in takes}==set(midi)
    rows=[]
    filtered=Counter()
    for take in takes:
        w=take['piece']
        score=music[w]
        raw=midi[w,take['player'],take['take']]
        ids,times=verified(score,take['groups'],raw)
        pairs={j for r in extract(take,score,raw,bars[w],Counter()) for j in r['indices']}
        seen=set()
        for r in collect(take,score,raw,pairs,filtered):
            row=annotate(r,score,raw,ids,times,bars[w],take['source'])
            check(row,raw,seen)
            rows.append(row)
    rows.sort(key=lambda r:(r['track'],r['onset']))
    examples=exemplars(rows,midi)
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'examples.json').write_text(json.dumps(examples,indent=2)+'\n')
    path=OUT/'neighbors.jsonl'
    path.write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in rows))
    detail={}
    for split in ('train','dev','test'):
        g=[r for r in rows if r['split']==split]
        detail[split]=dict(all=summary(g),eligible=summary([r for r in g if r['eligible']]),
                          strict=summary([r for r in g if r['strict']]))
        print(split,detail[split])
    report=dict(source='ACoRD CC BY-NC-SA 4.0, see player/SOURCES.md',archive=ARCHIVE,
        alignment=digest(WORK/'aligned.json'),rows=digest(path),takes=len(takes),
        scripts={str(x.relative_to(ROOT)):digest(x) for x in [
            Path(__file__).resolve(),Path(__file__).resolve().with_name('pair_scan.py'),
            Path(__file__).resolve().with_name('short_scan.py'),ROOT/'player/align.py',
            ROOT/'player/acord14.py',ROOT/'player/corpus.py',ROOT/'player/legacy/score.py']},
        counts=detail,filtered=filtered,reasons=Counter(s for r in rows for s in r['reasons']),
        method=[
            'Original ACoRD MIDI and score via align.py and legacy/score.py. Local alignments are estimates except the bass and full manual subsets. Anchors must match exact pitch and time. Work 001-003 train, 004 dev, 005 test are inherited work labels. No fitting here. Musicians recur across works.',
            'Rebuild pair exclusions and maximal neighboring alternations from raw input, using pair_scan.extract, short_scan.collect and acord14._chains. Every retained body is disjoint within a take. A longer body claims its attacks before shorter candidates. Reject brief same-key resets under 8 ms, unsupported releases and interiors coinciding entirely with bass attacks. Short returns cannot borrow a pair attack.',
            'Original key and note indices are MIDI pitch and zero-based align.load_midi index. On, off and gaps in seconds. Figure, position and duration context is from the written bass. Position is the zero-based bass event index, beat the quarter offset in its bar. Explicit false denotes inferred harmony.',
            'Accept odd A-B-A and longer A-B-A-B-A returns only with an adjacent verified bass span, A in the computed arrival harmony, B outside it, no shared pair attack and no possible unclaimed extension on B within 255 ms. Even chains with only the final pitch supported are potential prefixes. All other cases have direction withheld.',
            'The bass may have lifted by the last attack. Its exact release appears in bass_anchor. Strict means one written harmony over this bass. Otherwise assign the final attack to an interpolated figure with up to 80 ms anticipation. This is a hypothesis, especially near suspensions.',
            'Context must connect uniquely to the endpoint by a leap of at most five semitones, 45 ms to 1.2 s between attacks, overlap up to 85 ms or silence up to 160 ms. Ignore aligned bass attacks. Forbid an intervening nearby tone away from either endpoint. A count other than one leaves the pitch masked. Flanks are proxies for a voice.',
            'After, outgoing and the release-based linkage checks are retrospective. Never give the actual future performance, observed direction, interior pitch or measured timings to a prospective predictor. Comparing a planned continuation to outgoing is a separate conditional question.',
            'Examples selected after inspection. First two share incoming attack and written position, next two share a held bass within one take. Last two illustrate a single-harmony return and a possible prefix. No label establishes intent or historical sign. Inspect by length, work and player before pooling.'
        ])
    (OUT/'audit.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    main()
