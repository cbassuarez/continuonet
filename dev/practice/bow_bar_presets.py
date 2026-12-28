"""Check the mounted viol against the 17 original repeat-form inventory requests.

Run .venv/bin/python -IB dev/practice/bow_bar_presets.py [71107|71102].
The archived schedules are controls only. Emit counts, hashes and differences.
"""
import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from handoff_panel import FLAGS, PIN
from inside_catalog import groups

MOUNT = '7594c904fcbf5a5c06e9318535229e4157cdfac4a8783be1014496584732b6f8'
CONTROL = 'bd7d67e0fbf3eab281d61f8a87f643f431371cec6f7a8cbd9160181ae065b25f'
DEST = ROOT / 'local/instrument_practice/middle' / MOUNT[:12]
INVENTORY = ROOT / 'local/instrument_practice/sustain/inventory'


def bars(c):
    """Exact written onset coordinate independent of projected sound and seconds."""
    meter = c['meter']
    width = Fraction(meter) if isinstance(meter, int) else 4 * Fraction(meter)
    def duration(token):
        return Fraction(token.partition('*')[2] or '1')
    head = sum(map(duration, c['text'].partition('|')[0].split()))
    pickup = width - head if 0 < head < width else 0
    words = c['text'].replace('|', ' ').split()
    event, targets = 0, []
    for count in c['form']['counts']:
        t = pickup
        for _ in range(count):
            token = words[event]
            parts = 1 + token.count('-')
            d = duration(token)
            for k in range(parts):
                if event not in c.get('silent', ()):
                    targets.append((event, k, (t + k*d/parts)//width))
            t += d
            event += 1
        assert t % width == pickup
    assert event == len(words) and c['passes'] == 1
    return float(pickup), targets


def owners(rows):
    by = {}
    for r in rows:
        assert by.setdefault((r['event'],r['part']),r) == r
    return by


def check(api, old, seed):
    from bow_bar_check import issue
    c = old['spec']
    assert c['instrument'] == 'viol' and c['seed'] == old['seed'] == seed
    assert old['sha256'] == api['string_player'].fingerprint([old[k] for k in ('notes','bass','length')])
    phase, expected = bars(c)
    # False here disables only the earlier test adapter. The mounted Returns
    # selects the clock itself. Collect the accepted hand after any preflights.
    result, actual = issue(api, c, False)
    assert expected == actual
    trace = result['trace']
    sections = trace['sections']
    order = ''.join(s['label'] for s in sections)
    assert order == ''.join(c['form']['order'])
    assert all(s.get('phase',0) == phase for s in sections)
    assert [s['stop']-s['first'] for s in sections] == c['form']['counts']
    grips = trace['grips']
    records = []
    for g, group in zip(grips, groups(result), strict=True):
        records.extend(dict(event=g['event'],part=g['part'],at=g['at'],pitch=g['written'],
                            shape=g['shape'],echo=g.get('echo',False),count=len(group)) for _ in group)
    earlier, latest = owners(old['owners']), owners(records)
    assert list(earlier) == list(latest)
    delta = [k for k in earlier if earlier[k]['echo'] != latest[k]['echo']]
    return dict(name=old['name'],form=order,phase=phase,sections=len(sections),
                grips=len(grips),notes=len(records),echoes=sum(r['echo'] for r in latest.values()),
                echoNotes=sum(r['echo'] for r in records),echoChanges=delta,
                tasto=sum(bool(n[3]&256) for n in result['notes']),
                answerBars=[s['bowReturn']['answerBar'] for s in sections],
                ownersEqual=records == old['owners'],proposalEqual=trace['proposalSHA256']==old['proposal'],
                timingEqual=all(old[k]==result[k] for k in ('bass','length')),
                notesEqual=result['notes']==old['notes'],old=old['sha256'],new=result['sha256'])


def main(seed):
    flags = dict(FLAGS, HANDOFF=1, SUSTAIN=2, PLACEMENT=1, BOW_BARS=1)
    for key, value in flags.items():
        os.environ['CONTINUONET_'+key] = str(value)
    import preview, form_test
    source = (INVENTORY if seed == 71102 else INVENTORY / f'seed-{seed}') / 'native.json'
    baseline = json.loads(source.read_bytes())
    assert baseline['session'] == CONTROL and baseline['flags'] == dict(FLAGS,HANDOFF=1)
    saved = [r for r in baseline['cases'] if r['spec'].get('form')]
    assert len(saved) == len(set(r['name'] for r in saved)) == 17
    files, info = preview.snapshot()
    assert info['session'] == MOUNT, info['session']
    assert info['checkpoint'] == PIN == baseline['checkpoint']
    assert info['recordings']['viol'] == baseline['bank']
    assert sha256(files['presets.js']).hexdigest() == baseline['manifest']['presets.js']
    with patch.object(preview, 'snapshot', return_value=(files, info)):
        api = form_test.bridge('viol')
    assert api['reader'].chains._placement and callable(api['string_player'].onset_bar)
    print(seed, MOUNT, flush=True)
    rows = []
    out = DEST / f'presets-{seed}.json'
    report = dict(session=MOUNT, control=CONTROL, controlSHA256=sha256(source.read_bytes()).hexdigest(),
                  checkpoint=PIN, seed=seed, flags=flags, rows=rows)
    for old in saved:
        r = check(api, old, seed)
        rows.append(r)
        print(r['name'],r['grips'],r['echoes'],r['echoChanges'],r['old']==r['new'],flush=True)
        out.write_text(json.dumps(report,indent=1,ensure_ascii=False)+'\n')
    totals = {k:sum(r[k] for r in rows) for k in
              ('grips','notes','sections','echoes','echoNotes','tasto','ownersEqual',
               'proposalEqual','timingEqual','notesEqual')}
    totals.update(forms=dict(Counter(r['form'] for r in rows)),
                  pickups=sum(bool(r['phase']) for r in rows),
                  echoChanges=sum(len(r['echoChanges']) for r in rows),
                  hashChanges=sum(r['old']!=r['new'] for r in rows))
    report['totals'] = totals
    out.write_text(json.dumps(report,indent=1,ensure_ascii=False)+'\n')
    print(totals,flush=True)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('seed',type=int,nargs='?',default=71107,choices=(71107,71102))
    main(parser.parse_args().seed)
