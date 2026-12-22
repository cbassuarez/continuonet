"""Work splits precede expansion to upper voices. Run from any directory."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import argparse
import json
import math
import random
import statistics

from steps import contexts, label, distribution, ORDER, HERE

DATA = HERE.parents[1] / 'local/specials/cadence-data'
SEED = 'mi-1222/'
FILES = ('rows.jsonl', 'other.jsonl')


def save(path, value, compact=False):
    path.write_text(json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False,
                               indent=None if compact else 2, separators=(',', ':') if compact else None) + '\n')


def split(data):
    works = defaultdict(set)
    for name in FILES:
        for line in (data / name).open():
            r = json.loads(line)
            works[r['corpus']].add(r['work'])
    folds = {}
    for corpus, names in works.items():
        order = sorted(names, key=lambda w: sha256((SEED + w).encode()).digest())
        n = max(1, round(.17 * len(names)))
        for i, w in enumerate(order):
            assert w not in folds
            folds[w] = 'test' if i < n else 'dev' if i < n*2 else 'train'
    return folds


def observations(data, folds, witnesses):
    count = Counter()
    for name in FILES:
        for line in (data / name).open():
            r = json.loads(line)
            a, b = r['bass']
            fold = folds[r['work']]
            count[fold, name] += 1
            for j, (x, y) in enumerate(r['upper']):
                if not r['continuous'][j] or x <= a or y <= b:
                    count[fold, 'excluded'] += 1
                    continue
                keys = contexts(a, b, x, *r['dur'])
                # Score the total displacement. Interior notes are not input features.
                mi = r['bass_steps'] == -1 and b-a == -1 and (x-a) % 12 == 9
                witnesses[fold].append((r['work'], r['corpus'], keys, label(y-x), mi))
                if fold == 'train' and mi and y-x == 2 and r['upper_attack'][j][1]:
                    path = tuple(m-x for m in r['path'][j])
                    times = [t / r['dur'][0] for t in r['offsets'][j]]
                    yield path, times, r['work']
    for fold in witnesses:
        count[fold, 'voices'] = len(witnesses[fold])
    witnesses['stats'] = {s: {k: n for (f, k), n in count.items() if f == s}
                          for s in ('train', 'dev', 'test')}


def fit(rows, shuffled=False):
    # Temper the influence of long works and of the largest collection.
    works = Counter(w for w, *_ in rows)
    sources = Counter(c for _, c, *_ in rows)
    scale = {w: (works[w] * sources[c]) ** -.35 for w, c, *_ in rows}
    norm = sum(n * scale[w] for w, n in works.items()) / len(rows)
    table = defaultdict(lambda: [0.] * 13)
    ys = [r[3] for r in rows]
    if shuffled:
        random.Random(1222).shuffle(ys)
    for (w, c, keys, _, _), y in zip(rows, ys):
        for key in keys:
            table[key][y] += scale[w]/norm
    probs = {}
    for key in sorted(table, key=lambda k: k.count('/')):
        parent = key.rpartition('/')[0]
        base = probs[parent] if parent else [1/13]*13
        k = (6, 18, 48, 72)[key.count('/')]
        values = table[key]
        n = sum(values) + k
        probs[key] = [round((v+k*p)/n, 12) for v, p in zip(values, base)]
    return dict(table=probs)


def losses(rows, models):
    work = defaultdict(list)
    for w, _, keys, y, _ in rows:
        work[w].append([-math.log(distribution(keys, m, level)[y]) for m, level in models])
    if not work:
        return {}
    def mean(vectors):
        return [statistics.fmean(x) for x in zip(*vectors)]
    by = [mean(vs) for vs in work.values()]
    return dict(works=len(work), voices=len(rows), nats=[round(x, 6) for x in mean(by)],
                improved_vs_interval=sum(row[-2] < row[1] for row in by),
                worse_vs_interval=sum(row[-2] > row[1] for row in by))


def evaluate(rows, m, noise):
    models = [(m, k) for k in ORDER] + [(m, None), (noise, m['selected'])]
    groups = defaultdict(list)
    for r in rows:
        groups['all'].append(r)
        groups[r[1]].append(r)
        d = int(r[2][0])
        groups[str(d)].append(r)
        if abs(d) == 1:
            groups['semitones'].append(r)
            groups[r[1] + '_semitones'].append(r)
        if r[4]:
            groups['mi_opportunities'].append(r)
    results = {k: losses(v, models) for k, v in groups.items()}
    mi = groups['mi_opportunities']
    if mi:
        results['mi_opportunities']['whole_step_to_octave'] = sum(y == 8 for _, _, _, y, _ in mi)
        results['mi_opportunities']['binary_brier'] = [
            round(statistics.fmean((distribution(keys, model, k)[8] - (y == 8)) ** 2
                                   for _, _, keys, y, _ in mi), 6) for model, k in models]
    return results


def run(data, out):
    out.mkdir(parents=True, exist_ok=True)
    folds = split(data)
    save(out/'work-splits.json', folds)
    records = defaultdict(list)
    paths = defaultdict(list)
    for seq, offsets, work in observations(data, folds, records):
        paths[seq].append((offsets, work))
    model = fit(records['train'])
    noise = fit(records['train'], True)
    options = [(model, k) for k in ORDER]
    dev = losses(records['dev'], options)['nats']
    model['selected'] = ORDER[min(range(1, len(dev)), key=dev.__getitem__)]
    model['paths'] = []
    for seq, samples in sorted(paths.items()):
        n = len({w for _, w in samples})
        if n < 3:
            continue
        offsets = [round(statistics.median(v), 6) for v in zip(*(t for t, _ in samples))]
        model['paths'].append(dict(contour=seq, works=n, count=len(samples), positions=offsets))
    save(out/'steps.json', model, True)
    m = json.loads((out/'steps.json').read_text())
    assert all(abs(sum(p)-1) < 1e-9 and min(p) > 0 for p in m['table'].values())
    assert all(distribution(r[2], model) == distribution(r[2], m) for r in records['dev'])
    checks = dict(inputs={f: sha256((data/f).read_bytes()).hexdigest() for f in FILES},
                  work_counts=Counter(folds.values()), counts=records['stats'],
                  selected=m['selected'], order=[*ORDER, 'selected', 'shuffled'],
                  development=evaluate(records['dev'], m, noise), test=evaluate(records['test'], m, noise),
                  model_sha256=sha256((out/'steps.json').read_bytes()).hexdigest())
    save(out/'step-checks.json', checks)
    print(checks['counts'], checks['work_counts'], m['selected'], m['paths'])
    for k in ('all', 'semitones', 'mi_opportunities'):
        print(k, checks['test'][k])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', type=Path, default=DATA)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    run(args.data, args.out)
