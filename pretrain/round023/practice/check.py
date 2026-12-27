"""Verify score budgets and actual emitted contacts using the independent R023 archive."""
from collections import Counter
from dataclasses import asdict
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / 'local/round023/practice'
SEEDS = range(23000, 23256)
ARMS = ('lottery', 'ranked')
PROMPTS = {
    'fresh': dict(key='C', meter=4, text='C3*3 B2:6 | A2*2 D3:6*2 | F2 G2:54-53*3 | C3*4',
                  passes=1, light=[]),
    'return': dict(key='Am', meter=3, text='A2*3 | C3*1.5 B2:6*1.5 | F3*3 | D3*1.5 F3:6*1.5 | E3:54-5#3*3',
                   passes=2, finish='A2:53*3', light=[5]),
    'uniform': dict(key='C', meter='3/2', text='C3*6 | F3*6 | G3*6 | C3*6',
                    passes=2, finish='C3*6', light=[1, 4])
}


def check_mask(cfg, omit=()):
    import decisions
    import numpy as np
    from r023.placement import allocate
    from r023.practice.practice23 import predict
    text, meter, key, light = [cfg[k] for k in ('text', 'meter', 'key', 'light')]
    bar = 4 * float(Fraction(meter)) if isinstance(meter, str) else meter
    src, slots, _, markers, _ = decisions.written(text, key, bar, None, cfg['passes'], cfg.get('finish'))
    each, n = len(src['slots']), len(slots)
    body = each * cfg['passes']
    assert len(markers) == cfg['passes']
    fixed = set(omit) | {i for i in range(n) if (i % each if i < body else each + i - body) in light}
    written = [asdict(s) for s in slots]
    original = json.dumps(written)
    scores = predict(written, meter, 76)
    assert len(scores) == n and np.isfinite(scores).all() and original == json.dumps(written)
    assert scores == predict([dict(s, played=999, hosts=123, action='ignore') for s in written], meter, 113)
    assert scores == predict(json.loads(original), meter, 76)
    uniform = len(set(scores)) == 1
    compare = 0
    first = None
    for seed in SEEDS:
        draws = np.random.default_rng([seed, 5]).random(n)
        order = sorted(set(range(n)) - fixed,
                       key=lambda i: (np.log(draws[i] / (1 - draws[i])) - scores[i], i))
        previous = {name: set(range(n)) for name in ARMS}
        for amount in (0, .125, .25, .5, .75, .875, 1.):
            expected = fixed | {i for i in range(n) if draws[i] >= amount}
            budget = n - len(expected)
            mask = {}
            for name in ARMS:
                indices, info = allocate(text, None, dict(cfg, seed=seed, bpm=76), amount, light, omit, name)
                observed = set(indices)
                assert fixed <= observed <= previous[name]
                assert sorted(observed) == indices
                assert len(indices) == len(expected) and info['budget'] == budget
                assert info['fixed'] == sorted(fixed)
                reference = expected if name == 'lottery' else set(range(n)) - set(order[:budget])
                assert observed == reference
                if amount in (0., 1.) or uniform:
                    assert observed == expected
                mask[name] = indices
                previous[name] = observed
            compare += 1
            if amount == .5 and first is None and mask['lottery'] != mask['ranked']:
                first = dict(seed=seed, masks=mask)
    return dict(compared=compare, fixed=sorted(fixed), uniform=uniform, first=first,
                logits=scores), dict(slots=written, meter=meter, bpm=76)


def perform(cfg, mask):
    import reader, keyaudit
    try:
        p = reader.round023(**cfg)
    except reader.NoReading as e:
        return dict(ok=False, reason=str(e)[:350]), None
    trace = p['round023']
    assert trace['omit'] == mask and trace['seed'] == cfg['seed']
    assert trace['school'] == cfg['school'] and trace['instrument'] == cfg['instrument']
    assert trace['allocation']['distribution'] == cfg['distribution']
    raw = reader.verified23(p)
    notes, tempo, ppq = decoded = keyaudit.decode(raw)
    check = keyaudit.scan(*decoded)
    assert check['passed'] and ppq == 960
    motion = p['mr06']['checks']['motions']
    assert len(notes) == len(p['actions']) and trace['verified']['bass']
    guard = {k: int(motion.get(k, 0)) for k in ('hammer_pairs', 'missing', 'hard', 'weak', 'cadential_gaps',
                                                 'reset_under_48ms', 'under_145ms')}
    assert not any(guard.values()) and not trace['verified']['misses']
    tracks = [[(a, b, m) for a, b, m, h in notes if h == tr] for tr in range(3)]
    right = [a for a in p['actions'] if not a['bass'] and a['hand'] == 'R']
    kinds = Counter(a['kind'] for a in right)
    quiet = Counter(a['kind'] for a in right if a['i'] in mask)
    assert sum(kinds.values()) == len(tracks[2])
    tick = keyaudit.clock(tempo)
    bass_times = [(tick(a)/(1000*ppq), tick(b)/(1000*ppq)) for a, b, _ in tracks[0]]
    checks = dict(ok=True, sha256=sha256(raw).hexdigest(), registration=p['registration'],
                  notes=[len(t) for t in tracks], right_kinds=dict(kinds), guards=guard,
                  omitted_right_kinds=dict(quiet),
                  cadence_steps=int(motion.get('cadential_steps', 0)),
                  budget=trace['allocation']['budget'], omitted=mask)
    return checks, (tracks, tempo, bass_times, p['trajectory'])


def difference(a, b):
    def first(c):
        return min(c) if c else None
    left, right = Counter(a), Counter(b)
    l, r = left - right, right - left
    return dict(removed=sum(l.values()), added=sum(r.values()), first_removed=first(l), first_added=first(r))


def compare(pair, outputs):
    if any(not row['ok'] for row in pair):
        return dict(status='declined')
    (x, t, old, before), (y, u, new, after) = outputs
    result = dict(status='verified', same_midi=pair[0]['sha256'] == pair[1]['sha256'],
                  same_tempo=t == u, same_registration=pair[0]['registration'] == pair[1]['registration'])
    for tr, name in enumerate(('bass', 'left', 'right')):
        rows = difference(x[tr], y[tr])
        rows['attacks'] = difference([(a, m) for a, _, m in x[tr]], [(a, m) for a, _, m in y[tr]])
        result[name] = rows
    if not any(result['bass']['attacks'][k] for k in ('removed', 'added')):
        largest = max(range(len(old)), key=lambda i: abs(new[i][1] - old[i][1]))
        def timing(events):
            e = events[largest]
            return dict(action=int(e['action']), gate=round(float(e['timing'][1]), 6))
        result['bass'].update(
            max_release_ticks=max(abs(a[1]-b[1]) for a, b in zip(x[0], y[0])),
            max_onset_ms=round(max(abs(a[0]-b[0]) for a, b in zip(old, new)), 3),
            max_release_ms=round(abs(new[largest][1] - old[largest][1]), 3),
            largest_change=dict(event=largest, from_ticks=x[0][largest], to_ticks=y[0][largest],
                                lottery=timing(before), ranked=timing(after),
                                release_delta_ms=round(new[largest][1] - old[largest][1], 3)))
    return result


def inside():
    sys.path.insert(0, str(Path.cwd()))
    import reader
    assert len(reader.PRACTICES) == 4
    masks, examples, results = {}, {}, []
    for name, cfg in PROMPTS.items():
        masks[name], examples[name] = check_mask(cfg, [2, 8] if name == 'uniform' else [])
    assert masks['uniform']['uniform'] and not masks['uniform']['first']
    for name, cfg in PROMPTS.items():
        if name == 'uniform':
            continue
        selected = masks[name]['first']
        assert selected
        for school in reader.PRACTICES:
            for instrument in ('harpsichord', 'organ'):
                call = dict(cfg, seed=selected['seed'], school=school, instrument=instrument,
                            bpm=76, florid=.5)
                arms, data = zip(*(perform(dict(call, distribution=dist), selected['masks'][dist])
                                   for dist in ARMS))
                results.append(dict(name=name, seed=selected['seed'], school=school, instrument=instrument,
                                    arms=dict(zip(ARMS, arms)), compare=compare(arms, data)))
    print(json.dumps(dict(masks=masks, examples=examples, results=results), default=lambda v: v.tolist()))


def run(archive):
    OUT.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=OUT) as base:
        folder = Path(base)
        with ZipFile(archive) as z:
            z.extractall(folder)
        meta = json.loads((folder / 'r023/manifest.json').read_bytes())
        files = {p.relative_to(folder).as_posix(): sha256(p.read_bytes()).hexdigest()
                 for p in folder.rglob('*') if p.is_file() and p != folder / 'r023/manifest.json'}
        assert files == meta['files'] and sha256(json.dumps(files, sort_keys=True).encode()).hexdigest() == meta['sha256']
        for name in ('practice23.py', 'practice23.json'):
            assert (folder / 'r023/practice' / name).read_bytes() == (HERE / name).read_bytes()
        command = [sys.executable, '-IB', str(Path(__file__).resolve()), '--inside']
        result = json.loads(subprocess.check_output(command, cwd=folder, text=True))
    with TemporaryDirectory(dir=OUT) as base:
        for name in ('practice23.py', 'practice23.json'):
            shutil.copyfile(HERE / name, Path(base) / name)
        script = ('import sys,json\nsys.path.insert(0,".")\nimport practice23\n'
                  'print(json.dumps({k:practice23.predict(**v) for k,v in json.load(sys.stdin).items()}))')
        check = subprocess.check_output([sys.executable, '-IBS', '-c', script], input=json.dumps(result.pop('examples')),
                                        cwd=base, text=True)
        assert json.loads(check) == {name: row['logits'] for name, row in result['masks'].items()}
    report = dict(model=meta['sha256'], archive=sha256(archive.read_bytes()).hexdigest(), isolated=True,
                  prompts=PROMPTS, bpm=76, florid=.5, **result)
    text = json.dumps(report, indent=1, allow_nan=False) + '\n'
    (OUT / (meta['sha256'][:12] + '.json')).write_text(text)
    (HERE / 'playback.json').write_text(text)
    for r in report['results']:
        q = r['compare']
        print(r['name'], r['seed'], r['school'], r['instrument'], q['status'],
              [a.get('notes') for a in r['arms'].values()], q.get('same_midi'))


if __name__ == '__main__':
    if sys.argv[1:] == ['--inside']:
        inside()
    else:
        run(Path(sys.argv[1]).resolve().with_suffix('.zip'))
