"""Bind the R058 research checkpoint to audio, browser and physical comparisons."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json, wave, zipfile, gzip, sys
import numpy as np

D = Path(__file__).resolve().parent
L = D.parents[1] / 'local/round058'


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads((D / p).read_bytes())


def panels():
    before, after = (read('panel-' + v + '.json') for v in ('056', '058'))
    assert before['script'] == after['script'] == digest(D / 'panel.py')
    restored = {(r['id'], r['mode']): r for r in read('trace.json')}
    assert len(restored) == 9
    counts = Counter()
    for old, new in zip(before['cases'], after['cases'], strict=True):
        assert old['id'] == new['id'] and old['source'] == new['source']
        for mode, trial in new['arms'].items():
            ref = old['arms'][mode]
            if 'error' in ref:
                assert "assert base['round024'].get('performance54')" in ref['error']
                trace = restored.pop((old['id'], mode))
                assert trace['old']['status'] == 'declined' and trace['explicit'] is None
                assert trace['identical'] and trace['midi'] == trial['midi']
                counts['missing_plan'] += 1
            else:
                assert trial['status'] == ref['status']
                counts['wrong_reference'] += not ref['reference']
                if trial['midi'] != ref['midi']:
                    counts[trial['status'] + '_changes'] += 1
            assert trial['reference'] and trial['unchanged'] == (trial['status'] != 'explicit')
            counts[trial['status']] += 1
    assert not restored and counts == Counter(missing_plan=9, wrong_reference=40, off_changes=4,
        declined_changes=24, explicit_changes=12, explicit=79, off=44, declined=317)
    return counts


def audio(takes):
    result = {}
    audio = read('audio.json')
    assert audio['checkpoint'] == takes['checkpoint']
    for key, item in audio['files'].items():
        path = L / (key + '.wav')
        assert digest(path) == item['sha256']
        with wave.open(str(path)) as f:
            assert f.getnchannels() == 2 and f.getsampwidth() == 2 and f.getframerate() == 44100
            assert abs(f.getnframes() / 44100 - item['duration']) < .00051
    def sound(name):
        with wave.open(str(L / ('continuonet-' + name + '.wav'))) as f:
            return np.frombuffer(f.readframes(f.getnframes()), '<i2').astype(float).reshape((-1, 2)) / 32767
    def rms(x):
        return float(np.sqrt(np.mean(x*x)))
    for item in audio['windows']:
        name = item['name']
        if name in ('wave', 'circle'):
            a, b = sound(name + '-ordinary'), sound(name)
            assert len(a) == len(b)
            start = round(item['at'] * 44100)
            lead, delta = rms((a-b)[:start]), rms((a-b)[start:start+44100])
            # Confirm that repeated activity continues into each harmony and through the ending.
            windows = [rms(b[round(t*44100):round((t+.55)*44100)]) for t in item['bass']]
            assert min(windows) > .001
            result[name] = dict(lead=lead, delta=delta, bass_windows=windows)
        else:
            lead, delta = item['lead'], item['delta']
        assert lead < .0001 and delta > .001
    return result


def verify():
    assert __debug__ and sys.dont_write_bytecode
    seal = read('candidate.json')
    p = L / seal['source']
    assert digest(p.with_suffix('.zip')) == seal['after_sha256']
    meta = json.loads((p/'r058/manifest.json').read_bytes())
    assert meta['parent_zip'] == seal['parent'] == read('../round056/candidate.json')['after_sha256']
    assert meta['sha256'] == seal['checkpoint'] == sha256(json.dumps(meta['files'],sort_keys=True).encode()).hexdigest()
    with zipfile.ZipFile(p.with_suffix('.zip')) as z:
        assert set(z.namelist()) == set(meta['files']) | {'r058/manifest.json'}
        for filename in z.namelist():
            assert z.read(filename) == (p / filename).read_bytes()
            if filename in meta['files']:
                assert digest(p / filename) == meta['files'][filename]
    assert digest(p/'r058/order58.py') == digest(D/'order58.py')
    reg = read('regression.json')
    assert reg['archive'] == seal['after_sha256'] and reg['summary']['identical'] == 400
    assert all(not j['bad'] for j in reg['jobs'])
    jobs = [json.loads(row) for row in (L / 'regression.jsonl').read_bytes().splitlines()]
    assert len(jobs) == 400 and sum(r['auto'] for r in jobs) == 26
    accepted = read('accepted.json')
    assert accepted['archive'] == seal['after_sha256']
    assert accepted['ledgers'] == read('../round056/accepted/results.json')['direct']['after']
    assert accepted['responses'] == read('../round056/accepted/results.json')['bridge']['after']
    assert read('brush/results.json')['summary']['restored'] == [0, 2, 4, 6, 8, 10]
    assert not read('handoff/results.json')['errors']
    info = read('routes.json')['info']
    for key in ('entry', 'ui', 'transportBridge', 'bridge', 'release'):
        assert info[key] == read('../round056/routes.json')['info'][key]
    takes = read('takes.json')
    assert info['checkpoint'] == seal['checkpoint'] == takes['checkpoint']
    assert info['model'] == seal['after_sha256']
    for file in ('worker.json', 'route.json', 'fresh.json'):
        assert read(file)['session'] == info['session']
    assert len(takes['cases']) == 8 and read('routes.json')['count'] == 338
    for name, case in takes['cases'].items():
        assert case['sha256'] == read('worker.json')['cases'][name]['midi']
        assert read('route.json')['probes'][name]['scheduledExactly']
    ledger = L.parent/'round056/trials/player-67eddc763680.json.gz'
    trials = json.loads(gzip.decompress(ledger.read_bytes()))
    assert trials['archive'] == seal['parent']
    plain = [r for r in trials['rows'] if r['arm'] == 'ordinary']
    automatic = [r for r in plain if r['trace'].get('roll')]
    assert len(plain) == 42 and len(automatic) == 2
    for row in automatic:
        mode = row['trace']['roll']['mode']
        base = takes['cases']['source-r058-' + mode]
        played = read('fresh.json')['observed'][mode]
        assert played['identical'] and played['hit']['midi'] == row['midi'] == base['sha256']
        assert takes['cases']['return-r058-' + mode]['automatic'] == row['trace']
    assert not read('../round057/results.json')['passed']
    result = dict(seal=seal, sessions=info, comparisons=panels(), sound=audio(takes), automatic_rises=26,
                  automatic_rolls=[r['index'] for r in automatic], files={str(f.relative_to(D)): digest(f)
                  for f in sorted(D.rglob('*')) if f.is_file() and f.suffix in ('.py','.json','.md','.mjs')
                  and f != D/'receipt.json'})
    (D / 'receipt.json').write_text(json.dumps(result, indent=1) + '\n')
    print(seal['source'], result['comparisons'], result['sound'])


if __name__ == '__main__':
    verify()
