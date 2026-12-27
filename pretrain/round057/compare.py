"""Verify each R057 treatment against the same-meter reference and its 3/4 twin."""
from collections import Counter
from pathlib import Path
import importlib.util
import json
import sys
import numpy as np

D = Path(__file__).resolve().parent
L = D.parents[1] / 'local/round057'


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


r = load(D / 'run.py', 'study57')
accent = load(D.parent / 'round056/accent/check.py', 'accent56')
builds = r.read(D / 'builds.json')


def test_mix():
    sys.path.insert(0, str(L.parent / builds['baseline']['player']))
    mix = load(D / 'choice57.py', 'probe57').mix

    def prob(z):
        p = np.exp(z - np.max(z))
        return p / p.sum()

    z = np.array([-101., -1., 2., 4., -20000., 3.])
    ids = np.array([2, 1, 1, 3, 0, 3])
    forecast = np.array([.6, .15, .20, .05])
    delta = mix(z, ids, forecast)
    p, q = prob(z), prob(z + delta)
    assert delta[4] == q[4] == 0
    for i in (1, 2, 3):
        where = ids == i
        expected = .5 * (p[where].sum() + forecast[i] / forecast[1:].sum())
        np.testing.assert_allclose(q[where].sum(), expected)
        np.testing.assert_allclose(q[where] / q[where].sum(), p[where] / p[where].sum())
    order = [2, 3, 5, 0, 4, 1]
    np.testing.assert_allclose(delta[order], mix(z[order], ids[order], forecast))
    assert not np.any(mix(z, np.ones_like(ids), forecast))
    assert not np.any(mix(z - 30000., ids, forecast))


def compare(a, b):
    issues = []
    def check(cond, *details):
        if not cond:
            issues.append(list(details))

    def bass(case):
        return [(t, m) for t, u, m, h in case['notes'] if h == 0]

    for k, (x, y) in enumerate(zip(a, b, strict=True)):
        assert all(x[name] == y[name] for name in ('seed', 'instrument', 'meter'))
        check(x['clock'] == y['clock'], k, 'clock')
        check(bass(x) == bass(y), k, 'bass')
        for m in x['real']:
            check(m in y['real'], k, 'lost', m)
        for m in y['marks']:
            check(m in y['real'], k, 'unheard', m)
        assert [s[:2] for s in x['support']] == [s[:2] for s in y['support']]
        for (i, _, *before), (_, _, *after) in zip(x['support'], y['support'], strict=True):
            for side, u, v in zip(('before', 'after'), before, after):
                check(v >= min(80, u), k, 'support', i, side, u, v)
    return issues


def study(test):
    config = r.driver.fp(r.panel(test))
    reference = (r.read(L.parent / 'round056/pairs-candidate.json') if test == 'known' else
                 [r.read(L / 'transfer' / f'{i:02}.json') for i in range(24)])
    arms = {}
    base = None
    for arm, version in builds.items():
        path = L / f'{test}-{arm}.json'
        data = r.read(path)
        assert data['version'] == version and data['arm'] == arm and data['test'] == test
        assert data['config'] == config and data['script'] == r.digest(D / 'run.py')
        cases = data['cases']
        assert len(cases) == 24 and not any('failed' in x for x in cases)
        if arm == 'baseline':
            base = cases
            for x, y in zip(cases, reference, strict=True):
                assert x['notes'] == y['notes'] and x['clock'] == y.get('clock', y.get('tempo'))
                if test == 'fresh':
                    assert x['midi'] == y['midi'] and x['hands'] == y['hands']
        for x, y in zip(base, cases, strict=True):
            if x['meter'] == '3/4':
                assert all(x[k] == y[k] for k in ('clock', 'hands', 'notes', 'midi'))
        simple, compound = [[x for x in cases if x['meter'] == sig] for sig in ('3/4', '6/8')]
        assert len(simple) == len(compound) == 12
        summary = accent.trial(simple, compound)
        counts = sum((Counter(x['counts']) for x in compound), Counter())
        if arm == 'baseline':
            counts['triple_available'] = None  # No proposal logs in the sealed player.
        changes = [i for i, (x, y) in enumerate(zip(base, cases, strict=True)) if x['notes'] != y['notes']]
        issues = compare(base, cases)
        holds = [s for x in compound for s in x['support']]
        arms[arm] = dict(ledger=r.digest(path), played=len(cases), changes=changes, counts=counts,
                         marks=sum(len(x['real']) for x in compound), crossings=len(holds),
                         full=sum(min(s[2:]) >= 80 for s in holds), issues=issues,
                         **{k: summary[k] for k in ('all', 'equal', 'first')})
        print(test, arm, len(changes), [(k, round(summary[k]['mean'], 5), summary[k]['changed'],
              summary[k]['bars'], summary[k]['p']) for k in ('all', 'equal')], issues)
    c = arms['both']
    stats = c['counts']
    old = arms['baseline']['counts']
    comparisons = [arms[key]['equal'] for key in ('baseline', 'windows')]
    gates = dict(matches=(stats['matched'] > old['matched'] and
                          stats['matched'] * old['complete'] > old['matched'] * stats['complete']),
                 support=all(group['bars'] >= 10 for group in [c['equal'], *comparisons]),
                 alignment=(c['equal']['mean'] >= max(g['mean'] for g in comparisons) and
                            c['equal']['mean'] > min(g['mean'] for g in comparisons)),
                 safety=not c['issues'])
    print(test, gates)
    return dict(config=config, arms=arms, gates=gates, passed=all(gates.values()))


if __name__ == '__main__':
    assert __debug__ and sys.dont_write_bytecode
    test_mix()
    tests = {name: study(name) for name in ('known', 'fresh')}
    files = [D / f for f in ('PLAN.md', 'build.py', 'builds.json', 'run.py', 'choice57.py',
                             'compare.py', 'transfer/panel.json', '../round056/accent/check.py')]
    report = dict(inputs={str(f.relative_to(D)): r.digest(f) for f in files},
                  panels=tests, passed=all(t['passed'] for t in tests.values()))
    (D / 'results.json').write_text(json.dumps(report, indent=1) + '\n')
