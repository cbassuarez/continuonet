"""Prepare the native reference readings, then audit a local browser comparison.

.venv/bin/python -IB dev/practice/viol_transition_excerpt.py --prepare
node dev/practice/viol_transition_browser.mjs
.venv/bin/python -IB dev/practice/viol_transition_excerpt.py

The last command needs only the saved evidence. It does not start Chrome.
"""
import argparse
import array
from hashlib import sha256
import json
from math import log10
from pathlib import Path
import sys
import wave

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from viol_transition import LOCAL, OUT, load, read

DEST = OUT / 'listen'
NATIVE = DEST / 'native.json'
PANELS = [
    ('Loure', 71102, 35.64),
    ('Allemanda', 71107, 64.4),
    ('Gavotta', 71102, None),
]


def emit(path, text):
    if path.exists():
        assert path.read_text() == text, path
    else:
        path.write_text(text)


def prepare():
    old, new, _ = load()
    rows = json.loads((OUT / 'results.json').read_bytes())['internal']
    runs = []
    for name, seed, start in PANELS:
        path = LOCAL / 'sustain/inventory' / ('seed-71107' if seed == 71107 else '')
        cases = json.loads((path / 'native.json').read_bytes())['cases']
        case, = [c for c in cases if c['name'] == name]
        row, = [r for r in rows if (r['name'], r['seed']) == (name, seed)]
        spec = case['spec']
        item = json.loads((OUT / (case['sha256']+'.json')).read_bytes())
        a, _ = read(old, spec, item)
        b, _ = read(new, spec, item, audit=True)
        assert a['sha256'] == case['sha256'] == row['old'] and b['sha256'] == row['new']
        assert a['trace']['proposalSHA256'] == b['trace']['proposalSHA256']
        if start is None:
            assert a['sha256'] == b['sha256']
            assert not any(s['pause_ms'] for s in a['trace']['sections'])
            start = round(a['bass'][22]-3, 3)
        runs.append(dict(name=name, seed=seed, spec=spec, start=start, duration=6, first=a, trial=b))
    DEST.mkdir(exist_ok=True)
    emit(NATIVE, json.dumps(runs))


def audio(name):
    with wave.open(str(DEST / (name+'.wav'))) as f:
        assert (f.getnchannels(), f.getframerate(), f.getsampwidth()) == (2, 44100, 2)
        return f.readframes(f.getnframes())


def rms(pcm, begin, end):
    samples = array.array('h', pcm[round(begin*44100)*4:round(end*44100)*4])
    if sys.byteorder != 'little':
        samples.byteswap()
    return 10*log10(sum(x*x for x in samples)/len(samples)/32768**2)


def validate(record, native):
    saved, fresh, offline = record['replay'], record['fresh'], record['stats']
    assert fresh['sha'] == native['sha256']
    assert fresh['proposal'] == native['trace']['proposalSHA256']
    for key in ('bass','length','notes'):
        assert fresh[key] == native[key]
    assert fresh['files'] == saved['files']
    fresh_error = replay_error = 0
    for x, y, z in zip(fresh['strokes'],saved['strokes'],offline['strokes'],strict=True):
        assert x['file'] == y['file'] == z['file']
        for stroke in (x,y,z):
            assert abs(stroke['body']['at']-stroke['on']) < 1e-9
            width = min(.055, .38*(stroke['off']-stroke['on']))
            assert abs(stroke['release']['at']+width-stroke['off']) < 1e-9
        for key in ('body','release'):
            for field in ('channelHashes', 'rate', 'sampleRate', 'frames', 'loop'):
                assert x[key][field] == y[key][field] == z[key][field]
            fresh_error = max(fresh_error,abs(x[key]['at']-z[key]['at']))
            replay_error = max(replay_error,abs(x[key]['at']-y[key]['at']))
    assert fresh_error < 1e-9 and replay_error <= .002500001
    return dict(contacts=len(fresh['notes']), offlineErrorSeconds=fresh_error,
                replayErrorSeconds=replay_error, live=fresh['live'], replayLive=saved['live'])


def audit():
    runs = json.loads(NATIVE.read_bytes())
    summary = json.loads((DEST / 'summary.json').read_bytes())
    checks = {}
    links = ['# Bass viol at the repeat', '',
             'The first six seconds use the original reading. The trial starts at 6.6 seconds.',
             'Both are full-room excerpts at the original gain with a 120 ms fade at the end.', '']
    for case, run in zip(runs, summary['runs'], strict=True):
        assert run['label'] == f"{case['name']}-{case['seed']}"
        assert (run['start'],run['duration']) == (case['start'],case['duration'])
        pair = audio(run['target'])
        assert len(pair) == 4*round(12.6*44100)
        assert sha256(pair).hexdigest() == run['sha256']
        assert not any(pair[4*44100*6:round(6.6*44100)*4])
        links.extend([f"## {case['name']} {case['seed']}", '', f"[Listen to both]({run['target']}.wav)", ''])
        records = []
        row = checks[run['label']] = {}
        for index, label in enumerate(('first', 'trial')):
            path = run['paths'][index]
            rec = json.loads((DEST / (path+'.json')).read_bytes())
            assert rec['pin'] == summary['mounts'][index][1]
            records.append(rec)
            row[label] = validate(rec,case[label])
            pcm = audio(path)
            assert sha256(pcm).hexdigest() == rec['audio']['pcmSHA256']
            first = 4*round(6.6*44100)*index
            flat = 4*round(5.88*44100)
            assert pair[first:first+flat] == pcm[:flat]
            links.append(f"[{label.title()} Play]({rec['fresh']['url']}) · [Saved take]({rec['fresh']['link']})")
            links.append('')
            if case['name'] == 'Loure':
                at = rec['fresh']['bass'][34]-run['start']
                row[label]['restRmsDbFS'] = rms(pcm, at-.048, at)
                row[label]['attack100msDbFS'] = rms(pcm, at, at+.1)
            if case['name'] == 'Allemanda':
                row[label]['lateRmsDbFS'] = rms(pcm, 68-run['start'], 70-run['start'])
        a, b = [r['fresh'] for r in records]
        assert a['bass'] == b['bass'] and a['length'] == b['length']
        if case['name'] == 'Loure':
            rest = a['bass'][34] - .048
            assert a['notes'][59][2] > rest > b['notes'][59][2]
            assert a['notes'][60][1] > b['notes'][60][1] == a['bass'][34]
        elif case['name'] == 'Allemanda':
            assert .310 < a['notes'][-1][1] - b['notes'][-1][1] < .312
            assert a['files'][-1].endswith('-f.flac') and b['files'][-1].endswith('-mf.flac')
        else:
            assert a['notes'] == b['notes'] and a['files'] == b['files']
            assert run['delta']['maxLsb'] <= 1
    emit(DEST / 'urls.md', '\n'.join(links))
    emit(DEST / 'checked.json', json.dumps(checks, indent=2)+'\n')
    print(json.dumps(checks, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare',action='store_true')
    assert __debug__
    if parser.parse_args().prepare:
        prepare()
    else:
        audit()
