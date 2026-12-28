"""Training-only Scarlatti pedals from the shared R031/R047 keyboard split.

Source: DCMLab scarlatti_sonatas, doi:10.5281/zenodo.14992884. Hentschel,
J., Rammos, Y., Neuwirth, M. & Rohrmeier, M. (2025), Scientific Data 12,
685, doi:10.1038/s41597-025-04976-z. CC BY-NC-SA 4.0. Retain the archive
README for typesetter and annotation credits. This reader derives clipped
analytical spans and sounding score textures. It exports no score files.

Use the exact common training list. The broader left-hand study allowed
some cadence holdouts and W.F. Bach transfer works. Keep them all out.
"""
from collections import Counter, defaultdict
from fractions import Fraction as F
from functools import lru_cache
from hashlib import sha256
import json
from zipfile import ZipFile

if __package__:
    from .pedal_data import ROOT, _clock, _read, _streaks, sounding
else:
    import sys
    from pathlib import Path
    if str(Path(__file__).resolve().parent) not in sys.path:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
    from pedal_data import ROOT, _clock, _read, _streaks, sounding

SPLITS = ROOT / 'pretrain/round031/evidence/counts.json'
SPLIT_HASH = '0f12a1d0dc16ea7c7176d171edd087aee262d9264a1572da24d5566fd0d7ad9b'
ARCHIVE = ROOT / 'local/pretrain/round-009/sources/scarlatti_sonatas.zip'
ARCHIVE_HASH = '62cef23c0f0b46485f23f085ea6354abd4b870e6732cc0960adfefe3661d3adf'


def _train():
    raw = SPLITS.read_bytes()
    if sha256(raw).hexdigest() != SPLIT_HASH:
        raise ValueError('Different shared keyboard splits')
    works = json.loads(raw)['splits']['keyboard_train']['scarlatti_sonatas']
    if len(works) != 14 or any(rows != [key] for key, rows in works.items()):
        raise ValueError('Unexpected Scarlatti training groups')
    return sorted(works)


def _position(bars, row):
    seg, base, stop, sig = bars[int(row['mc'])]
    t = base + 4 * F(row['mc_onset'])
    assert t == F(row['quarterbeats_all_endings'])
    assert row['timesig'] == sig and base <= t < stop
    return seg, t, stop


def _episodes(z, name, bars):
    voices = defaultdict(list)
    for row in _read(z, name, 'notes'):
        if row.get('gracenote'):
            continue
        seg, t, stop = _position(bars, row)
        u = t + 4 * F(row['duration'])
        staff = int(row['staff'])
        assert staff in (1, 2) and t < u <= stop
        fresh = row['tied'] not in ('0', '-1')
        voices[seg, staff].append((int(row['midi']), t, u, fresh))

    labels = defaultdict(list)
    for row in _read(z, name, 'harmonies'):
        if not row['numeral'] or not row.get('duration_qb'):
            continue
        seg, t, _ = _position(bars, row)
        u = t + F(row['duration_qb'])
        if t < u:
            labels[seg].append((t, u, row['localkey'], row['chord'],
                                row.get('pedal', ''), row['timesig'], row['chord_tones'],
                                row['globalkey'], row['root'], row['bass_note']))

    for seg in sorted({s for s, staff in voices if staff == 2}):
        low, high = voices[seg, 2], voices[seg, 1]
        events = tuple(sorted(low + high, key=lambda r: (r[1], r[0], r[2])))
        marks = sorted(labels[seg], key=lambda r: r[0])
        for midi, t, u, attacks in _streaks(low, high):
            clipped = []
            for i, (a, b, *rest) in enumerate(marks):
                if i + 1 < len(marks):
                    b = min(b, marks[i+1][0])
                if max(t, a) < min(u, b):
                    clipped.append((max(t, a), min(u, b), *rest))
            yield name, midi, t, u, tuple(attacks), tuple(clipped), events


@lru_cache(maxsize=1)
def _library():
    names = _train()
    if sha256(ARCHIVE.read_bytes()).hexdigest() != ARCHIVE_HASH:
        raise ValueError('Different Scarlatti archive')
    meters, runs = {}, []
    with ZipFile(ARCHIVE) as z:
        for name in names:
            bars = _clock(_read(z, name, 'measures'))
            meters[name] = tuple((t, u, sig) for _, t, u, sig in bars.values())
            runs.extend(_episodes(z, name, bars))
    return tuple(runs), meters


def extra():
    """Yield the same seven fields as pedal_data.couperin(), for training."""
    yield from _library()[0]


def meter(name, t):
    """Original time signature on the written all-endings quarter axis."""
    return next(sig for a, b, sig in _library()[1][name] if a <= t < b)


def check():
    allowed = set(_train())
    counts, titles = Counter(), set()
    for name, midi, t, u, attacks, h, events in extra():
        assert name in allowed and u - t >= 4 and attacks[0] == t
        assert all(t <= a < u for a in attacks)
        edges = {p for _, a, b, _ in events for p in (a, b) if t <= p < u}
        assert t in edges and all(sounding(events, p)[0] == midi for p in edges)
        assert all(t <= a < b <= u and rest[3] == meter(name, a) for a, b, *rest in h)
        assert all(a[1] <= b[0] for a, b in zip(h, h[1:]))
        assert sum(b-a for a, b, *_ in h) == u-t
        titles.add(name)
        counts[len(attacks) > 1, len({r[2:4] for r in h}) > 1] += 1
    assert len(titles) == 7 and counts == {(False, False): 2, (True, False): 7, (True, True): 4}
    print(len(titles), 'contributing sonatas', sum(counts.values()), 'episodes', counts)


if __name__ == '__main__':
    check()
