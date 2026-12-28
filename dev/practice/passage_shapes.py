"""Compare bar openings in saved passage_audit panels, without invoking a player.

.venv/bin/python -IB dev/practice/passage_shapes.py r117 contour3 r115 practice3
"""
import argparse
from collections import Counter
from itertools import groupby, pairwise
import json
from pathlib import Path
import re
from statistics import median

LOCAL = Path(__file__).resolve().parents[2] / 'local/instrument_practice'
BAR = 4 * 960


def bar(contacts, counts, times):
    """First four attacks of the first connected line that visits at least three keys."""
    first = None
    line = []
    for _, group in groupby(contacts, key=lambda x: x['tick']):
        played = list(group)
        if len(played) != 1:
            line.clear()
            continue
        y = played[0]
        times.append(y['on'])
        if line:
            x = line[-1]
            dt = y['on'] - x['on']
            rest = y['on'] - x['off']
            counts['edges'] += 1
            counts['breaths'] += rest > .18
            counts['longGaps'] += dt > .75
            # Same contact test as passage_audit.measure's connected lines.
            if not (0 < abs(x['m'] - y['m']) <= 5 and .06 <= dt <= .75
                    and y['tick'] - x['tick'] <= 576 and abs(rest) <= .18):
                line.clear()
        line.append(y)
        if len(line) >= 3:
            counts['triples'] += 1
            counts['aba'] += line[-3]['m'] == y['m']
        if first is None and len(line) >= 4 and len({x['m'] for x in line}) >= 3:
            intervals = tuple(b['m'] - a['m'] for a, b in pairwise(line[:4]))
            rhythm = tuple((b['tick'] - a['tick'] + 60) // 120 for a, b in pairwise(line[:4]))
            first = intervals, rhythm
    return first


def summarize(rows):
    counts = Counter()
    longest = []
    for r in rows:
        # Five whole-note pedal bars, or the two halves of the one double whole.
        pedal = r['name'] == 'pedal'
        start, stop = (0, 5) if pedal else (3, 4)
        target = [[50, j * 4, 4, 1] for j in range(5)] if pedal else [[53, 8, 8, 1]]
        if r['spec']['meter'] != 4 or r['score'][start:stop] != target:
            raise ValueError('Unexpected score window')
        begin = target[0][1] * 960
        right = sorted((x for x in r['contacts'] if x['hand'] == 'R'), key=lambda x: x['tick'])
        starts, times = [], [r['bass'][start]]
        for tick in range(begin, begin + (5 if pedal else 2) * BAR, BAR):
            starts.append(bar((x for x in right if tick <= x['tick'] < tick + BAR), counts, times))
        counts['bars'] += len(starts)
        counts['openings'] += sum(x is not None for x in starts)
        for a, b in pairwise(starts):
            counts['adjacent'] += 1
            if a is None or b is None:
                continue
            counts['pairs'] += 1
            counts['sameIntervals'] += a[0] == b[0]
            counts['sameRhythm'] += a[1] == b[1]
            counts['sameBoth'] += a == b
        times.append(r['bass'][stop])
        longest.append(max(b - a for a, b in pairwise(times)))
    def fraction(a, b):
        return f'{counts[a]}/{counts[b]}' if counts[b] else 'n/a'
    return dict(takes=len(rows), uniqueMIDI=len({r['sha256'] for r in rows}),
                openings=fraction('openings', 'bars'), compared=fraction('pairs', 'adjacent'),
                **{k: fraction(k, 'pairs') for k in ('sameIntervals', 'sameRhythm', 'sameBoth')},
                ABA=fraction('aba', 'triples'), breaths=fraction('breaths', 'edges'),
                longGaps=fraction('longGaps', 'edges'), medianMaxSingleGapSec=round(median(longest), 3))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('labels', nargs='+')
    parser.add_argument('--levels', action='store_true', help='Separate florid settings')
    args = parser.parse_args()
    print('Descriptive counts only. Seeds recur across levels. Adjacent bars require two '
          'eligible lines of ≥4 single attacks visiting ≥3 keys. Compare first three signed '
          'semitone steps and onset gaps rounded to 120 ticks.')
    print('ABA uses linked single-key triples including alternations. Within-bar consecutive '
          'singles give release gaps >180 ms and onset gaps >750 ms. Median maximum gap '
          'uses single attacks and both window edges, the full span if none. Gaps need not be silence.')
    for label in args.labels:
        if not re.fullmatch(r'[A-Za-z0-9_-]+', label):
            parser.error('Use a panel label')
        panel = json.loads((LOCAL / f'passage_{label}.json').read_text())
        rows = panel['runs']
        if any('error' in r for r in rows):
            raise ValueError(f'{label} has unresolved audit errors')
        for name in ('pedal', 'changing'):
            window = [r for r in rows if r['name'] == name]
            levels = sorted({r['spec']['florid'] for r in window}) if args.levels else [None]
            for level in levels:
                sample = [r for r in window if level is None or r['spec']['florid'] == level]
                print(json.dumps(dict(label=label, window='pedal' if name == 'pedal' else 'doubleWhole',
                    florid=level, seeds=len({r['spec']['seed'] for r in sample}), **summarize(sample))))


if __name__ == '__main__':
    main()
