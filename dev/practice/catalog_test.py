"""Check composed basses, dance pickups and compound pulses through the R106 bridge."""
from fractions import Fraction
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from form_test import bridge


def compositions(realize):
    scores = json.loads(subprocess.check_output(
        ['node', HERE / 'catalog_test.mjs', '--scores'], cwd=HERE.parents[1], text=True))
    for name, score in scores.items():
        count = len(score['text'].replace('|', ' ').split())
        for instrument in ('organ', 'harpsichord'):
            for seed in (71102, 71103):
                request = dict(score, instrument=instrument, seed=seed)
                result = json.loads(realize(json.dumps(request)))
                assert 'error' not in result, (name, instrument, seed, result.get('error'))
                bass = result['bass']
                assert len(bass) == count and bass[0] == 0
                assert all(t < u for t, u in zip(bass, bass[1:]))
                assert result['notes'] and all(0 <= on < off <= result['length'] + 1e-9
                                               for _, on, off, _ in result['notes'])
                print(name, instrument, seed, count, 'bass notes,', len(result['notes']),
                      'attacks,', round(result['length'], 2), 'seconds', flush=True)


def dances(realize):
    import figures
    cases = json.loads(subprocess.check_output(
        ['node', HERE / 'form_test.mjs'], cwd=HERE.parents[1], text=True))
    for name, width in [('Bourrée', 1), ('Gavotta', 2), ('Passepied', 1),
                        ('Rondeau', 2), ('Siciliana', 0)]:
        score = cases[name]
        assert score['seed'] == 71102 and score['instrument'] == 'harpsichord'
        events = figures.read(score['text'], score['key'], float(Fraction(score['meter'])) * 4)['events']
        result = json.loads(realize(json.dumps(score)))
        assert 'error' not in result, (name, result.get('error'))
        sections = result['trace']['sections']
        assert [s['label'] for s in sections] == score['form']['order']
        assert [s['previous'] for s in sections] == (
            [0, 0, 1, 0, 2] if name == 'Rondeau' else [0, 1, 0, 1])
        at = result['bass'] + [result['length']]
        assert len(events) + 1 == len(at)

        def attack(i):
            # A cursor position or a continued note alone cannot count as a pickup.
            assert any(p == events[i][0] and abs(on - at[i]) < 1.e-5
                       for p, on, off, tag in result['notes']), (name, i)

        windows = []
        if width:
            labels = 'BC' if name == 'Rondeau' else 'A'
            for s in sections:
                if s['label'] not in labels:
                    continue
                stop = s['stop']
                for i in range(stop - width, stop + 1):
                    attack(i)
                if name == 'Rondeau':
                    assert [events[i][0] for i in range(stop - 2, stop + 1)] == [43, 45, 50]
                windows.append(round(at[stop] - at[stop - width], 3))
            assert len(windows) == 2
        else:
            for i, (_, t, duration, _) in enumerate(events):
                if duration != .25:
                    continue
                assert (t - .75) % 1.5 == 0
                for j in (i - 1, i, i + 1):
                    attack(j)
                times = [at[j+1] - at[j] for j in (i - 1, i, i + 1)]
                assert times[0] > times[2] > times[1] > 0, (name, i, times)
                windows.append([round(x, 3) for x in times])
            assert len(windows) == 4
        print(name, 'pickup or grouped onset intervals in seconds', windows, flush=True)


if __name__ == '__main__':
    realize = bridge()['realize']
    if '--dances' not in sys.argv:
        compositions(realize)
    dances(realize)
