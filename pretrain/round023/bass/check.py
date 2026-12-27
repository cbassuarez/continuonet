"""Verify isolated inference, committed histories, support and aggregate loss replay."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import numpy as np

import bass23
import fit


def portable():
    payload = [
        [1, 0, 3, 50, 52, []],
        [2., 2., '3/2', 45, 45, [.1, .7]],
        [.25, .5, '6/8', 65, 51, [.3, .4, .99, 1.2]],
        [16, 0, 4, 37, 62, [1., 0, .4, .6, .75]],
    ]
    example = [(row, arm) for row in payload for arm in ['selected', *bass23.WIDTH]]
    expected = [bass23.predict(*row, arm=arm) for row,arm in example]
    snippet = """import sys,json
sys.path.insert(0, '.')
import bass23
print(json.dumps([bass23.predict(*row, arm=arm) for row,arm in json.load(sys.stdin)]))
"""
    with TemporaryDirectory(dir=fit.OUT) as folder:
        for filename in ('bass23.py', 'bass23.json'):
            shutil.copyfile(fit.HERE / filename, Path(folder)/filename)
        result = subprocess.check_output([sys.executable, '-IBS', '-c', snippet], cwd=folder,
                                         input=json.dumps(example), text=True)
    assert json.loads(result) == expected
    return len(example)


def probes():
    assert [bass23.classify(v) for v in (*bass23.EDGES, 1.5)] == [0,1,2,3,4,5,6,6,6]
    assert bass23.phase(1.5, '3/8') == (1,1)
    assert bass23.phase(1., '2/2') == (0,0)
    assert bass23.phase(1., 4) == (0,1)
    args = (1, 1, 4, 48, 52)
    def p(g, arm):
        return bass23.predict(*args, g, arm=arm)['probabilities']
    for arm, n in [('pitch',0), ('recent',1), ('two',2), ('four',4)]:
        hist = [.41] * n
        assert p(hist, arm) == p([.12] + hist, arm)
        if n:
            assert p(hist, arm) != p([.98] + hist[1:], arm)
            assert p([1.], arm) == p([1.99], arm)
    for bad in [(-1, 1, 4, 48, 52), (1, 1, 0, 48, 52), (1, 1, '3/0', 48, 52),
                (1, 1, 3, 48, None), (*args, [math.nan]), (*args, [-.1])]:
        try:
            bass23.predict(*bad)
        except ValueError:
            continue
        raise AssertionError(bad)


def main():
    fit.OUT.mkdir(exist_ok=True, parents=True)
    probes()
    copies = portable()
    package = bass23.model()
    study = json.loads((fit.HERE/'study.json').read_text())
    assert sha256((fit.HERE/'bass23.json').read_bytes()).hexdigest() == study['model_sha256']
    assert not package['promotion'] and not study['promotion']
    assert package['selected'] == study['selected']
    assert package['passed'] == {k:v['passed'] for k,v in study['gates'].items()}
    assert package['pins'] == fit.PINS
    rows, _ = fit.load()
    perm = fit.shuffled(rows)
    groups = defaultdict(list)
    by_duration = defaultdict(set)
    history = []
    previous = None
    logs = defaultdict(list)
    support = defaultdict(Counter)
    for i, r in enumerate(rows):
        w = r['work']
        key = (w, r['player'], r['take'])
        if previous != (key, r['pos'] - 1):
            history = []
        previous = key, r['pos']
        assert len(history) == r['history']
        current = [r[k] for k in ('written','beat','meter','bass')] + [r['bass']+r['motion'],history]
        assert bass23.features(*current) == r['x']
        p = bass23.predict(*current)
        assert p['support']['history_length'] == len(history)
        assert p['passed'] and p['arm'] == package['selected']
        assert abs(sum(p['probabilities']) - 1.) < 1.e-12
        assert 0 < p['mean'] <= 1
        z = bass23.evaluate(r['gate'], p)
        assert z['bin'] == r['y'] and z['cdf_lo'] < z['cdf_hi']
        logs['selected'].append(z['nll'])
        if w <= 3:
            by_duration[str(r['written'])].add((w,r['pos']))
        for k in ('duration','duration_phase','interval','exact'):
            support[w][k] += int(p['support'][k] > 0)
        s = rows[perm[i]]
        assert r['x'][:7] == s['x'][:7]
        assert (r['work'], r['player'], r['pos'], r['history']) == (s['work'], s['player'], s['pos'], s['history'])
        support[w]['different_history_values'] += int(r['x'][7:] != s['x'][7:])
        groups[w].append(i)
        history = (history + [r['gate']])[-4:]
    errors = []
    for w, group in groups.items():
        wt = fit.mass(rows, group)
        loss = wt @ np.array(logs['selected'])[group]
        target = study['works'][str(w)]['all']['scores'][package['selected']]['nll']
        errors.append(abs(loss - target))
    assert max(errors) < 1e-12
    report = dict(isolated_cases=copies, replayed=len(rows), max_nll_difference=max(errors),
                  supported_spans=support, training_written_positions={k:len(v) for k,v in by_duration.items()},
                  model_sha256=study['model_sha256'])
    fit.write(fit.HERE/'checks.json', report)
    print(report)


if __name__ == '__main__':
    main()
