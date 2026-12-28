"""Exercise the actual patched bridge, including independent restoration of R106 history.

Run .venv/bin/python -IB dev/practice/form_test.py [--catalog] from the checkout.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SITE = Path(os.environ.get('CONTINUONET_SITE', ROOT.parent / 'cbassuarez.github.io')).resolve()
sys.path.insert(0,str(HERE))
from checkpoint import PLAYER


def bridge(instrument='harpsichord'):
    sys.path[:0] = [str(HERE), str(HERE.parent), str(PLAYER)]
    import preview
    sys.path.insert(0, str(preview.STUDY))
    files, info = preview.snapshot()
    if instrument == 'viol' and instrument not in info['recordings']:
        raise ValueError('No verified bass viol recordings')
    os.chdir(PLAYER)
    api = {}
    if 'practice/bow_bars.py' in files:
        # Import the two mounted modules byte for byte. The default Python
        # path points to their earlier, unmodified versions on disk.
        from types import ModuleType
        prior={name:sys.modules.get(name) for name in ('bow_return','string_player')}
        try:
            for name in prior:
                module=ModuleType(name)
                module.__file__=str(preview.STUDY/(name+'.py'))
                sys.modules[name]=module
                exec(compile(files['practice/'+name+'.py'],module.__file__,'exec'),vars(module))
            exec(files['bridge.py'], api)
        finally:
            for name,previous in prior.items():
                if previous is None:
                    sys.modules.pop(name,None)
                else:
                    sys.modules[name]=previous
    else:
        exec(files['bridge.py'], api)
    api['modules'] = {k: files[k].decode() for k in (
        'address.js','audio.js','strings.js','take.js','music.js','character.js','form.js','presets.js')}
    return api


def score(kind, seed):
    # Original test material. No preview event may enter the issued schedule.
    bars = dict(A='C3*2 F3*2 | D3*2 E3*2 | A2*2 D3*2 | G2*2 C3*2',
                B='E3*2 A2*2 | F3*2 G3*2 | C3*2 F3*2 | G2*2 C3*2',
                C='A2*2 E3*2 | A2*2 F3*2 | D3*2 G2*2 | G3*2 C3*2')
    order = 'AABB' if kind == 'binary' else 'ABACA'
    return dict(form=dict(kind=kind, order=list(order), counts=[8] * len(order)),
                text=' | '.join(bars[k] for k in order), meter='4/4', key='C',
                style='air', instrument='harpsichord', timing='auto', bpm=97,
                school='continuo', closing='key', florid=1, passes=1, seed=seed, tries=4)


def run(api, c, prior=''):
    r = json.loads(api['realize'](json.dumps(c)))
    assert 'error' not in r, r
    past = list(prior)
    order = c['form']['order'] * c['passes']
    stages = r['trace']['sections']
    assert [row['label'] for row in stages] == order
    first = 0
    for n, row in zip(c['form']['counts'] * c['passes'], stages, strict=True):
        assert row['previous'] == min(8, past.count(row['label'])), row
        assert (row['first'], row['stop']) == (first, first + n)
        assert 0 <= row['pause_ms'] <= 80
        assert r['bass'][first] == 0 or first
        past.append(row['label'])
        first += n
    assert len(r['bass']) == first + int(bool(c.get('finish')))
    assert all(t < u for t, u in zip(r['bass'], r['bass'][1:]))
    assert all(0 <= a < b <= r['length'] + 1e-9 for m, a, b, u in r['notes'])
    assert r['join29']['after']['body']['closed'] == (not c.get('finish'))
    if c['instrument'] == 'viol':
        assert r['trace']['instrument'] == c['instrument']
        assert r['trace']['proposalSHA256'] != r['sha256']
        assert {g['event'] for g in r['trace']['grips']} == set(range(first)) - set(c.get('silent', ()))
    print(''.join(order), [s['previous'] for s in stages], first, 'bass events,',
          len(r['notes']), 'notes,', round(r['length'], 2), 'seconds', flush=True)
    return r


def control(api, seed):
    # Keep the seed, last strain's exact hand, voice and pulse fixed. Remove only
    # the recovered refrain observation from the reader input at the first return.
    read = api['_read']
    requests = []

    def capture(c, section=False):
        requests.append(copy.deepcopy(c))
        return read(c, section)

    api['_read'] = capture
    try:
        r = run(api, score('rondeau', seed))
    finally:
        api['_read'] = read
    same = requests[2]
    after = same['continuation']['after']
    del after['body']['form106']
    after['digest'] = api['fingerprint'](after['body'])
    altered = json.loads(read(same, section=True))
    assert 'error' not in altered, altered
    section = r['trace']['sections'][2]
    assert altered['seed'] == section['seed']
    begin = r['bass'][section['first']]
    end = r['bass'][section['stop']] - r['trace']['sections'][3]['pause_ms'] / 1000
    count = sum(begin <= on < end - .01 for m, on, off, u in r['notes'])
    withheld = sum(on < altered['bass'][8] - .01 for m, on, off, u in altered['notes'])
    print('ABACA third strain, seed', section['seed'], 'notes with/without memory', count,
          withheld, 'R106 observations', section['played'], altered['variation'][0]['played'], flush=True)
    if seed in (71186, 71155):
        assert count == withheld and altered['sha256'] == section['midiSHA256']
    else:
        assert count != withheld and altered['sha256'] != section['midiSHA256']


def stream(api):
    c = score('binary', 71102)
    lead = ' '.join(c['text'].split()[:2])
    r = run(api, dict(c, finish=lead, continuation=dict(after=None, keep=32)))
    hand = r['join29']['after']
    continuation = dict(after=hand, keep=None)
    q = run(api, dict(c, continuation=continuation), prior='AABB')
    assert q['join29']['before'] == hand['digest']
    hand['body']['strains']['heard']['B']['past'][0][3] += 1
    assert 'error' in json.loads(api['realize'](json.dumps(dict(c, continuation=continuation))))
    bad = dict(c, text=c['text'].replace('C3*2', 'C3*1', 1))
    assert 'error' in json.loads(api['realize'](json.dumps(bad)))


def unstructured(api):
    # Ordinary grounds use exactly the pre-existing local bridge.
    import sequence
    original = {}
    exec(sequence.bridge((SITE / 'public/labs/continuonet/bridge.py').read_bytes()), original)
    c = score('binary', 71102)
    del c['form']
    c['text'] = 'C3*2 F3*2 | D3*2 E3*2 | A2*2 D3*2 | G2*2 C3*2'
    for request in (c, dict(c, instrument='organ', finish='C3*2 F3*2',
                           continuation=dict(after=None, keep=8), silent=[1], hands=[[2, 0, 1, 'solo']])):
        config = json.dumps(request)
        baseline = original['realize'](config)
        assert 'error' not in json.loads(baseline)
        assert api['realize'](config) == baseline
    print('Original and installed unstructured bridge responses agree byte for byte')


def projection(api):
    c = score('binary', 71102)
    silence = [1, 9, 17, 25]
    alone = [2, 10, 18, 26]
    c.update(silent=silence, hands=[[i, 0, 1, 'solo'] for i in alone], light=silence + alone, florid=0)
    r = run(api, c)
    for i in silence + alone:
        sounding = [m for m, a, b, u in r['notes'] if a < r['bass'][i + 1] - .01
                    and b > r['bass'][i] + .01]
        assert sounding == ([] if i in silence else [50 if i < 16 else 53])


def catalog(api, selection, instrument, seed):
    context = dict(instrument=instrument, seed=seed, modules=api.get('modules', {}))
    cases = json.loads(subprocess.check_output(
        ['node', HERE / 'form_test.mjs', '--context'], input=json.dumps(context), cwd=ROOT, text=True))
    assert set(selection) <= set(cases), set(selection) - set(cases)
    failures = []
    outputs = {}
    for name, case in cases.items():
        if selection and name not in selection:
            continue
        assert case['instrument'] == instrument and case['seed'] == seed
        print(name, instrument, seed, end=' ', flush=True)
        try:
            r = outputs[name] = run(api, case)
            if name in ('Menuet', 'Rondeau') and instrument == 'harpsichord' and seed == 71102:
                times = r['bass'] + [r['length']]
                pitches = {}
                for section in r['trace']['sections']:
                    label = section['label']
                    start, stop = times[section['first']], times[section['stop']]
                    played = [m for m, a, b, u in r['notes'] if start <= a < stop]
                    assert played != pitches.get(label)
                    pitches[label] = played
                    print(label, len(played), 'notes', flush=True)
        except AssertionError as e:
            print(str(e)[:480], flush=True)
            failures.append(name)
    assert not failures, failures
    assert outputs
    subprocess.run(['node', HERE / 'form_test.mjs', '--play'], cwd=ROOT,
                   input=json.dumps(dict(context, readings=outputs)), check=True, text=True)
    sections = [s for r in outputs.values() for s in r['trace']['sections']]
    totals = dict(forms=len(outputs), strains=len(sections), returns=sum(bool(s['previous']) for s in sections),
                  bass=sum(len(r['bass']) for r in outputs.values()), notes=sum(len(r['notes']) for r in outputs.values()))
    if instrument == 'viol':
        tasto = [sum(n[3] > 255 for n in r['notes']) for r in outputs.values()]
        totals.update(tasto=sum(tasto), v3=sum(bool(n) for n in tasto))
    if instrument == 'organ':
        answers = [s['organ']['added'] for s in sections if s.get('organ') and s['organ']['added']]
        totals.update(answers=len(answers), rank4=sum(answers))
    print(instrument, seed, totals, flush=True)


if __name__ == '__main__':
    args = argparse.ArgumentParser()
    args.add_argument('--catalog', nargs='*')
    args.add_argument('--control', type=int, default=71222)
    args.add_argument('--seed', type=int, default=71102)
    args.add_argument('--instrument', choices=['organ', 'harpsichord', 'viol'], default='harpsichord')
    options = args.parse_args()
    if options.instrument == 'viol' and options.catalog is None:
        args.error('Use --catalog for bass viol tests')
    api = bridge(options.instrument)
    if options.catalog is None:
        control(api, options.control)
        stream(api)
        projection(api)
        unstructured(api)
    else:
        catalog(api, options.catalog, options.instrument, options.seed)
