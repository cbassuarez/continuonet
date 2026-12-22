"""Read-only MR05 ranking check. Run with .venv/bin/python -B from the repo."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from statistics import mean

import priority


BASE = Path(__file__).resolve().parents[2] / 'local/rhythm/micro-05'
CHECK = BASE / 'check'
METRICS = ('duration', 'downbeat', 'mr04', 'meter', 'meter_and_figure', 'full',
           'without_meter', 'without_figure', 'meter_no_name', 'full_no_name',
           'name_only', 'full_no_generic_meter')
SPLITS = ('train', 'dev', 'test', 'keyboard')


def row_id(r):
    return r.get('movement', r.get('name')), r['voice'], r['mc'], r['t']


def flags(source):
    # Verify that each qualifying dissonance actually keeps its bass through
    # resolution. A return after silence creates a new crossing in these rows.
    voices = defaultdict(list)
    exclusions = defaultdict(set)
    for r in source:
        voices[r['name'], r['voice'], r['segment']].append(r)
        if r['beat'] >= r['meter_q']:
            exclusions['wrapped'].add(row_id(r))
    for voice in voices.values():
        for r, nxt in zip(voice, voice[1:]):
            if not r['suspension_step']:
                continue
            target = nxt['bass']
            candidates = [c for c in r['crossings'] if c['prepared'] and c['bass'] == target
                          and abs(r['t'] + r['holds'][r['keys'].index(c['key'])] - nxt['t']) < 1e-6
                          and any(c['key'] - k in (1, 2) and (k - target) % 12 in (0, 3, 4, 7, 8, 9)
                                  for k in nxt['keys'])]
            assert candidates
            stable = nxt['bass_before'] == target and any(
                not any(d['key'] == c['key'] and c['t'] < d['t'] < nxt['t'] for d in r['crossings'])
                for c in candidates)
            if not stable:
                exclusions['interrupted'].add(row_id(r))
                exclusions['successor'].add(row_id(nxt))
    assert sum(r['suspension_step'] for r in source) == 152
    assert len(exclusions['interrupted']) == 23 and len(exclusions['wrapped']) == 9
    return exclusions


def predictions(r, model):
    x = r['x']
    actual = priority.score(model, x)
    assert actual == r['scored'] and actual['eligible']
    # Remove title-specific interactions only. Keep the actual signature,
    # phase, beat and note length intact. Confirm no other channel changes.
    neutral = priority.score(model, dict(x, style='unspecified'))
    m, f, l = (actual[k] for k in ('meter', 'figure', 'line'))
    assert (f, l) == (neutral['figure'], neutral['line'])
    name = m - neutral['meter']
    return (x['duration'], int(x['down']), r['old'], m, m + f, actual['total'],
            f + l, m + l, neutral['meter'], neutral['total'], name, f + l + name)


def summarize(rows):
    """Enumerate comparisons as integers (win = 2, tie = 1), then average."""
    strata = defaultdict(lambda: ([], []))
    for r in rows:
        strata[r['group'], r['movement'], r['voice'], round(r['x']['duration'], 6)][r['marked']].append(r)
    credits = defaultdict(lambda: [0] * len(METRICS))
    pairs = Counter()
    for (group, movement, _, _), (plain, marked) in strata.items():
        for a, b in product(marked, plain):
            key = group, movement
            pairs[key] += 1
            acc = credits[key]
            for j, (good, bad) in enumerate(zip(a['predictions'], b['predictions'], strict=True)):
                delta = round(good - bad, 10)
                acc[j] += 1 + (delta > 0) - (delta < 0)
    by_group = defaultdict(list)
    for key, n in pairs.items():
        by_group[key[0]].append([v / (2*n) for v in credits[key]])

    def average(matrix):
        return [mean(col) for col in zip(*matrix, strict=True)]

    def report(values):
        return dict(zip(METRICS, (round(v, 6) for v in values), strict=True))

    grouped = {g: average(m) for g, m in by_group.items()}
    return dict(rows=len(rows), marked=sum(r['marked'] for r in rows), movements=len(pairs),
                pairs=sum(pairs.values()), concordance=report(average(grouped.values())),
                by_group={k: report(v) for k, v in grouped.items()})


def fixtures(model):
    def site(**kw):
        return priority.describe(**dict(dict(host=71, bass=43, after=72, next_bass=48,
                                             duration=1, signature='3/4', beat=0), **kw))
    roles = {'cantizans': site(), 'tenorizans': site(host=74),
             'seventh to third': site(host=77, after=76),
             'other voice over falling fifth': site(host=67, after=67),
             'stepwise close candidate': site(bass=47),
             'other': site(next_bass=43)}
    assert all(x['role'] == name for name, x in roles.items())
    held = site(host=72, after=71, next_bass=43, attack=False, preparation=True)
    assert not priority.score(model, held)['eligible']
    advice = [
        ('higher', site(), 'bach', 'long appoggiatura', {}),
        ('lower', site(beat=1), 'bach', 'long appoggiatura', {}),
        ('higher', site(signature='2/4', beat=1), 'bach', 'long appoggiatura', {}),
        ('open', site(beat=1), 'bach', 'trill', {}),
        ('hold', held, 'bach', 'trill', {}),
        ('inside', held, 'bach', 'delayed turn', {}),
        ('wait', site(), 'bach', 'trill', {'solo_cadenza': True}),
        ('higher', site(opening=True), 'diruta', 'tremolo', {}),
        ('higher', site(), 'diruta', 'tremolo', {'alone': True}),
        ('lower', site(opening=True), 'tartini', 'trill', {'solo': True}),
        ('open', site(opening=True), 'tartini', 'trill', {})]
    assert all(priority.advice(x, p, k, **args)[0] == expected for expected, x, p, k, args in advice)
    assert priority.position('6/8', 1.5)['place'] == 'second'
    return dict(role_cases=len(roles), advice_cases=len(advice), compound_beat=True, held_ineligible=True)


def main():
    if not __debug__:
        raise RuntimeError('Run without -O to enable all checks')
    paths = [BASE / f for f in ('positions.json', 'placement.jsonl', 'positions-audit.json', 'score/rows.jsonl')]
    paths.append(Path(priority.__file__))
    hashes = {f.name: sha256(f.read_bytes()).hexdigest() for f in paths}
    prior = json.loads(paths[2].read_text())
    for k in ('positions.json', 'rows.jsonl', 'priority.py'):
        assert hashes[k] == prior['inputs'][k]
    model = priority.load(paths[0])
    source = list(map(json.loads, paths[3].read_text().splitlines()))
    indexed = {row_id(r): r for r in source}
    assert len(indexed) == len(source) == 19821
    omitted = flags(source)
    rows = list(map(json.loads, paths[1].read_text().splitlines()))
    seen = set()
    data = defaultdict(list)
    split_for = {f'c{i:02d}': 'train' if i <= 10 else 'dev' if i <= 12 else 'test'
                 for i in range(1, 15)}
    split_for.update(parnasse='test', clavecin='keyboard')
    for r in rows:
        key = row_id(r)
        assert key not in seen and not key[0].startswith('08_huitieme')
        seen.add(key)
        original = indexed[key]
        assert original['group'] == r['group'] and r['split'] == split_for[r['group']]
        assert original['keys'] == [r['x']['host']] and original['code'] == r['label']
        assert r['marked'] == int(r['label'] != 'plain') and original['d'] == r['x']['duration']
        assert original['suspension_step'] == r['x']['preparation']
        r['predictions'] = predictions(r, model)
        data[r['split']].append(r)
    assert seen == {row_id(r) for r in source if len(r['keys']) == 1}
    blocked = set.union(*omitted.values())
    results = {}
    for split in SPLITS:
        group = data[split]
        ids = {row_id(r) for r in group}
        removed = {k: len(v & ids) for k, v in omitted.items()}
        full = summarize(group)
        expected = prior['scores'][split]
        assert (full['rows'], full['marked'], full['pairs']) == (expected['eligible'], expected['marked'], expected['pairs'])
        for metric, value in expected['concordance'].items():
            assert full['concordance'][metric] == value
            for g, metrics in expected['by_group'].items():
                assert full['by_group'][g][metric] == metrics[metric]
        clean = [r for r in group if row_id(r) not in blocked]
        named = [r for r in group if r['x']['style'] != 'unspecified']
        results[split] = dict(original=full, flagged=removed, conservative=summarize(clean),
                              named_subset=summarize(named))
        print(split, full['concordance'], removed, results[split]['conservative']['concordance']['full'])
    assert hashes == {f.name: sha256(f.read_bytes()).hexdigest() for f in paths}
    out = dict(inputs=hashes, fixtures=fixtures(model), exclusions={k: sorted(v) for k, v in omitted.items()},
               scores=results)
    CHECK.mkdir(exist_ok=True)
    (CHECK / 'ranking.json').write_text(json.dumps(out, indent=2, allow_nan=False) + '\n')


if __name__ == '__main__':
    main()
