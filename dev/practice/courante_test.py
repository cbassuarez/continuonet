"""CONTINUONET_ROUND=120 .venv/bin/python -IB dev/practice/courante_test.py

Also accepts CONTINUONET_ROUND=115 to test the same score on the older reader.
"""
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import form_test
import upbeat_test
from checkpoint import ROUND


def validate_score(c):
    import figures
    assert (c['meter'], c['style'], c['school'], c['key']) == ('3/2', 'courante', 'couperin', 'Gm')
    assert c['form'] == dict(kind='binary', order=list('AABB'), counts=[25, 25, 24, 24])
    score = figures.read(c['text'], c['key'], 6)
    notes = score['events']
    assert len(notes) == 98 and score['length'] == 192
    start = 0
    for i, n in enumerate(c['form']['counts']):
        part = notes[start:start + n]
        start += n
        assert part[0][1:3] == [48*i, 1]
        bars = [[] for _ in range(8)]
        for _, t, d, _ in part[1:]:
            bars[int((t - 48*i - 1) // 6)].append(d)
        assert list(map(sum, bars)) == [6]*7 + [5]
        assert bars[5] == ([1, 1, 2, 2] if i < 2 else [2, 2, 2])
        assert bars[6:] == [[3, 3], [3, 2]]
        # A closes in the relative major. B returns to G minor.
        assert [m % 12 for m, *_ in part[-4:]] == ([0, 5, 10, 10] if i < 2 else [0, 2, 7, 7])
    return notes


def check(api, instrument, seed):
    from hands import reachable, pitches
    context = dict(modules=api['modules'], instrument=instrument, seed=seed)
    script = ['node', HERE/'form_test.mjs']
    cases = json.loads(subprocess.check_output([*script, '--context'], input=json.dumps(context),
                                               cwd=form_test.ROOT, text=True))
    assert cases['Corrente']['meter'] == 3 and cases['Corrente']['school'] == 'diruta'
    c = cases['Courante']
    notes = validate_score(c)
    print(instrument, seed, c['bpm'], 'quarters per minute', flush=True)
    result = upbeat_test.observed(api, c, phase=5)
    starts = list(result['bass'])
    if instrument == 'viol':
        for g in result['trace']['grips']:
            i = g['event']
            assert reachable('viol', g['shape']) and pitches('viol', g['shape']) == g['pitches']
            assert min(g['pitches']) == notes[i][0]
            # Measure actual bow entry after allowing time for a string change.
            attack = g['strokes'][0]['on']
            assert starts[i] <= attack < (starts[i+1] if i+1 < len(starts) else result['length'])
            starts[i] = attack
    for (m, *_), onset in zip(notes, starts, strict=True):
        assert any(k == m and abs(a - onset) < 1e-6 for k,a,_,_ in result['notes'])
    payload = dict(context, readings={'Courante': result})
    subprocess.run([*script, '--play'], input=json.dumps(payload), cwd=form_test.ROOT,
                   text=True, check=True)


if __name__ == '__main__':
    assert ROUND in ('115', '120'), 'Use CONTINUONET_ROUND=120 or 115'
    api = form_test.bridge('viol')
    # Preserve the older preview. R120 must expose this score exactly once.
    source = (HERE/'courante.js').read_text()
    if ROUND == '115' and source not in api['modules']['presets.js']:
        api['modules']['presets.js'] += '\n' + source
    assert api['modules']['presets.js'].count(source) == 1
    for seed in (71102, 71103):
        for instrument in ('harpsichord', 'organ', 'viol'):
            check(api, instrument, seed)
