"""Count repetitions of the same full grip from performed ACoRD contacts."""
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys

D = Path(__file__).resolve().parent
ROOT = D.parents[2]
sys.path[:0] = [str(ROOT / rel) for rel in
                ('pretrain/round048/roll', 'pretrain/microrhythm', 'player')]
import inventory
import corpus
from pair_scan import align, scores, verified, spans


def grip(rows):
    if len(rows) != 3:
        return
    keys, starts, ends = zip(*rows)
    if len(set(keys)) != 3 or max(keys) - min(keys) > 12:
        return
    x, y, z = starts
    if z - x > 240000 or min(ends) < z + 32000:
        return
    a, b, c = keys
    direction = 'flat'
    if z - x >= 48000 and min(y - x, z - y) >= 8000:
        if a < b < c:
            direction = 'up'
        elif a > b > c:
            direction = 'down'
    return frozenset(keys), direction, x, max(ends)


def detect(rows):
    """At most one event per prefix and level, with nested exposure counts."""
    one = grip(rows[:3])
    if not one:
        return
    yield 'grip'
    yield 'first_' + one[1]
    if any(m in one[0] for m, t, u in rows[3:]):
        yield 'any_return'
    previous = one
    order = [one[1]]
    for j, label in ((3, 'double'), (6, 'triple')):
        g = grip(rows[j:j + 3])
        if not g or g[0] != one[0]:
            return
        yield label + '_same'
        gap = g[2] - previous[2]
        if not 210000 <= gap <= 520000:
            return
        yield label + '_timed'
        if g[2] - previous[3] < 50000:
            return
        yield label + '_lifted'
        order.append(g[1])
        yield '_'.join(order)
        if 'flat' not in order:
            yield label + '_directed'
            if all(x != y for x, y in zip(order, order[1:])):
                yield label + '_alternating'
        previous = g


def controls():
    def artificial(directions=(1, -1, 1), offsets=(0, 73, 142), lift=0):
        notes = []
        for r, direction in enumerate(directions):
            t = (17, 355, 686)[r]
            for j, k in enumerate((60, 64, 67)[::direction]):
                notes.append((k, (t + offsets[j]) * 1000, (t + 223 + j * 10 + lift) * 1000))
        return notes
    a = artificial()
    assert 'up_down_up' in set(detect(a))
    assert 'down_up' in set(detect(artificial((-1, 1))))
    assert 'triple_alternating' in set(detect(artificial((-1, 1, -1))))
    assert 'double_alternating' not in set(detect(artificial((1, 1))))
    assert 'double_lifted' not in set(detect(artificial(lift=60)))
    assert 'double_directed' not in set(detect(artificial(offsets=(0, 0, 0))))
    assert 'double_lifted' in set(detect(artificial(offsets=(0, 0, 0))))
    assert 'triple_same' not in set(detect(a[:8]))
    assert 'double_same' not in set(detect(a[:3] + [(62, *a[3][1:])] + a[4:]))
    assert 'any_return' in set(detect(a[:4]))
    assert not list(detect([(*a[0][:2], a[2][1] + 31999)] + a[1:]))


class Counts:
    def __init__(self):
        self.rows = Counter()
        self.positions = defaultdict(set)
        self.musicians = defaultdict(set)

    def observe(self, rows, player, i):
        for key in detect(rows):
            self.rows[key] += 1
            self.positions[key].add(i)
            self.musicians[key].add(player)

    def data(self):
        return {key: dict(instances=n, positions=len(self.positions[key]), players=len(self.musicians[key]))
                for key, n in sorted(self.rows.items())}


def measure():
    archive = ROOT / 'local/work/acord.zip'
    openings = inventory.events()
    ids = {(x['tag'], x['position']): x for x in openings}
    assert len(ids) == len(openings) == 5706
    midi = align.readzip(archive)[1]
    music = {w: corpus.prepare(s, corpus.SIG[w]) for w, s in scores(archive).items()}
    takes = json.loads((ROOT / 'local/work/aligned.json').read_bytes())
    assert len(takes) == len(midi) == 175
    checks, fresh, any_start = defaultdict(Counter), defaultdict(Counts), defaultdict(Counts)
    for take in takes:
        w, player, n = tag = tuple(take[k] for k in ('piece', 'player', 'take'))
        score, raw = music[w], midi[tag]
        bass_ids, times = verified(score, take['groups'], raw)
        anchors = set(bass_ids)
        ticks = [t for m, t, d in raw]
        assert ticks == sorted(ticks)
        checks[w]['takes'] += 1
        for i, (a, end, _, _) in spans(score, times):
            checks[w]['spans'] += 1
            lower = max(48, score[i]['b'] + 3)
            available = range(bisect_left(ticks, a), bisect_right(ticks, end - .061))
            hits = [j for j in available if j not in anchors and raw[j][0] >= lower]
            rows = [(m, round(t * 1e6), round((t + d) * 1e6)) for m, t, d in (raw[j] for j in hits)]
            for k in range(len(hits) - 2):
                any_start[w].observe(rows[k:], player, i)
            if (tag, i) not in ids:
                continue
            r = ids.pop((tag, i))
            checks[w]['openings'] += 1
            if r['held'] or r['early']:
                continue
            assert hits[:3] == r['ids'] and grip(rows[:3])
            checks[w]['fresh'] += 1
            if round((end - a) * 1e6) < 960000:
                continue
            checks[w]['eligible'] += 1
            fresh[w].observe(rows, player, i)
    assert not ids
    summary = {}
    for w in sorted(music):
        assert fresh[w].rows['grip'] == checks[w]['eligible']
        summary[w] = dict(counts=checks[w], fresh=fresh[w].data(), anywhere=any_start[w].data())
    return summary


if __name__ == '__main__':
    assert __debug__ and sys.dont_write_bytecode
    controls()
    summary = measure()
    report = {'works': summary}
    inputs = {'pretrain/round048/roll/inventory.py', 'pretrain/microrhythm/pair_scan.py',
              'player/legacy/score.py', 'player/corpus.py', 'pretrain/round057/brush/PLAN.md',
              'pretrain/round057/brush/measure.py'}
    report['sources'] = {**inventory.PINS, **{p: inventory.sha(ROOT / p) for p in sorted(inputs)}}
    report['eligible_for_fit'] = {order: all(
        len_row.get('positions', 0) >= (5 if w <= 3 else 2) and
        (w > 3 or len_row.get('players', 0) >= 3)
        for w, stats in summary.items() for len_row in [stats['fresh'].get(order, {})])
        for order in ('down_up', 'up_down', 'up_down_up', 'down_up_down')}
    for mode in ('fresh', 'anywhere'):
        print(mode)
        for w, result in summary.items():
            print(w, {key: v['instances'] for key, v in result[mode].items()})
    print(report['eligible_for_fit'])
    (D / 'results.json').write_text(json.dumps(report, indent=1) + '\n')
