"""MR10 external validation only. Score-linked runs in Couperin preludes 1–7."""
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from fractions import Fraction as F
from hashlib import sha256
import json
from statistics import median
from zipfile import ZipFile

import french
from placement_score import read, time

OUT = french.ROOT/'local/rhythm/micro-10/french'
ARCHIVE = french.WORK/'v20/corpus20/clavecin.zip'
SIGNS = french.ROOT/'local/rhythm/micro-05/score/rows.jsonl'
VALUES = {F(1, 2): 'eighth', F(1, 4): 'sixteenth', F(1, 8): '32nd', F(1, 16): '64th'}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def blocked(z, piece):
    """Half-open time spans. Exclude signs in either hand, and two chords into each close."""
    exclusions = []
    chords = []
    for h in read(z, piece, 'harmonies'):
        if h['cadence']:
            assert len(chords) >= 2
            exclusions.append((chords[-2], time(h) + F(1, 2)))
        if h['numeral'] and (not chords or time(h) > chords[-1]):
            chords.append(time(h))
    assert exclusions
    for r in read(z, piece, 'chords'):
        if r.get('articulation') or r.get('gracenote'):
            q = time(r)
            exclusions.append((q, q if r.get('gracenote') else q + 4*F(r['duration'])))
    return exclusions


def written_windows(line, score, exclusions):
    # Keep attacks single, untied and unmarked. The endpoint can start a new duration.
    usable = []
    for q, p, n in line:
        r = score[int(n['chord_id'])]
        assert q == F(r['t_q']) and p in r['keys']
        usable.append(r if r['keys'] == [p] and r['code'] == 'plain' and not (
            n['tied'] or r['tie_uncertain'] or r['tied_in'] or r['arts'] or r['grace']
            or r['after'] or r['volta']) else None)
    for i, (start, p, n) in enumerate(line):
        w = 4*F(n['duration'])
        first = usable[i]
        if not first or w not in VALUES:
            continue
        steps = []
        for j in range(i+1, len(line)):
            q, pitch, note = line[j]
            prev = line[j-1][2]
            last = usable[j]
            if (not last or last['segment'] != first['segment'] or last['timesig'] != first['timesig']
                    or 4*F(prev['duration']) != w or F(prev['scalar']) != 1 or q != start+(j-i)*w):
                break
            if any(a <= q and (a >= start or b > start) for a,b in exclusions):
                break
            distance = abs(pitch-line[j-1][1])
            if not 1 <= distance <= 5:
                break
            steps.append(distance)
            if len(steps) < 3:
                continue
            # Neither alternating two-note fragments nor leaps dominating the line.
            if len({e[1] for e in line[j-3:j+1]}) < 3:
                break
            if 2*sum(d <= 2 for d in steps) >= len(steps):
                yield i, j, w, first


def candidates(line, score, exclusions, peaks, shift, stats):
    m = french.align(line, peaks, shift)
    strong = french.align(line, [p for p in peaks if p[2] >= .50], shift)
    stable = {j for j in m if j in strong and abs(m[j][0]-strong[j][0]) <= .015}
    times = [p[0] for p in peaks]
    assert times == sorted(times)
    for i,j,w,r in written_windows(line, score, exclusions):
        ix = range(i,j+1)
        stats['written_windows'] += 1
        if not all(k in stable for k in ix):
            stats['alignment'] += 1
            continue
        keys = [line[k][1] for k in ix]
        ts = [m[k][0] for k in ix]
        gaps = [round(b-a,5) for a,b in zip(ts,ts[1:])]
        # MR01 outside-pulse check, applied to the complete span, never a target ratio.
        flanks = []
        for k in (i-3,i-2,i-1,j+1,j+2,j+3):
            h = i if k < i else j
            if k in m and line[k][0] != line[h][0]:
                flanks.append((m[k][0]-m[h][0])/float(line[k][0]-line[h][0]))
        if (len(flanks) < 3 or not .25 <= median(flanks) <= 2.6 or min(gaps) < .069
                or not .60 <= sum(gaps)/float((j-i)*w)/median(flanks) <= 1.53):
            stats['pulse'] += 1
            continue
        inside = peaks[bisect_left(times,ts[0]):bisect_right(times,ts[-1])]
        if any(a >= .72 and b >= .05 and min(abs(t-u) for u in ts) > .048
               and min(abs(p-shift-key) for key in keys) <= 2 for t,p,a,b in inside):
            stats['interference'] += 1
            continue
        yield dict(piece=r['name'], voice=r['voice'], bar=r['mn'], meter=r['timesig'],
                   phase=float(r['beat']), quarter=float(w), value=VALUES[w], score_on=r['t_q'],
                   chord_ids=[int(line[k][2]['chord_id']) for k in ix], pitches=keys, on=ts,
                   gaps=gaps, strength=[m[k][1] for k in ix], pulse=round(median(flanks),6))


def extract():
    scores = defaultdict(dict)
    for raw in SIGNS.open():
        r = json.loads(raw)
        if r['group'] == 'clavecin' and r['name'][:2] in ('01','02','03','04','05','06','07'):
            scores[int(r['name'][:2])][r['chord_id']] = r
    stats = Counter()
    provenance = {}
    retained = []
    with ZipFile(ARCHIVE) as z:
        for stem, player, shift, cuts in french.FILES:
            source = french.WORK/f'v14/corpus14/peaks/{stem}.json'
            track = json.loads(source.read_text())
            provenance[stem] = dict(player=player, audio=track['sha256'], peaks=digest(source),
                                    offset=shift, bounds={})
            for k,(start,stop) in enumerate(zip(cuts,cuts[1:]),1):
                if k > 7:
                    break
                number = k if player == 'Stith' else 5
                score = scores[number]
                piece = next(iter(score.values()))['name']
                provenance[stem]['bounds'][piece] = [start,stop]
                peaks = [e for e in track['events'] if start <= e[0] < stop]
                exclusions = blocked(z,piece)
                voices, _ = french.written(number)
                choices = [row for _,line in sorted(voices.items()) for row in
                           candidates(line,score,exclusions,peaks,shift,stats)]
                # Prefer longer runs, then earlier takes. No ranking on the measured rhythm.
                kept = []
                for row in sorted(choices, key=lambda x:(-len(x['gaps']),x['on'][0],x['voice'])):
                    a,b = row['on'][0],row['on'][-1]
                    if any(a <= old['on'][-1]+.048 and b >= old['on'][0]-.048 for old in kept):
                        stats['overlap'] += 1
                        continue
                    kept.append(dict(player=player,track=stem,**row))
                    stats['retained'] += 1
                retained.extend(sorted(kept, key=lambda x:x['on'][0]))
    assert stats['written_windows'] == sum(stats.values())-stats['written_windows']
    assert all(a['track']!=b['track'] or a['on'][-1]+.048 < b['on'][0]
               for a,b in zip(retained,retained[1:]))
    return retained,dict(counts=stats,sources=provenance,
                         sha256={p.name:digest(p) for p in (french.TABLES,ARCHIVE,SIGNS)})


if __name__ == '__main__':
    rows,audit = extract()
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/'rows.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
    (OUT/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
    print(audit['counts'])
    for value in VALUES.values():
        part = [r for r in rows if r['value'] == value]
        print(value,len(part),'windows,',sum(len(r['gaps']) for r in part),'gaps')
