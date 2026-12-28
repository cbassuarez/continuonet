"""Check metrical eligibility separately from the player's real grip choices.

Run first without CONTINUONET_BOW_RHYTHM and then with it set to 1.
The trial also produces the fixtures read by bow_length.mjs.
"""
from collections import Counter
import json
from math import isclose
from pathlib import Path
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
from passage_audit import LOCAL, load

CASES = {
    'whole': ('C3:53*8 | G2:7*2 C3*2', 4, 60, 8, 96131),
    'compound': ('C3:53*6 | G2:7*1.5 C3*1.5', '6/8', 64, 6, 96136)
}
MASKS = dict(silent=dict(silent=[0]), bare=dict(hands=[[0, 0, 1, 'solo']]),
             light=dict(light=[0]), figures=dict(text='C3:5-6*8 | G2:7*2 C3*2'))


def grid(sp):
    # Count in eighths, with the LAST occupied eighth on the left of the
    # closing barline. Force only the probability draw, never a physical move.
    draw = SimpleNamespace(random=lambda: 0.)
    counts = Counter()
    for signature, bar, pulse in [('4/4', 8, 2), ('6/8', 6, 3), ('3/2', 12, 4), ('12/8', 12, 3)]:
        for start in range(bar):
            for length in range(3, 3*bar+2):
                host = SimpleNamespace(beat=start/2, d=length/2)
                left = start+length-2
                right = left+1
                fits = left//bar == right//bar
                for sounded in (True, False):
                    args = (host, 3., signature, 'air', 1., draw)
                    old = sp.ornament(*args, sounded=sounded)
                    new = sp.ornament(*args, sounded=sounded, bow_rhythm=True)
                    assert bool(new) == fits and bool(old) == (right < bar)
                    if old:
                        assert new == old
                    if new and sounded:
                        assert new['kind'] == 'return'
                        phase = round((left % bar) % pulse / pulse, 5)
                        assert float(new['phase'].split(':')[-1]) == phase
                    if new and not sounded:
                        assert new['kind'] == 'rejoin' and 'phase' not in new
                    counts['preserved' if old else 'added' if new else 'straddled'] += 1
    return dict(counts)


def inspect(spec, result, length, mask):
    assert 'error' not in result, (spec, result.get('error'))
    stop = result['bass'][1]
    first = [n for n in result['notes'] if n[1] < stop]
    grips = [g for g in result['trace']['grips'] if g['event'] == 0]
    if mask == 'silent':
        assert first == [] and grips == []
    else:
        assert len(grips) == (2 if mask == 'figures' else 1)
        assert first[0][0] == 48 and all(n[2] <= stop for n in first)
    div = next((g['division'] for g in grips if g['division']), None)
    if mask or spec['florid'] == 0:
        assert div is None
    if div:
        assert div['split'] == .5
        leave, back = (stop*(1-f/length) for f in (1, .5))
        middle, last = first[-2:]
        if div['kind'] == 'return':
            assert middle[0] == 52 and last[0] == 48
            assert isclose(middle[1], leave) and isclose(middle[2]+div['seat_s'][1], back)
        else:
            assert div['kind'] == 'rejoin' and middle[0] == last[0] != 48
            assert isclose(middle[2], leave)
            assert any(n[0] == 48 and n[1] < leave and n[2] > back for n in first)
        assert last[3] & 64 and isclose(last[1], back)
    return dict(offer=div['kind'] if div else 'plain', seed=result['seed'],
                proposal=result['trace']['proposalSHA256'], shapes=[g['shape'] for g in grips],
                first=first, later=[n for n in result['notes'] if n[1] >= stop])


def main():
    api, meta = load(None)
    import preview
    assert preview.WRITTEN
    enabled = preview.BOW_RHYTHM
    report = dict(meta, grid=grid(api['string_player']), counts={}, rows={}, laterOnsets={})
    print(meta, report['grid'], flush=True)
    control = LOCAL/'bow_windows_control.json'
    original = json.loads(control.read_text()) if enabled else {}
    if enabled:
        assert original['checkpoint'] == meta['checkpoint'] and original['grid'] == report['grid']
    for name, (text, meter, bpm, length, audition) in CASES.items():
        pairs = []
        tests = [(level, seed, '') for level in [0, .25, .5, .75, 1]
                 for seed in range(96131, 96147)]
        if name == 'whole':
            tests += [(1, audition, mask) for mask in MASKS]
        for level, seed, mask in tests:
            spec = dict(key='C', style='air', instrument='viol', timing='micro', school='diruta',
                        closing='italian', florid=level, passes=1, tries=4, meter=meter,
                        bpm=bpm, text=text, seed=seed, silent=[])
            spec.update(MASKS.get(mask, {}))
            result = json.loads(api['realize'](json.dumps(spec)))
            key = f'{name}/{level}/{seed}/{mask}'
            row = inspect(spec, result, length, mask)
            report['rows'][key] = row
            if enabled:
                before = original['rows'][key]
                for field in ('seed', 'proposal', 'shapes'):
                    assert row[field] == before[field], (key, field)
                assert (row != before) == (row['offer'] != 'plain'), key
                if row['later'] != before['later']:
                    # Seating a fret during an open note can affect the next grip.
                    shifts = []
                    for (m, a, b, tag), (n, c, d, mark) in zip(row['later'], before['later'], strict=True):
                        assert (m, b, tag) == (n, d, mark), (key, row, before)
                        if a != c:
                            shifts.append(round(1000*(a-c), 6))
                    report['laterOnsets'][key] = shifts
            else:
                assert row['offer'] == 'plain'
            counts = report['counts'].setdefault(name+'/'+(mask or str(level)), Counter())
            counts[row['offer']] += 1
            if enabled and seed == audition and level == 1 and not mask:
                assert row['offer'] == ('return' if name == 'whole' else 'rejoin')
                pairs.append((spec, result))
        if enabled:
            assert len(pairs) == 1
            (LOCAL/f'window_{name}.json').write_text(json.dumps(pairs))
        print(name, json.dumps(report['counts']), flush=True)
    path = LOCAL/'bow_windows_trial.json' if enabled else control
    path.write_text(json.dumps(report, sort_keys=True, indent=1)+'\n')


if __name__ == '__main__':
    main()
