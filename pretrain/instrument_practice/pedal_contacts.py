"""Descriptive ACoRD counts. No player changes, fitting or performance export.

Run .venv/bin/python -B pretrain/instrument_practice/pedal_contacts.py [--check]
from the repository root. See pedal_contacts.md for attribution and definitions.
"""
from argparse import ArgumentParser
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
import json
from pathlib import Path
from statistics import median
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'pretrain/microrhythm'))
from pair_scan import ARCHIVE, align, digest, scores, verified

ZIP = ROOT / 'local/work/acord.zip'
ALIGNED = ZIP.with_name('aligned.json')
OUTPUT = Path(__file__).with_suffix('.json')
WORKS = {1: 'Dandrieu', 3: 'Telemann', 4: 'Marcello'}
MIN_KEY = .025


def contacts(raw, ids, score, player, manual, threshold):
    """Re-check each performance against the written bass, then query raw MIDI."""
    anchors = {j for j in ids if j is not None}
    times = [t for p, t, d in raw]
    anchored = [times[j] for j in sorted(anchors)]
    for i, (x, y) in enumerate(zip(score, score[1:])):
        same = x['b'] == y['b']
        quarters = y['on'] - x['on']
        rest = quarters > x['d']
        if rest and not same:
            continue
        kind = 'rest' if rest else 'repeat' if same else 'single'
        if ids[i] is None or ids[i + 1] is None:
            yield kind, 'unverified', None
            continue
        p, a, key = raw[ids[i]]
        _, b, next_key = raw[ids[i + 1]]
        dt = b - a
        if min(key, next_key) < MIN_KEY or not .16 <= dt / quarters <= 2.5:
            yield kind, 'clock_or_key', None
            continue
        lo = bisect_left(times, a - .08)
        hi = bisect_right(times, b + .12)
        notes = [(k, t) for j, (k, t, d) in enumerate(raw[lo:hi], lo)
                 if j not in anchors and d >= MIN_KEY]
        interior = [(k, t) for k, t in notes if a + .08 < t < b - .08]
        # Count an extra depression of the bass separately from a written repeat.
        bass_again = sum(k == p for k, t in interior)
        interrupted = any(k <= p for k, t in interior)
        upper = [(k, t) for k, t in notes if k >= max(48, p + threshold)]

        def at(anchor):
            # Keep attacks nearest this aligned bass if adjoining windows overlap.
            j = bisect_left(anchored, anchor)
            start = max(anchor - .08, (anchor + anchored[j-1])/2 if j else anchor-.08)
            stop = min(anchor + .12, (anchor + anchored[j+1])/2
                       if j+1 < len(anchored) else anchor+.12)
            return {k for k, t in upper if start <= t < stop}

        first = at(a)
        # A second comparison needs the same register floor, hence the same bass.
        second = at(b) if same else set()
        # Look back before the pair as well. A key already down then can still
        # bridge the renewed bass. The upper attack and carry windows are disjoint.
        carry = same and any(j not in anchors and k >= max(48, p + threshold)
                             and t + d >= b + .025
                             for j, (k, t, d) in enumerate(raw[:bisect_left(times, b-.08)]))
        # Count late groups only when the original key demonstrably stayed down.
        # After a rest only timing and boundary attacks enter the report.
        groups = []
        if not rest and not interrupted:
            for k, t in upper:
                if not (a + .17 <= t < b - .12 and t + MIN_KEY <= a + key):
                    continue
                if not groups or t - groups[-1][0] > .045:
                    groups.append((t, set()))
                groups[-1][1].add(k)
        late = {k for t, keys in groups for k in keys}
        yield kind, 'included', dict(player=player, manual=manual, position=i,
            written=x['d'], multiple=bool(x['multi']), seconds=dt, key=key,
            gap=dt-key, bass_again=bass_again, interrupted=interrupted,
            first=first, second=second, carry=carry, late=late, n_groups=len(groups),
            delay=(groups[0][0]-a) if groups else None)


def ms(values):
    values = list(values)
    return round(1000 * median(values)) if values else None


def summarize(rows, kind):
    result = dict(spans=len(rows), positions=len({r['position'] for r in rows}),
                  players=len({r['player'] for r in rows}),
                  onset_ms=ms(r['seconds'] for r in rows),
                  key_down_ms=ms(r['key'] for r in rows),
                  key_up_gap_ms=ms(r['gap'] for r in rows),
                  reattacked_bass_spans=sum(r['bass_again'] > 0 for r in rows),
                  intervening_low_spans=sum(r['interrupted'] for r in rows))
    if kind != 'single':
        both = [r for r in rows if r['first'] and r['second']]
        result.update(first=sum(bool(r['first']) for r in rows),
                      second=sum(bool(r['second']) for r in rows),
                      second_and_carry=sum(r['carry'] and bool(r['second']) for r in rows),
                      carry_only=sum(r['carry'] and not r['second'] for r in rows),
                      neither_at_second=sum(not r['carry'] and not r['second'] for r in rows),
                      both=len(both),
                      both_identical=sum(r['first'] == r['second'] for r in both),
                      both_new_key=sum(bool(r['second'] - r['first']) for r in both),
                      both_only_loss=sum(r['second'] < r['first'] for r in both))
        assert len(both) == sum(result[k] for k in
                               ('both_identical', 'both_new_key', 'both_only_loss'))
        assert len(rows) == result['second'] + result['carry_only'] + result['neither_at_second']
    if kind != 'rest':
        clean = [r for r in rows if not r['interrupted']]
        active = [r for r in clean if r['late']]
        initial = [r for r in active if r['first']]
        result.update(clean=len(clean), late=len(active),
                      two_or_more_groups=sum(r['n_groups'] >= 2 for r in active),
                      first_late_ms=ms(r['delay'] for r in active),
                      initial_and_late=len(initial),
                      late_new_key=sum(bool(r['late'] - r['first']) for r in initial))
    return result


def figure_comparison(rows):
    """Check the matched contrast within each represented musician."""
    strata = defaultdict(lambda: [[], []])
    for r in rows:
        if r['written'] == 1 and .9 <= r['seconds'] <= 1.45 and not r['interrupted']:
            strata[r['player']][int(r['multiple'])].append(bool(r['late']))
    effects = [sum(multi)/len(multi) - sum(single)/len(single)
               for single, multi in strata.values() if single and multi]
    return dict(players=len(effects), more_with_figures=sum(x > 0 for x in effects),
                median_difference_pp=round(100*median(effects), 1)) if effects else None


def analyze():
    assert digest(ZIP) == ARCHIVE
    music = scores(ZIP)
    _, midi, manual, _ = align.readzip(ZIP)
    takes = json.loads(ALIGNED.read_text())
    output = dict(archive=ARCHIVE, alignment=digest(ALIGNED), works={})
    for work, name in WORKS.items():
        score = music[work]
        selected = [t for t in takes if t['piece'] == work]
        keys = [(work, t['player'], t['take']) for t in selected]
        assert len(set(keys)) == len(selected) == 35
        assert sum(k in manual for k in keys) == 7
        groups = defaultdict(list)
        wide = defaultdict(list)
        counts = defaultdict(Counter)
        for key, take in zip(keys, selected):
            notes = midi[key]
            ids, _ = verified(score, take['groups'], notes)
            if key in manual:
                assert {(x['id'], j) for x, j in zip(score, ids) if j is not None} == manual[key]
            for minimum, bucket in [(7, groups), (13, wide)]:
                for kind, status, row in contacts(notes, ids, score, key[1], key in manual, minimum):
                    if minimum == 7:
                        counts[kind][status] += 1
                    if row is not None:
                        bucket[kind].append(row)
        report = output['works'][name] = {}
        for kind, rows in groups.items():
            assert len(wide[kind]) == len(rows)
            r = report[kind] = dict(coverage=dict(counts[kind]), all=summarize(rows, kind),
                manual=summarize([x for x in rows if x['manual']], kind),
                above_octave=summarize(wide[kind], kind))
            if kind == 'single':
                # Separate written changes of figures. Limit the matched contrast
                # to ordinary quarters near one second, never fit using this subset.
                for tag, subset in [
                    ('one_quarter', [x for x in rows if x['written'] == 1 and not x['multiple']]),
                    ('multiple_figures', [x for x in rows if x['multiple']]),
                    ('over_quarter_no_change', [x for x in rows if x['written'] > 1 and not x['multiple']]),
                    ('one_quarter_900_1450', [x for x in rows if x['written'] == 1 and
                                              .9 <= x['seconds'] <= 1.45 and not x['multiple']]),
                    ('multi_quarter_900_1450', [x for x in rows if x['written'] == 1 and
                                                .9 <= x['seconds'] <= 1.45 and x['multiple']])]:
                    if subset:
                        r[tag] = summarize(subset, kind)
                if contrast := figure_comparison(rows):
                    r['matched_by_player'] = contrast
                    r['matched_by_player_above_octave'] = figure_comparison(wide[kind])
    return output


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    data = json.dumps(analyze(), indent=2, allow_nan=False) + '\n'
    if args.check:
        if OUTPUT.read_text() != data:
            raise SystemExit('Results differ from the recorded aggregate')
        print('Reproduced', OUTPUT.name)
    else:
        OUTPUT.write_text(data)
