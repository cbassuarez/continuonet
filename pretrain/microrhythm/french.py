"""Measure written pairs in Couperin's preludes against recorded pitch peaks.
Read-only sources and licensing details in player/corpus14/{score,french}/README.md.
"""
import csv
import hashlib
import io
import json
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from statistics import median
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / 'local/work'
DATA = ROOT / 'local/micro-data'
TABLES = WORK / 'v15/corpus14/score/tables.zip'
# Approximate movement boundaries from breaks and opening pitch sequences.
STITH = [0, 75, 168, 245, 337, 497, 640, 807, 906]
FILES = [('stith-couperin', 'Stith', -1, STITH),
         ('schroeter-fcouperin-5', 'Schröter', 0, [0, 140])]


def written(number):
    with ZipFile(TABLES) as z:
        path = next(n for n in z.namelist() if n.startswith(f'clavecin/notes/{number:02}_'))
        rows = csv.DictReader(io.StringIO(z.read(path).decode()), delimiter='\t')
        voices = defaultdict(list)
        graced = set()
        for r in rows:
            if r['staff'] != '1':
                continue
            q = Fraction(r['quarterbeats_all_endings'])
            if r.get('gracenote'):
                graced.add(q)
            elif r['tied'] not in ('0', '-1'):
                voices[int(r['voice'])].append((q, int(r['midi']), r))
    return voices, graced


def align(line, peaks, offset):
    """Monotone sequence alignment. Match exact pitches only, without a midpoint target."""
    groups = []
    for t, m, w, b in peaks:
        if w < .36 or b < .04:
            continue
        if not groups or t - groups[-1][0] > .04:
            groups.append((t, {}))
        opts = groups[-1][1]
        if m not in opts or w > opts[m][1]:
            opts[m] = (t, w)
    # Equal penalty for all unused clusters, free ends. No tempo fitting.
    n = len(groups)
    cost = [0.] * (n + 1)
    trace = []
    for _, pitch, _ in line:
        back = bytearray(n+1)
        now = [cost[0] - .75]
        for j, (_, possibilities) in enumerate(groups, 1):
            best = cost[j] - .75
            if now[-1] - .16 > best:
                best = now[-1] - .16
                back[j] = 1
            peak = possibilities.get(pitch + offset)
            if peak and cost[j-1] + peak[1] + .4 > best:
                best = cost[j-1] + peak[1] + .4
                back[j] = 2
            now.append(best)
        cost = now
        trace.append(back)
    j = max(range(n+1), key=cost.__getitem__)
    i = len(line)
    matches = {}
    while i > 0 and j > 0:
        op = trace[i-1][j]
        if op == 2:
            matches[i-1] = groups[j-1][1][line[i-1][1]+offset]
        if op != 1:
            i -= 1
        if op:
            j -= 1
    return matches


def extract():
    counts = Counter()
    provenance = {}
    seen = set()
    for stem, name, shift, cuts in FILES:
        file = WORK / f'v14/corpus14/peaks/{stem}.json'
        src = json.loads(file.read_text())
        provenance[stem] = dict(audio=src['sha256'], peaks=hashlib.sha256(file.read_bytes()).hexdigest())
        for k, (start, stop) in enumerate(zip(cuts, cuts[1:]), 1):
            number = k if name == 'Stith' else 5
            if number == 8:   # 6/8 left untouched
                continue
            peaks = [p for p in src['events'] if start <= p[0] < stop]
            voices, graced = written(number)
            for voice, line in sorted(voices.items()):
                matched = align(line, peaks, shift)
                # Also require a match under stronger peak filtering.
                strong = align(line, [p for p in peaks if p[2] >= .5], shift)
                for i, (q, p, r) in enumerate(line[:-2]):
                    width = 2 * Fraction(r['duration_qb'])
                    pos = Fraction(r['mn_onset']) * 4
                    triple = line[i:i+3]
                    if width not in (1, .5) or pos % width or any(
                        a != q + width*j/2 or a in graced or
                        (j < 2 and (v['tied'] or Fraction(v['duration_qb'])*2 != width))
                        for j, (a, m, v) in enumerate(triple)):
                        continue
                    keys = [m for _,m,_ in triple]
                    if len(set(keys)) != 3 or abs(keys[0]-keys[1]) > 2:
                        continue
                    ix = range(i, i+3)
                    if any(j not in matched or j not in strong or
                           abs(strong[j][0]-matched[j][0]) > .015 for j in ix):
                        counts['uncertain_pitch'] += 1
                        continue
                    ts = [matched[j][0] for j in ix]
                    gaps = [round(b-a, 5) for a,b in zip(ts,ts[1:])]
                    # Support a local tempo from *outside* the two target gaps.
                    flanks = []
                    for j in (i-3,i-2,i-1,i+3,i+4,i+5):
                        h = i if j<i else i+2
                        if j in matched and line[j][0] != line[h][0]:
                            flanks.append((matched[j][0]-matched[h][0])/float(line[j][0]-line[h][0]))
                    if len(flanks)<3 or not .25 <= median(flanks) <= 2.6 or min(gaps)<.069 or not (
                            .60 <= sum(gaps)/float(width)/median(flanks) <= 1.53):
                        counts['unsupported_pulse'] += 1
                        continue
                    if any(ts[0]+.048 < t < ts[2]-.048 and w >= .72 and b >= .05 and
                           abs(t-ts[1]) > .048 and min(abs(m-shift-n) for n in keys) <= 2
                           for t,m,w,b in peaks):
                        counts['interference'] += 1
                        continue
                    if (stem,ts[1]) in seen:
                        counts['shared_midpoint'] += 1
                        continue
                    seen.add((stem,ts[1]))
                    part = 'external'
                    yield dict(player=name, work=number, track=stem, split=part,
                               voice=voice, bar=r['mn'], position=float(pos),
                               meter=float(Fraction(r['timesig'])*4), width=float(width),
                               score_on=float(q), keys=keys, on=ts, gaps=gaps,
                               fraction=gaps[0]/sum(gaps), strength=[matched[j][1] for j in ix])
    (DATA/'french-audit.json').write_text(json.dumps(dict(excluded=counts, sources=provenance,
          tables=hashlib.sha256(TABLES.read_bytes()).hexdigest()),indent=2)+'\n')


if __name__ == '__main__':
    DATA.mkdir(parents=True, exist_ok=True)
    rows = list(extract())
    (DATA/'french.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
    print(Counter((r['player'],r['work'],r['width']) for r in rows))
