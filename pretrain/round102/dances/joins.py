"""Count key contact at real returns in the archived ordinary R095 reader."""
from collections import defaultdict
from pathlib import Path
from statistics import median
import sys

PRE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PRE / 'round095'))
from cross95 import cases, read
from evidence90 import elapsed


def inspect(row, index, separation):
    """One written downbeat. Compare the sounding sides of a single join."""
    t = row['segments'][index]['x']
    ms = elapsed(row['tempo'])
    contacts = [(h['tick'], h['end'], h['pitch'], h['track']) for h in row['hands']]
    assert any(a == t and voice == 0 for a, b, pitch, voice in contacts)
    upper = [(a, b, p) for a, b, p, voice in contacts if voice == 2]
    last = max(b for a, b, p, voice in contacts if a < t)
    last_upper = max(b for a, b, p in upper if a < t)
    delay = min((a for a, b, p in upper if t <= a < t + 960), default=None)
    # A high or low held contact can coexist with several other key strikes.
    # Give the new bass one written pulse. Do not infer voice identities.
    over = under = False
    for a, b, p in upper:
        if a < t < b:
            notes = [(x, q) for x, y, q in upper if t <= x < min(b, t + 960)]
            for x, q in notes:
                for z, r in notes:
                    if q != r and x < z and ms(x, z) >= separation:
                        over |= p < min(q, r)
                        under |= p > max(q, r)
    return dict(gap=ms(min(last, t), t), held=last_upper > t,
                later=delay is not None and delay > t, absent=delay is None,
                under=under, over=over)


def report(separation):
    rows = read('095')
    groups = defaultdict(list)
    matched = repeated = 0
    requests = dict(cases())
    for name, c in requests.items():
        if (c['instrument'], c['meter'], c['passes'], c['style']) != (
                'harpsichord', '3/4', 2, 'chaconne'):
            continue
        r = rows[name]
        other = name.split('-')[0] + '-2'
        assert requests[other] == dict(c, style='passacaille')
        twin = rows[other]
        assert 'refused' not in r and 'refused' not in twin
        assert r['hands'] == twin['hands'] and r['tempo'] == twin['tempo']
        bass = sorted((h['tick'], h['pitch']) for h in r['hands'] if h['track'] == 0)
        assert [(t + 11520, p) for t, p in bass[:8]] == bass[8:16]
        assert bass[4][1] == bass[8][1] == bass[0][1]
        assert all(bass[i][0] == s['x'] for i, s in enumerate(r['segments']))
        assert all((h['track'] == 2) == (h['hand'] == 'R') for h in r['hands'])
        groups['bar3'].append(inspect(r, 4, separation))
        join = inspect(r, 8, separation)
        groups['return'].append(join)
        if 'finish' in c:
            assert bass[16][1] == bass[8][1] and bass[15][1] == bass[7][1]
            groups['paired return'].append(join)
            groups['finish'].append(inspect(r, 16, separation))
            matched += 1
            repeated += bass[8][1] == bass[7][1]
    assert len(groups['return']) == 10 and matched == 7 and repeated == 4
    for key, samples in groups.items():
        totals = {k: sum(s[k] for s in samples)
                  for k in ('held', 'under', 'over', 'later', 'absent')}
        values = [s['gap'] for s in samples]
        totals['gap'] = (sum(x > 0 for x in values), median(values), max(values))
        print(separation, key, len(samples), totals)


if __name__ == '__main__':
    for threshold in (35, 60, 90):
        report(threshold)
