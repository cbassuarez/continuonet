"""Grouped tests of R027 readback. Run after rows.py from the same checkout."""
from collections import Counter, defaultdict
from math import fsum, log, log1p
from pathlib import Path
from statistics import fmean
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rows import HERE, OUT, read, sha


def groups(items, key):
    out = defaultdict(list)
    for r in items:
        out[key(r)].append(r)
    return out


def benefit(rows, delta):
    # Retain paired player summaries. The effective number of works stays two.
    by = groups(rows, lambda r: r['player'])
    diff = [fmean(delta(r) for r in part) for part in by.values()]
    return dict(gain=fmean(diff), wins=sum(v > 1e-12 for v in diff),
                ties=sum(abs(v) <= 1e-12 for v in diff),
                worst=min(diff), best=max(diff))


def loss(r, p):
    assert 0 < p < 1
    return -log(p) if r['y'] else -log1p(-p)


def rates(items):
    c = Counter(r['player'] for r in items)
    return [(r, 1 / (len(c) * c[r['player']])) for r in items]


def counts(items):
    return dict(n=len(items), sites=len({r['i'] for r in items}),
                players=len({r['player'] for r in items}),
                takes=len({(r['player'], r['take']) for r in items}))


def scores(items, control=None, brief=False):
    if not items:
        return dict(n=0)
    w = rates(items)
    out = dict(**counts(items), observed=fsum(r['y'] * v for r, v in w))
    names = list(items[0]['prob'])
    if brief:
        names = ['full', 'recent4', 'older_muted', 'no_activity']
    if control:
        names += list(control)
    for name in names:
        def get(r):
            return control[name](r) if control and name in control else r['prob'][name]
        points = [(r, get(r), v) for r, v in w]
        ll = fsum(v * loss(r, p) for r, p, v in points)
        if brief or name in ('cap8', 'cap16', 'written25', 'cap16_muted'):
            out[name] = ll
            continue
        ece = fsum(abs(fsum(v * (p - r['y']) for r, p, v in points if int(5 * p) == i))
                   for i in range(5))
        out[name] = dict(loss=ll, brier=fsum(v * (p - r['y'])**2 for r, p, v in points),
                         ece=ece, pred=fsum(v * p for r, p, v in points))
        if name != 'full':
            paired = benefit(items, lambda r: loss(r, get(r)) - loss(r, r['prob']['full']))
            assert abs(paired['gain'] - ll + out['full']['loss']) < 1e-12
            out[name]['vs_full'] = paired
    return out


def exchange(items, d):
    # A donor changes only x[-d][0]. Opposite bits were scored through the same
    # sealed function. Average scores over substitutions, never blend logits.
    by = groups(items, lambda r: (r['work'], r['player'], r['i']))
    paired = []
    varied = []
    for part in by.values():
        assert len({r['take'] for r in part}) == len(part)
        if len(part) < 2:
            continue
        variable = len({r['lags'][d]['flag'] for r in part}) > 1
        for r in part:
            lag = r['lags'][d]
            actual = loss(r, r['prob']['full'])
            donor = fmean(loss(r, r['prob']['full'] if lag['flag'] == a['lags'][d]['flag']
                               else lag['flipped']) for a in part if a is not r)
            sample = dict(i=r['i'], take=r['take'], player=r['player'], actual=actual, donor=donor)
            paired.append(sample)
            if variable:
                varied.append(sample)
    def describe(rs):
        if not rs:
            return dict(n=0)
        return dict(**counts(rs), player_sites=len({(r['player'], r['i']) for r in rs}),
                    full=fsum(v * r['actual'] for r, v in rates(rs)),
                    donor=fsum(v * r['donor'] for r, v in rates(rs)),
                    vs_full=benefit(rs, lambda r: r['donor'] - r['actual']))
    return dict(all=describe(paired), variable=describe(varied))


def study(items, old, census):
    assert len({(r['player'], r['take'], r['i']) for r in items}) == len(items)
    all_rows = scores(items)
    assert old['scores'] == len(items)
    for name in ('loss', 'brier', 'pred', 'ece'):
        assert abs(old[name] - all_rows['full'][name]) < 1e-11, name
    details = dict(all=all_rows)
    for d in ['8', '16']:
        subset = [r for r in items if d in r['lags']]
        reference = census[d]['all']
        assert len(subset) == reference['n']
        control = {'cue_muted': lambda r: r['lags'][d]['cue_muted']}
        views = {key: scores([r for r in subset if r['lags'][d][key]], control, True)
                 for key in ('supported', 'manual', 'bass', 'metric', 'near', 'exact')}
        control['cap16_muted'] = lambda r: r['lags'][d]['cap16_muted']
        entry = details['lag' + d] = dict(all=scores(subset, control), views=views)
        if subset:
            entry['exchange'] = exchange(subset, d)
            assert entry['exchange']['variable']['player_sites'] == reference['variable_player_sites']
            assert views['manual']['n'] == reference['manual']
            for key in ('sites', 'players', 'takes'):
                assert entry['all'][key] == reference[key]
            assert all(r['length'] >= int(d) for r in subset)
    details['over16'] = counts([r for r in items if r['length'] > 16])
    common = [r for r in items if {'8', '16'}.issubset(r['lags'])]
    details['shared'] = scores(common, {'mute8': lambda r: r['lags']['8']['cue_muted'],
                                       'mute16': lambda r: r['lags']['16']['cue_muted'],
                                       'cap8': lambda r: r['prob']['cap8'],
                                       'cap16': lambda r: r['prob']['cap16'],
                                       'cap16_mute8': lambda r: r['lags']['8']['cap16_muted'],
                                       'cap16_mute16': lambda r: r['lags']['16']['cap16_muted']}, True)
    chosen = [r for r in items if r['matched'] is not None]
    connected = [r for r in chosen if str(r['matched']) in r['lags']]
    details['r025'] = dict(matched=counts(chosen),
                           connected_lags=dict(Counter(r['matched'] for r in connected)),
                           connected=scores(connected, {'cue_muted':
                               lambda r: r['lags'][str(r['matched'])]['cue_muted']}, True))
    return details


def rounded(x):
    if isinstance(x, float):
        return round(x, 8)
    if isinstance(x, dict):
        return {k: rounded(v) for k, v in x.items()}
    return x


def run():
    raw = (OUT / 'rows.json').read_bytes()
    dataset = json.loads(raw)
    assert dataset['method'] == sha((HERE / 'rows.py').read_bytes())
    readback = read('pretrain/round027/precision/readback.json')['rows']
    census = read('pretrain/round030/power/acord.json')['groups']
    out = dict(rows_sha256=sha(raw), extractor=dataset['method'], analysis=sha(Path(__file__).read_bytes()))
    for w, label in ((4, 'dev'), (5, 'test')):
        rows = [r for r in dataset['rows'] if r['work'] == w]
        out[str(w)] = study(rows, readback[label], census[str(w)])
        print(w, 'readback verified', len(rows))
    (HERE / 'results.json').write_text(json.dumps(rounded(out), indent=2, allow_nan=False) + '\n')


if __name__ == '__main__':
    assert __debug__ and sys.dont_write_bytecode
    run()
