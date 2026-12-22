"""Independently check the third sounding at each early primary-fifth annotation."""
import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

from cadence_sources import LEDGER, MORE, OLD, OUT, PPQ, SOURCES, table, ticks, write


def third(upper, bass):
    pcs = {(m-bass) % 12 for m in upper if m>bass}
    if 3 in pcs and 4 in pcs:
        return 'both'
    if 3 in pcs:
        return 'm'
    if 4 in pcs:
        return 'M'
    return None


def observe(notes, harmony, rows):
    # Read every original note head, including tie continuations, even if a
    # polyphonic upper stem was unsuitable for the single-line model.
    raw = []
    for n in table(notes):
        if n.get('grace_note') or n.get('gracenote'):
            continue
        t = ticks(n['quarterbeats_all_endings'])
        end = t+ticks(n['duration'],4)
        if end>t:
            raw.append((t,end,int(n['midi']), (int(n['staff']), int(n['voice']))))
    low = max(k for a,b,m,k in raw)
    change = sorted(ticks(h['quarterbeats_all_endings']) for h in table(harmony))
    for r in rows:
        bass = r['bass'][1]
        t = round(PPQ*r['arrival'])
        assert t in change
        assert [m for a,b,m,k in raw if k==low and a<=t<b] == [bass]
        active = [(m,k) for a,b,m,k in raw if k!=low and a<=t<b]
        sounding = [m for m,k in active if m>bass]
        quality = third(sounding,bass)
        stop = t + round(PPQ*r['dur'][1])
        j = bisect_right(change,t)
        if j < len(change):
            stop = min(stop, change[j])
        # The optional delay diagnostic has no input to the at-attack quality.
        later = [m for a,b,m,k in raw if t<a<stop and k!=low and m>bass]
        if quality=='both':
            evidence = 'mixed'
        elif quality:
            evidence = 'confirmed' if quality==r['quality'] else 'contradicted'
        elif third(later, bass):
            evidence = 'delayed'
        else:
            evidence = 'absent'
        n = len({k for _, k in active})
        yield dict(r, third=quality, evidence=evidence, n_upper=n, one_voice=n==1,
                   crossing=any(m<bass for m,k in active), n_above=len(sounding),
                   written_intervals=sorted(m-bass for m in sounding))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data', type=Path)
    p.add_argument('--out', type=Path, default=OUT)
    args = p.parse_args()
    ledger = json.loads(LEDGER.read_bytes())
    inputs = args.out/'tonal-unmarked.jsonl'
    grouped = defaultdict(lambda:defaultdict(list))
    for r in map(json.loads, inputs.open()):
        if r['primary_fifth']:
            grouped[r['corpus']][r['source']].append(r)
    result = []
    audit = dict(sha256=sha256(inputs.read_bytes()).hexdigest(), sources={})
    for family, files in grouped.items():
        archive = SOURCES[family]
        expected = MORE.get(family) or ledger['archive_index'][archive]['archive_sha256']
        folder = args.data or OLD/('round-006' if family in MORE else 'round-003/lines')/'sources'
        path = folder/(archive+'.zip')
        if sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(archive)
        with ZipFile(path) as z:
            root = z.namelist()[0]
            observed = []
            for name, rows in files.items():
                harmony = name.replace('notes','harmonies')
                observed.extend(observe(z.read(root+name),z.read(root+harmony),rows))
        counts = Counter(r['evidence'] for r in observed)
        counts['one_voice'] = sum(r['one_voice'] for r in observed)
        counts['crossing'] = sum(r['crossing'] for r in observed)
        audit['sources'][family] = counts
        result.extend(observed)
    audit['rows_sha256'] = write(args.out/'thirds.jsonl',result)
    (args.out/'thirds-audit.json').write_text(json.dumps(audit,indent=1)+'\n')
    print(audit)


if __name__ == '__main__':
    main()
