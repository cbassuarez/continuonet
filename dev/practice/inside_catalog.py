"""Paired native receipts for additional upper-string contacts on one bow.

Run from the repository in separate processes, in order.
.venv/bin/python -IB dev/practice/inside_catalog.py plain
.venv/bin/python -IB dev/practice/inside_catalog.py trial
.venv/bin/python -IB dev/practice/inside_catalog.py check
"""
import argparse
from bisect import bisect_right
from collections import Counter
from copy import deepcopy
from fractions import Fraction
import gzip
from hashlib import sha256
import inspect
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / 'local/instrument_practice/inside/catalog'
sys.path.insert(0, str(HERE))
FLAGS = dict(ROUND=120, SPEAK=2, BOW_RHYTHM=1, SLUR=1, ENTRANCE=2, FIGURE=1)
for limit in ('OPENBLAS_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ[limit] = '1'


def catalog(api, files):
    # Use the mounted form parser and the actual UI's configuration function.
    script = files['script.js'].decode()
    configuration = script[script.index('function configuration'):script.index('// ---- drawing')]
    context = (HERE/'form_test.mjs').read_text().split('const cases = {};')[0]
    js = context + '\n' + configuration + """
const cases = {};
for (const [group, list] of Object.entries(PRESETS)) {
  for (const p of list) {
    const params = new URLSearchParams({ k:p.k, m:p.m, n:p.n??0, s:seed, b:p.b, g:p.g, i:instrument });
    for (const k of ['r','f','q']) if(p[k]) params.set(k,p[k]);
    const of = open(params);
    cases[p.name] = [group, configuration({of, passes:1})];
  }
}
process.stdout.write(JSON.stringify(cases));
"""
    rows = json.loads(subprocess.check_output(
        ['node', '--input-type=module', '--eval', js, '--', '--context'], cwd=ROOT, text=True,
        input=json.dumps(dict(instrument='viol', seed=71102, modules=api['modules']))))
    assert len(rows) == 39 and sum(bool(c.get('form')) for _, c in rows.values()) == 17
    for mode, seed in [('catalog', 71102), ('forms', 71128)]:
        for name, (group, spec) in rows.items():
            if mode == 'forms' and not spec.get('form'):
                continue
            yield mode, name, group, dict(spec, seed=seed)


def probes():
    from bow_windows import CASES
    from viol_time_panel import SEEDS
    for name, (text, meter, bpm, _, _) in CASES.items():
        base = dict(key='C', style='air', instrument='viol', timing='micro', school='diruta',
                    closing='italian', passes=1, tries=4, meter=meter, bpm=bpm, text=text,
                    seed=96136, florid=1, silent=[])
        for amount in (0, .25, .5, .75, 1):
            for seed in SEEDS:
                yield 'exercise', name, 'base', dict(base, florid=amount, seed=seed)
        ending = 'G2:7*2 C3*2 | C3:53*8' if meter == 4 else 'G2:7*1.5 C3*1.5 | C3:53*6'
        for label, changes in (
            ('light', dict(light=[0])), ('solo', dict(hands=[[0, 0, 1, 'solo']])),
            ('silent', dict(silent=[0])), ('unison', dict(hands=[[0, 0, 1, 'unison']])),
            ('multipart', dict(text=text.replace(':53', ':5-6'))), ('end', dict(text=ending))
        ):
            yield 'mask', name, label, dict(base, **changes)


def repeated():
    # Original short rondo in a supported meter. One character gives the
    # upper string a re-entry on a later A. The other has a protected echo.
    bars = {s: f'{key}:53*8 | G2:7*2 C3*2' for s, key in zip('ABC', ('C3', 'F3', 'A2'))}
    order = list('ABACA')
    for seed in (96144, 71107):
        yield 'repeat', 'Long returns', 'exercise', dict(
            key='C', style='air', instrument='viol', timing='micro', school='diruta',
            closing='italian', passes=1, tries=4, meter=4, bpm=60,
            text=' | '.join(bars[s] for s in order), seed=seed, florid=1, silent=[],
            form=dict(kind='rondeau', order=order, counts=[3]*len(order)))


def capture(api, spec):
    strings = api['string_player']
    gesture = strings.viol_gesture
    project, ornament, play = strings.project, strings.ornament, gesture.play
    record = dict(offers=[], calls=[])
    sig = inspect.signature(play)

    def keyboard(c, result, *args, **kwargs):
        assert 'source' not in record
        record['source'] = deepcopy(result)
        hand = project(c, result, *args, **kwargs)
        record['hand'] = hand
        return hand

    def offer(*args, **kwargs):
        proposal = ornament(*args, **kwargs)
        # A subsequent quick return may modify the object in place.
        record['offers'].append(deepcopy(proposal))
        return proposal

    def bow(*args, **kwargs):
        bound = sig.bind(*args, **kwargs)
        bound.apply_defaults()
        a = bound.arguments
        event = dict(start=a['start'], prior=deepcopy(a['state']), lift=a['lift'])
        record['calls'].append(event)
        result = play(*args, **kwargs)
        # Keep a reference through the same-call finger return.
        event['after'] = result[2]
        return result

    with patch.object(strings, 'project', keyboard), patch.object(strings, 'ornament', offer), \
            patch.object(gesture, 'play', bow):
        result = json.loads(api['realize'](json.dumps(spec)))
    assert 'error' not in result, (spec, result)
    assert result['trace']['proposalSHA256'] == record['source']['sha256']
    assert result['sha256'] == strings.fingerprint([result['notes'], result['bass'], result['length']])
    assert result['bass'] == record['source']['bass']
    return dict(**record, result=result)


def run(label):
    flags = dict(FLAGS, INSIDE=int(label == 'trial'))
    for key, value in flags.items():
        os.environ['CONTINUONET_' + key] = str(value)
    import preview, form_test
    from viol_time_panel import PIN
    files, info = preview.snapshot()
    assert info['checkpoint'] == PIN and bool(flags['INSIDE']) == getattr(preview, 'INSIDE', False)
    with patch.object(preview, 'snapshot', return_value=(files, info)):
        api = form_test.bridge('viol')
    manifest = dict(session=info['session'], checkpoint=PIN, flags=flags,
                    files={k: sha256(v).hexdigest() for k, v in files.items()})
    print(label, info['session'], flush=True)
    (OUT/f'{label}.json').write_text(json.dumps(manifest, indent=2)+'\n')
    requests = list(catalog(api, files)) + list(probes()) + list(repeated())
    assert len(requests) == 230
    with gzip.open(OUT/f'{label}.jsonl.gz', 'wt', encoding='utf-8') as stream:
        for i, (mode, name, group, spec) in enumerate(requests):
            rec = capture(api, spec)
            item = dict(mode=mode, name=name, group=group, spec=spec, **rec)
            stream.write(json.dumps(item, allow_nan=False, separators=(',', ':'))+'\n')
            if mode != 'exercise' or i % 16 == 0:
                print(i+1, mode, name, group, rec['result']['sha256'][:12], flush=True)


def score(spec):
    import figures
    meter = str(spec['meter'])
    if '/' not in meter:
        meter += '/4'
    bar = 4 * float(Fraction(meter))
    assert spec['passes'] == 1
    rows = []
    number = body = 0
    for text in (spec['text'], spec.get('finish')):
        if not text:
            continue
        part = figures.read(text, spec['key'], bar)
        start = len(rows)
        rows.extend([] for _ in part['events'])
        for slot in part['slots']:
            rows[start + slot.event].append((number, slot))
            number += 1
        if not start:
            body = len(rows)
    return meter, rows, body


def groups(result):
    grips = result['trace']['grips']
    starts = [g['at'] for g in grips]
    assert all(a < b for a, b in zip(starts, starts[1:]))
    by = [[] for _ in starts]
    latest = {}
    assert result['notes'] == sorted(result['notes'], key=lambda n: (n[1], n[0]))
    for note in result['notes']:
        m, on, off, tag = note
        course = (tag >> 1) & 7
        i = bisect_right(starts, on) - 1
        assert i >= 0 and 1 <= course <= 6 and latest.get(course, 0.) <= on
        assert on < off <= grips[i]['until']
        latest[course] = off
        by[i].append(note)
    assert all(g and max(n[2] for n in g) == grip['until']
               for g, grip in zip(by, grips, strict=True))
    return by


def split(notes, grip, receipt):
    # Rebuild the trial independently, preserving every tag and both original
    # endpoints. This comparison includes bass attacks and older divisions.
    leave, back = receipt['leave'], receipt['back']
    pitch = receipt['key']
    assert pitch == grip['pitches'][1]
    i, = [i for i, (key, a, b, tag) in enumerate(notes)
          if key == pitch and (tag >> 1) & 7 == grip['shape'][1][0] and a < leave < back < b]
    key, a, b, tag = notes[i]
    assert not tag & 64 and .205-1e-8 <= back-leave <= .36+1e-8
    return notes[:i] + [[key, a, leave, tag], [key, back, b, tag | 64]] + notes[i+1:]


def inspect_pair(before, after, counts):
    from interior_contact_test import validate_interior
    for key in ('mode', 'name', 'group', 'spec', 'source', 'offers', 'calls', 'hand'):
        assert before[key] == after[key], key
    old, new, spec = before['result'], after['result'], before['spec']
    assert old.keys() == new.keys() and old['trace'].keys() == new['trace'].keys()
    for key in old.keys() - {'sha256', 'notes', 'trace'}:
        assert old[key] == new[key], key
    for key in old['trace'].keys() - {'grips'}:
        assert old['trace'][key] == new['trace'][key], key
    a, b = old['trace']['grips'], new['trace']['grips']
    calls = {c['start']: c for c in before['calls']}
    tested = {c['start']: c for c in after['calls']}
    assert list(calls) == [g['at'] for g in a]
    sections = old['trace'].get('sections', [])
    assert [s['label'] for s in sections] == spec.get('form', {}).get('order', [])
    meter, rows, body = score(spec)
    assert len(rows) == len(old['bass'])
    assert [(g['event'], g['part']) for g in a] == [
        (i, j) for i, slots in enumerate(rows) if i not in spec.get('silent', [])
        for j in range(len(slots))]
    counts.update(readings=1, notes=len(old['notes']), grips=len(a), calls=len(before['calls']),
                  offerCalls=len(before['offers']), offers=sum(bool(x) for x in before['offers']),
                  sections=len(sections), repeats=sum(bool(s['previous']) for s in sections),
                  retries=len(before['calls'])-len(calls))
    additions = []
    for g, h, prior, issued in zip(a, b, groups(old), groups(new), strict=True):
        assert 'interior' not in g and g == {k: v for k, v in h.items() if k != 'interior'}
        i, j, at = g['event'], g['part'], g['at']
        call = calls[at]
        assert call['after']['shape'] == g['shape']
        span = call['after']['span']
        ix, slot = rows[i][j]
        assert slot.b == g['written'] and slot.part == j
        section = next((s for s in sections if s['first'] <= i < s['stop']), None)
        double = len(g['shape']) == 2
        long = slot.d >= 3 and span >= 2.4
        masked = ix in spec.get('light', []) or any(
            n == i and lo <= j/len(rows[i]) < hi for n, lo, hi, _ in spec.get('hands', []))
        eligible = (long and double and not g['slur'] and not masked and not g.get('echo')
                    and len(rows[i]) == 1 and i+1 < len(rows) and i < body and spec['florid'] > 0
                    and (not section or i+1 < section['stop']) and slot.text in ('_', '53', '6', '63'))
        counts.update(long=int(long), longDoubles=int(long and double), free=int(eligible),
                      divisions=int(bool(g['division'])), echoes=int(bool(g.get('echo'))),
                      longDoubleEchoes=int(bool(g.get('echo')) and double and long),
                      strokes=len(g['strokes']))
        if 'interior' not in h:
            assert prior == issued
            continue
        assert eligible and before['mode'] != 'mask'
        info = h['interior']
        assert issued == split(prior, g, info)
        raw = (prior, g, call['after'])
        candidate = (issued, h, tested[at]['after'])
        gap, = validate_interior(raw, candidate, incoming=call['prior'],
                                 min_contact=.200, min_rest=.205)
        assert gap == (info['leave'], info['back'])
        leave, back = gap
        pitch = g['pitches'][1]
        assert pitch % 12 in slot.pcs and any(
            m % 12 == pitch % 12 and x <= back+1e-8 and y+1e-8 >= back+.030
            for m, x, y, _ in before['source']['notes'])
        # The existing final quarter and any pre-existing return remain intact.
        assert back <= at+span-span/slot.d+1e-8
        assert not g['division'] or g['division']['kind'] == 'rejoin'
        offset = (back-at)*slot.d*4/span
        assert abs(offset-round(offset)) < 1e-7
        assert info['at']+info['offset'] == round(offset)
        assert 0 < info['offset'] < info['length'] and 0 < info['probability'] <= 1
        assert (4*slot.beat+info['at']) % (16*Fraction(meter)) == info['phase']
        returning = bool(section and section['previous'])
        counts.update(additions=1, withDivision=int(bool(g['division'])), onRepeat=int(returning))
        additions.append(dict(mode=before['mode'], name=before['name'], seed=spec['seed'],
                              florid=spec['florid'], event=i, part=j, meter=meter,
                              quarters=slot.d, seconds=span, pitch=pitch, offset=round(offset),
                              oldRejoin=bool(g['division']), repeated=returning,
                              section=section and section['label'], interior=info))
    assert len(new['notes']) == len(old['notes']) + len(additions)
    assert bool(additions) == (old['sha256'] != new['sha256'])
    counts.update(changed=int(bool(additions)))
    return additions


def check():
    from checkpoint import PLAYER
    sys.path.insert(0, str(PLAYER))
    left, right = (json.loads((OUT/f'{mode}.json').read_text()) for mode in ('plain', 'trial'))
    assert left['flags'] == dict(FLAGS, INSIDE=0) and right['flags'] == dict(FLAGS, INSIDE=1)
    assert left['checkpoint'] == right['checkpoint'] and left['session'] != right['session']
    changed = sorted(k for k in left['files'].keys() | right['files'].keys()
                     if left['files'].get(k) != right['files'].get(k))
    assert changed == ['bridge.py', 'checkpoint.json', 'practice/inside_phase.py',
                       'practice/inside_return.py', 'practice/inside_weights.json', 'worker.js'], changed
    rows, counts = [], {}
    with gzip.open(OUT/'plain.jsonl.gz', 'rt') as old, gzip.open(OUT/'trial.jsonl.gz', 'rt') as new:
        for a, b in zip(map(json.loads, old), map(json.loads, new), strict=True):
            try:
                rows.extend(inspect_pair(a, b, counts.setdefault(a['mode'], Counter())))
            except Exception as e:
                e.add_note(str((a['mode'], a['name'], a['group'], a['spec']['seed'], a['spec']['florid'])))
                raise
    assert {k: v['readings'] for k, v in counts.items()} == dict(
        catalog=39, forms=17, exercise=160, mask=12, repeat=2)
    assert counts['mask']['changed'] == 0 and counts['exercise']['additions']
    assert counts['repeat']['onRepeat'] and counts['repeat']['longDoubleEchoes']
    assert counts['catalog']['withDivision'] and counts['exercise']['withDivision']
    assert {r['name'] for r in rows if r['mode'] == 'exercise'} == {'whole', 'compound'}
    summary = dict(plain=left['session'], trial=right['session'], checkpoint=left['checkpoint'],
                   changedFiles=changed, counts=counts)
    print(json.dumps(summary, indent=2))
    (OUT/'report.json').write_text(json.dumps(dict(**summary, additions=rows), indent=2)+'\n')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run the audit with assertions enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['plain', 'trial', 'check'])
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if args.mode == 'check':
        os.environ['CONTINUONET_ROUND'] = str(FLAGS['ROUND'])
        check()
    else:
        run(args.mode)
