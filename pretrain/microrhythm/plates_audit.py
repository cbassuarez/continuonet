"""Recheck the published MR04 plate files independently of generation.

Run .venv/bin/python -B pretrain/microrhythm/plates_audit.py with ffmpeg on PATH.
The inventory is the reference for the encoded cells, not a facsimile re-edition.
"""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'player'))
import keyaudit
import substitution15

OUT = ROOT / 'local/rhythm/micro-04'
NAMES = {'Anglebert.pdf': 'J.-H. d’Anglebert', 'Bach-CPE.pdf': 'C. P. E. Bach',
         'Bach-JS.pdf': 'J. S. Bach', 'Couperin.pdf': 'François Couperin',
         'Marpurg.pdf': 'F. W. Marpurg', 'Diruta.pdf': 'Girolamo Diruta',
         'Frescobaldi.pdf': 'Girolamo Frescobaldi', 'Santa-Maria-I.pdf': 'Tomás de Santa María'}
GASP = 'https://s9.imslp.org/files/imglnks/usimg/a/ab/IMSLP275431-PMLP76203-larmonicopratico00gasp.pdf#page='
CPE = 'https://versuch.cpebach.org/v-html/part-I/chapter-2/section-3/I-2-3-p18.html'
CUSTOM = {'it-gas-4': ('Francesco Gasparini', 'Acciaccatura · seventh', (75, 76)),
          'it-gas-3': ('Francesco Gasparini', 'Mordente · extra finger', (74,)),
          'de-cpe-short': ('C. P. E. Bach', 'Kurzer Vorschlag', (None,))}
# Simultaneous sonorities are sorted low to high. Other lists are in attack order.
EXTRAS = {'it-gas-4': [43, 59, 60, 62, 65], 'it-gas-3': [52, 64, 66, 67, 71],
          'de-cpe-short': [66, 67], 'de-cpe-anschlag': [66, 69, 67],
          'de-cpe-slide': [64, 66, 67], 'de-cpe-schnell': [67, 69, 67],
          'de-ma-v12': [66, 67], 'fr-c-asp': [64, 66, 67], 'fr-c-sus': [64, 66, 67],
          'fr-a-305': [60, 64, 67], 'fr-a-306': [67, 64, 60],
          'fr-a-307': [60, 64, 67, 72], 'fr-a-308': [72, 67, 64, 60],
          'fr-a-301': [60, 64], 'fr-a-302': [60, 64, 67]}
CRUSH = {'it-gas-4': 60, 'it-gas-3': 66, 'de-ma-v12': 66}
LEAD = {'fr-a-309', 'fr-a-310', 'fr-c-20', 'fr-a-204', 'fr-a-205', 'fr-a-209', 'fr-a-211'}
HOLD = {'fr-a-108': 0, 'fr-a-207': 0, 'fr-a-208': 0, 'fr-a-303': 1}
# Santa María PDF 127, fourth staff. Cell 5 has two printed flats an octave apart.
SIXTH = {'it-sm-127-04-4': [60, 59, 57, 69], 'it-sm-127-04-5': [62, 60, 58, 70]}
RATE = 44100


def source(e, ref, sources):
    uid = e['id']
    assert all(e[k].strip() for k in ('label', 'source', 'school', 'family', 'note', 'url'))
    assert e['mp3'] == f'plates/{uid}.mp3'
    if uid in CUSTOM:
        author, title, pages = CUSTOM[uid]
        assert (e['source'], e['label']) == (author, title) and e['page'] in pages
        assert e['url'] == (CPE if e['page'] is None else GASP + str(e['page']))
    else:
        s = sources[ref['source']]
        assert e['source'] == NAMES[ref['source']] and e['label'] == ref['label']
        assert 1 <= e['page'] == ref['page'] <= s['pages']
        assert e['url'] == ref['url'] == s['url'] + '#page=' + str(e['page'])
    if uid in EXTRAS:
        assert e['school'] == {'it': 'Italian', 'de': 'German', 'fr': 'French'}[uid[:2]]
    else:
        assert e['school'] == ref['school'].title() and e['family'] == ref['family']


def contour(uid, ref, notes, ppq):
    """Check normalized steps, destination, held keys and notated proportions."""
    if uid in EXTRAS:
        assert [m for a, b, m, tr in sorted(notes, key=lambda n: (n[0], n[2]))] == EXTRAS[uid]
        if uid in CRUSH:
            assert len(set(n[0] for n in notes)) == 1
            assert notes[0][2] == CRUSH[uid] and notes[0][1] < notes[1][1]
            assert len(set(n[1] for n in notes[1:])) == 1
        elif uid.startswith('fr-a-'):
            assert len(set(n[1] for n in notes)) == 1
        return None
    base = 3
    if uid in {'it-sm-subir-tono', 'it-sm-baxar-semi', 'it-sm-quiebro', 'de-ma-iv27'}:
        base = 2
    if uid == 'de-ma-iv26':
        base = 1

    def pitch(step):
        octaves, degree = divmod(base + step, 7)
        alteration = {'de-ma-iv26': -1, 'de-ma-iv27': 1}.get(uid, 0) if step == 1 else 0
        return (60, 62, 64, 65, 67, 69, 71)[degree] + 12 * octaves + alteration

    cell = notes[int(uid in LEAD):]
    if uid in LEAD:
        first = 0 if uid in ('fr-a-309', 'fr-a-310') else -3 if uid == 'fr-a-211' else ref['steps'][0]
        assert notes[0][2] == pitch(first) and notes[0][1] < cell[0][0]
    steps = ref['steps'] + ([ref['next_step']] if 'next_step' in ref else [])
    if uid in SIXTH:
        assert steps == [0, -1, -2, 5]
        assert [n[2] for n in cell] == SIXTH[uid]
    else:
        assert [n[2] for n in cell] == list(map(pitch, steps))
    if uid in HOLD:
        assert cell[HOLD[uid]][1] == cell[len(ref['steps']) - 1][1]
    if not ref['weights']:
        return None
    times = [a / ppq for a, b, m, tr in cell]
    if 'next_step' not in ref:
        times.append(cell[-1][1] / ppq)
    if uid in ('fr-c-24', 'de-js-12', 'de-ma-v04') or uid.startswith('it-fresc-'):
        times[0] += .32
    scale = (times[-1] - times[0]) / sum(ref['weights'])
    error = max(abs(np.array(times) - times[0] - scale * np.cumsum([0] + ref['weights'])))
    assert error <= 1 / ppq
    return float(error * 1000)


def check(e, ref, sources, plan):
    uid = e['id']
    source(e, ref, sources)
    raw = (OUT / 'plates' / (uid + '.mid')).read_bytes()
    notes, tempo, q = keyaudit.decode(raw)
    assert tempo == [(0, 1000000)] and notes[0][0] == 0
    assert sorted(map(tuple, e['events'])) == sorted(
        (m, round(.13 + a / q, 5), round(.13 + b / q, 5)) for a, b, m, tr in notes)
    assert keyaudit.scan(notes, tempo, q)['passed']
    assert plan['passed'] and substitution15.verify(notes, tempo, q, plan['assignments'])
    error = contour(uid, ref, notes, q)
    attacks = Counter(n[0] for n in notes)
    assert (uid in CRUSH) == (max(attacks.values()) > 1)
    gaps = [b - a for a, b in zip(attacks, list(attacks)[1:])]
    lengths = [b - a for a, b, m, tr in notes]
    previous, returns, resets = {}, [], []
    for a, b, m, tr in notes:
        if m in previous:
            returns.append(a - previous[m][0])
            resets.append(a - previous[m][1])
        previous[m] = a, b
    counts = dict(attacks=len(notes), releases=len(notes), onset_groups=len(attacks),
                  simultaneous_groups=sum(n > 1 for n in attacks.values()),
                  simultaneous_keys=sum(n for n in attacks.values() if n > 1),
                  same_key_pairs=len(returns), separate_destinations=int('next_step' in ref))
    minima = {}
    for kind, values, limits in [('ioi', gaps, (60, 84, 100, 145)), ('contact', lengths, (60, 84, 100)),
                                 ('same_key_ioi', returns, (145,)), ('reset', resets, (48,))]:
        if values:
            minima[kind] = min(values) * 1000 / q
        for ms in limits:
            counts[f'{kind}_under_{ms}ms'] = sum(d * 1000 < ms * q for d in values)
    audio = (OUT / e['mp3']).read_bytes()
    pcm = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-i', str(OUT / e['mp3']),
                          '-map', '0:a:0', '-f', 'f32le', '-ac', '2', '-ar', str(RATE), '-'],
                         check=True, capture_output=True).stdout
    envelope = np.abs(np.frombuffer(pcm, dtype='<f4').reshape(-1, 2)).max(axis=1)
    peak = float(envelope.max())
    assert .001 < peak < 1 and np.isfinite(envelope).all()
    duration = len(envelope) / RATE
    drift = abs(duration - e['duration'])
    onset = float(np.argmax(envelope > .002) / RATE)
    assert drift < .001 and .10 <= onset <= .16 and duration >= max(n[1] for n in notes) / q + .70
    assert envelope[-96:].max() < .001
    return dict(counts=counts, minimum_ms=minima, proportion_error_ms=error, peak=peak, onset_s=onset,
                duration_error_ms=drift * 1000, midi=sha256(raw).hexdigest(),
                mp3=sha256(audio).hexdigest(), pcm=sha256(pcm).hexdigest())


def main():
    assert __debug__, 'Run without -O'
    inputs = {f: (OUT / f).read_bytes() for f in ('inventory.json', 'examples.json', 'plates-check.json')}
    inventory, examples, plans = map(json.loads, inputs.values())
    cells = {r['id']: r for r in inventory['rows'] if r['school'] != 'editorial'}
    supplements = {r['id']: r for r in inventory['supplement']}
    ids = {e['id'] for e in examples}
    assert len(ids) == len(examples) == 305 and len(cells) == 290
    assert cells.keys() | EXTRAS.keys() == ids == plans['fingers'].keys() and not plans['excluded']
    assert EXTRAS.keys() - CUSTOM.keys() <= supplements.keys()
    for suffix in ('.mid', '.mp3'):
        assert {f.stem for f in (OUT / 'plates').glob('*' + suffix)} == ids
    refs = cells | supplements

    def one(e):
        uid = e['id']
        try:
            return uid, check(e, refs.get(uid, {}), inventory['sources'], plans['fingers'][uid])
        except Exception as exc:
            raise ValueError(f'Failed audit of {uid}') from exc

    with ThreadPoolExecutor(max_workers=6) as pool:
        results = dict(pool.map(one, examples))
    assert all((OUT / f).read_bytes() == b for f, b in inputs.items()), 'Index changed, rerun'
    # Fig. LXX contrasts an immediate turn with a delayed one. The minimum
    # difference here is an editorial test of this demonstration's separation.
    starts = {e['id']: e['events'][1][1] - e['events'][0][1] for e in examples}
    turn_delay_ms = round(1000 * (starts['de-cpe-v70b'] - starts['de-cpe-v70a']), 3)
    assert turn_delay_ms >= 350, 'Bach V.LXXb should clearly delay the turn relative to V.LXXa'
    counts, affected, groups, minima = Counter(), Counter(), defaultdict(list), {}
    for uid, row in results.items():
        counts.update(row['counts'])
        affected.update({k: int(v > 0) for k, v in row['counts'].items()})
        groups[row['midi']].append(uid)
        for k, v in row['minimum_ms'].items():
            minima[k] = min(minima.get(k, v), v)
    assert len(groups) == len({r['pcm'] for r in results.values()})
    assert all(len({results[uid]['pcm'] for uid in group}) == 1 for group in groups.values())
    errors = [r['proportion_error_ms'] for r in results.values() if r['proportion_error_ms'] is not None]
    summary = dict(passed=True, examples=len(ids), verified_fingerings=len(results),
                   inventory_status=Counter(r['status'] for r in cells.values()),
                   supplementary=len(EXTRAS) - len(CUSTOM), custom=len(CUSTOM),
                   sources=Counter(e['source'] for e in examples), weighted_cells=len(errors),
                   max_proportion_error_ms=max(errors), turn_delay_ms=turn_delay_ms,
                   counts=counts, plates_affected=affected,
                   minimum_ms=minima, simultaneous=sorted(CRUSH), unique_midi_and_pcm=len(groups),
                   common_performances=[g for g in groups.values() if len(g) > 1],
                   max_peak=max(r['peak'] for r in results.values()),
                   max_duration_error_ms=max(r['duration_error_ms'] for r in results.values()),
                   scope='MIDI compared with indexed events and inventory. IOIs use successive distinct onset times. '
                         'Float PCM checked for sample clipping, duration, start and tail. No acoustic pitch '
                         'transcription, historical authentication or listening judgment.',
                   inputs={f: sha256(b).hexdigest() for f, b in inputs.items()})
    (OUT / 'plates-audit.json').write_text(json.dumps(dict(**summary, files=results), indent=2) + '\n')
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
