"""Trace the archived five-D3 reduction independently of the current catalog.

Run .venv/bin/python -IB dev/practice/leonarda_hand_audit.py 71111
Use --all to print actions beyond the D3 pedal. No server, browser or MIDI files.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from contextlib import ExitStack, contextmanager
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from form_test import SITE, bridge

# The old opt-in reduction of Leonarda's Sonata duodecima (1693 organ part,
# pp. 36–37, with rearticulation, new figures and a new close). This is the
# input in the reported address. Keep it independent of future editorial work.
ARCHIVED = dict(k='Dm', m='4/4', n=1, s=71102, g='air', r='italian', q=58,
                i='harpsichord', b=(
                    'D3*4 | D3*4 | D3*4 | D3*4 | D3*4 | C3*2 Bb2:5-6*2 | '
                    'A2:#*2 B2:6*2 | C3*2 G2*1 A2:#*1 | Bb2*4 | Bb2*2 A2:#*2 | '
                    'G2*2 A2:4-#*2 | D3*4'))


def request():
    # Convert the archived bass with the site's real figure parser. Freeze the
    # observed style settings too. The address's character seed was 71102.
    js = """
        import { open } from './address.js';
        import { forPlayer } from './music.js';
        const piece = open(new URLSearchParams(JSON.parse(process.argv[1])));
        process.stdout.write(JSON.stringify(forPlayer(piece)));
    """
    music = json.loads(subprocess.check_output(
        ['node', '--input-type=module', '--eval', js, json.dumps(ARCHIVED)],
        cwd=SITE / 'public/labs/continuonet', text=True))
    assert all(not music[k] for k in ('hands', 'light', 'finish', 'silent'))
    return dict(text=music['text'], key=ARCHIVED['k'], meter=4, passes=1, tries=4,
                instrument=ARCHIVED['i'], bpm=58, timing='micro', closing='italian',
                style='air', school='diruta', florid=.5, silent=[])


@contextmanager
def archived_policy(api):
    with ExitStack() as stack:
        stack.enter_context(patch.object(api['pedal'], 'opening', return_value=()))
        if 'pedal_improv' in api:
            stack.enter_context(patch.object(api['pedal_improv'], 'propose', return_value=None))
        yield


def audit(api, c, full=False, *, revised=False, browser=None):
    import assess10
    import keyaudit
    import record
    import substitution15

    # Observe the successful plan without running a second model or changing it.
    reader = api['reader']
    chains = reader.chains
    plans = []

    def capture(**kw):
        p = chains(**kw)
        plans.append(p)
        return p

    with patch.object(reader, 'chains', capture):
        result = json.loads(api['realize'](json.dumps(c)))
    assert 'error' not in result, result.get('error')
    p, = plans
    midi = assess10.encode(p)
    assert result['sha256'] == hashlib.sha256(midi).hexdigest()
    raw = keyaudit.decode(midi)
    rows = p['fingering']['assignments']
    assert substitution15.verify(*raw, rows)
    # A simultaneous LH/RH attack need not have the same list order in both
    # representations. Transfers change a finger in place, without a new note.
    by_key = {(x['tick'], x['pitch'], x['hand']): x for x in rows}
    assert len(by_key) == len(rows) == len(result['notes'])
    count=7 if revised else 5
    assert [n[0] for n in p['bass'][:count+1]] == [50] * count + [46 if revised else 48]
    if revised:
        assert p['bass'][7][1] == 26 and p['bass'][10][:2] == [50,32]
    at = record.clock(p)[1]
    assert result['bass'] == [at(n[1]) for n in p['bass']]
    if browser:
        assert result['sha256'] == browser['sha']
        assert len(result['notes']) == len(browser['notes'])
        for n,m in zip(sorted(result['notes']),sorted(browser['notes']),strict=True):
            assert all(abs(a-b)<1e-7 for a,b in zip(n,m,strict=True)),(n,m)
    gap = [0.]
    attack = [0] * count
    held = [0] * count
    peak = dict(L=0, R=0)
    trace = []
    for a, (m, on, off, tag) in zip(p['actions'], result['notes'], strict=True):
        h = a['hand']
        x = by_key[round(a['on'] * 960), m, h]
        assert x['end'] == round(a['end'] * 960) and m == a['m']
        assert (on, off) == (at(x['tick'] / 960), at(x['end'] / 960))
        down = [y['pitch'] for y in rows if y['hand'] == h and y['tick'] <= x['tick'] < y['end']]
        peak[h] = max(peak[h], max(down) - min(down))
        if h == 'R':
            for i, t in enumerate(result['bass'][:count]):
                held[i] += int(on < t < off)
                if t <= on < result['bass'][i+1]:
                    attack[i] += 1
                    gap.append(on)
        if full or a['event'] < count:
            trace.append(dict(bass=a['event']+1, hand=h, midi=m, finger=x['finger'],
                              kind=a['kind'], on=round(on, 4), off=round(off, 4), tag=tag,
                              **({'transferTicks': x['transfer']} if 'transfer' in x else {})))
    gap.append(result['bass'][count])
    gap.sort()
    return dict(requested=c['seed'], played=result['seed'], sha256=result['sha256'],
                duration=result['length'], bassSeconds=result['bass'][:count+1],
                maxSpanSemitones=peak, verifiedContacts=len(rows),
                transfers=sum('transfer' in x for x in rows),
                rightAttacks=attack, carriedRightKeys=held,
                longestRightAttackGap=round(max(b-a for a, b in zip(gap, gap[1:])), 4),
                contacts=trace)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    # The page chose a fresh seed. 71111 is a reproducible F4/A4/D5 control,
    # independent of the unknown seed of that particular browser performance.
    parser.add_argument('seeds', type=int, nargs='*', default=[71111])
    parser.add_argument('--all', action='store_true')
    args = parser.parse_args()
    base = request()
    api = bridge()
    # This is an archived negative control. Bypass the later practice policy.
    with archived_policy(api):
        for seed in args.seeds:
            print(json.dumps(audit(api, dict(base, seed=seed), args.all)), flush=True)
