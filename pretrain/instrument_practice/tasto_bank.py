"""Optional sparse sul tasto bank, built beside the ordinary Wolfe bass viol."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
from zipfile import ZipFile
from zlib import crc32

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import viol_bank as v

BANK = v.ROOT / 'banks/tasto'
PATTERN = re.compile(r'VdG/BVdG-tasto(sul[ACDEG]|open)?-([A-G]#?[2-4])-(ppp|pp|p|mp|mf)\.wav')
COURSE = {'sulD': 6, 'sulG': 5, 'sulC': 4, 'sulE': 3, 'sulA': 2}
LAYER = {'ppp': 'p', 'pp': 'p', 'p': 'p', 'mp': 'mf', 'mf': 'mf'}
MAX_CENTS = 55


def source(fetch):
    """Reuse the ordinary bank's ZIP directory and license. Request only individual WAV members."""
    with ZipFile(v.SRC/'directory.bin') as archive:
        rows = sorted(archive.infolist(), key=lambda r: r.header_offset)
        license_file = archive.getinfo('licenseandreadme.txt')
    text = (v.SRC/license_file.filename).read_bytes()
    if (crc32(text) != license_file.CRC or v.LICENSE.encode() not in text
            or b'Kristina Wolfe' not in text):
        raise ValueError('Missing source credit or license')
    selected = {}
    for r, following in zip(rows, rows[1:]):
        label = PATTERN.fullmatch(r.filename)
        if not label or r.file_size < 2*v.RATE:
            continue
        note = label[2]
        nominal = 12*(int(note[-1])+1) + 'C D EF G A B'.index(note[0]) + note.count('#')
        # Filename convention is approximately A440. A415 targets are a semitone higher.
        if nominal+1 in v.KEYS:
            selected[r.filename] = (r, following.header_offset + v.DIRECTORY - 1)
    if len(selected) != 59:
        raise ValueError('Unexpected tasto library')

    def obtain(name):
        r, stop = selected[name]
        path = v.SRC/name
        if fetch and not path.is_file():
            raw = v.portion(v.DIRECTORY + r.header_offset, stop)
            n, extra = struct.unpack_from('<HH', raw, 26)
            if raw[:4] != b'PK\x03\x04' or raw[30:30+n] != name.encode() or r.compress_type:
                raise ValueError('Unexpected ZIP member ' + name)
            i = 30+n+extra
            data = raw[i:i+r.file_size]
            if len(data) != r.file_size or crc32(data) != r.CRC:
                raise ValueError('ZIP checksum failure ' + name)
            path.write_bytes(data)
        if crc32(path.read_bytes()) != r.CRC:
            raise ValueError('Local checksum failure ' + name)
        return name

    with ThreadPoolExecutor(max_workers=3) as executor:
        return sorted(executor.map(obtain, selected))


def placement(name, m):
    tag = PATTERN.fullmatch(name)[1]
    if not tag:
        return {}
    if tag == 'open':
        if m not in v.OPEN:
            return None
        course = v.OPEN.index(m)+1
    else:
        course = COURSE[tag]
    fret = m-v.OPEN[course-1]
    if not 0 <= fret <= 7:
        return None
    fields = dict(recordedCourse=course, course=course, fret=fret)
    if fret or tag == 'open':
        fields['open'] = tag == 'open'
    return fields


def destination(name):
    return 'viol-' + Path(name).stem.removeprefix('BVdG-').replace('#', 's') + '.flac'


def encode(name, pcm):
    # The ordinary writer stages inside the sealed bank. Keep even temporary files separate.
    with tempfile.TemporaryDirectory(dir=BANK) as tmp:
        path = Path(tmp)/name
        subprocess.run(['flac', '-s', '--verify', '--no-padding', '--force-raw-format',
                        '--endian=little', '--sign=signed', '--channels=1', '--bps=16',
                        '--sample-rate=44100', '--input-size='+str(pcm.nbytes), '-o', str(path), '-'],
                       input=pcm.tobytes(), check=True)
        digest = sha256(path.read_bytes()).hexdigest()
        path.replace(BANK/name)
    return digest


def period_error(x, hz):
    # Check the period across the actual loop boundary, independent of the harmonic estimate.
    lag = v.RATE/hz
    q = np.arange(int(.98*lag), int(1.02*lag)+2)
    z = np.correlate(np.tile(x, 2)[q[0]:q[-1]+len(x)], x, 'valid')
    i = int(np.argmax(z))
    if i in (0, len(z)-1):
        return float('inf')
    left, mid, right = z[i-1:i+2]
    period = q[i]+.5*(left-right)/(left+right-2*mid)
    return abs(1200*np.log2(lag/period))


def checks(m, entry, x):
    a, b = (round(t*v.RATE) for t in entry['loop'])
    if not (0 < a < b < entry['release']*v.RATE < len(x)
            and x[b-1] == x[a-1] and x[0] == x[-1] == 0
            and abs(len(x)/v.RATE - entry['seconds']) < 1e-7
            and abs(v.rms(x[a:b])*entry['gain'] - v.TARGET[entry['layer']]) < 1e-6):
        raise ValueError('Invalid splice or calibration ' + entry['source'])
    cents = abs(1200*np.log2(v.target(m)/entry['hz']))
    error = period_error(x[a:b], entry['hz'])
    peak = np.max(abs(x))*entry['gain']
    if not (entry['match'] >= .80 and cents <= MAX_CENTS and error < 10 and peak < .8
            and entry['settle'] is not None and 0 <= entry['attack'] <= .30
            and entry['attack'] <= entry['settle'] <= .50 < entry['release']
            and entry['decayMeasured'] and 0 < entry['decay'] <= entry['seconds']-entry['release']+.001):
        return None
    return dict(cents=cents, period_error=error, peak=peak, correlation=entry['match'],
                loop_s=(b-a)/v.RATE, attack_s=entry['attack'], settle_s=entry['settle'])


def select(names):
    options = {}
    skipped = Counter()
    for name in names:
        row = v.inspect(name)
        if not row:
            skipped['inspection'] += 1
            continue
        m = row['m']
        fields = placement(name, m)
        if fields is None:
            skipped['outside hand model'] += 1
            continue
        # v.inspect parses 'ord' labels. Only use our verified 'tasto' metadata.
        row['course'] = fields.get('course')
        item = v.prepare(row)
        if not item:
            skipped['no stable splice'] += 1
            continue
        entry, pcm, level = item
        layer = LAYER[row['dynamic']]
        entry.update(fields, layer=layer, gain=round(v.TARGET[layer]/level, 7), file=destination(name))
        if checks(m, entry, pcm.astype(float)/32768) is None:
            skipped['quality'] += 1
            continue
        # Never guess a string or borrow the next key. Prefer an explicit string
        # to an unknown variant at that pitch and preserve distinct labelled courses.
        rank = (row['dynamic'] != layer, row['cost'], name)
        key = m, layer, fields.get('course', 0)
        if key in options:
            skipped['alternate take'] += 1
            if rank >= options[key][0]:
                continue
        options[key] = rank, entry, pcm
    labelled = {(m, layer) for m, layer, course in options if course}
    notes = {}
    for (m, layer, course), (_, entry, pcm) in sorted(options.items(),
            key=lambda p: (p[0][0], list(v.TARGET).index(p[0][1]), p[0][2])):
        if not course and (m, layer) in labelled:
            skipped['labelled alternative'] += 1
            continue
        if (v.BANK/entry['file']).exists():
            raise ValueError('Ordinary bank name collision')
        entry['sha256'] = encode(entry['file'], pcm)
        notes.setdefault(str(m), []).append(entry)
    print('Exclusions', dict(skipped))
    return notes


def high_band(bank, m, row):
    """Median loop power share above 1 kHz in dB, with both sources tuned to the same key."""
    a, b = (round(t*v.RATE) for t in row['loop'])
    loop = v.decode(bank/row['file'], row['sha256'])[a:b]
    n = v.RATE//5
    hz = np.fft.rfftfreq(n, 1/v.RATE)*v.target(m)/row['hz']
    band = (hz > 30) & (hz < 9000)
    upper = band & (hz >= 1000)
    shares = []
    for i in np.linspace(0, len(loop)-n, 11).astype(int):
        power = abs(np.fft.rfft(loop[i:i+n]*np.hanning(n)))**2
        shares.append(10*np.log10(power[upper].sum()/power[band].sum()))
    return np.median(shares)


def compare(matches):
    print('MIDI, course, layer, ordinary/tasto dynamics, centroids Hz and upper-band shares dB')
    pairs = []
    for m, peer, entry in matches:
        a, b = peer['brightnessHz'], entry['brightnessHz']
        u, w = high_band(v.BANK, m, peer), high_band(BANK, m, entry)
        print(m, entry['course'], entry['layer'], peer['sourceDynamic'], entry['sourceDynamic'],
              a, b, round(u, 2), round(w, 2))
        pairs.append((a, b, u, w, peer['sourceDynamic'] == entry['sourceDynamic']))
    for subset in [pairs, [pair for pair in pairs if pair[-1]]]:
        if subset:
            a, b, u, w, _ = np.transpose(subset)
            print(len(a), 'pairs, lower centroid', int(np.sum(b < a)),
                  'median ordinary / tasto / paired delta Hz', np.median(a), np.median(b), np.median(b-a))
            print('Lower 1 kHz share', int(np.sum(w < u)), 'median paired delta dB', np.median(w-u))


def validate(data):
    assert data['instrument'] == 'viol' and data['technique'] == 'tasto'
    assert data['license'] == v.LICENSE and data['archive'] == v.URL
    assert data['notes'] and 'Kristina Wolfe' in data['credit']
    v.decode.cache_clear()
    seen, stats = set(), []
    layers, courses = Counter(), Counter()
    ordinary = json.loads((v.BANK/'manifest.json').read_text())['notes']
    matches = []
    for key, rows in data['notes'].items():
        m = int(key)
        assert m in v.KEYS and rows
        for entry in rows:
            name = entry['source']
            label = PATTERN.fullmatch(name)
            assert label and label[3] == entry['sourceDynamic']
            assert LAYER[label[3]] == entry['layer']
            assert entry['file'] == destination(name) and entry['file'] not in seen
            assert not (v.BANK/entry['file']).exists()
            seen.add(entry['file'])
            assert {k:entry[k] for k in ('course','recordedCourse','fret','open') if k in entry} == placement(name, m)
            # Absolute paths make v.decode read only the separate tasto bank.
            x = v.decode(BANK/entry['file'], entry['sha256'])
            result = checks(m, entry, x)
            if result is None:
                raise ValueError('Failed quality gate ' + name)
            stats.append(list(result.values()))
            layers[entry['layer']] += 1
            courses[entry.get('course')] += 1
            if 'course' in entry:
                peers = [peer for peer in ordinary[key] if peer.get('course') == entry['course']
                         and peer['layer'] == entry['layer']]
                if peers:
                    peer = min(peers, key=lambda p: (p['sourceDynamic'] != entry['sourceDynamic'],
                                                      abs(v.target(m)-p['hz'])))
                    matches.append((m, peer, entry))
    print('Keys', len(data['notes']), 'files', len(seen), 'layers', layers, 'courses', courses)
    for metric, values in zip(result, np.transpose(stats)):
        print(metric, 'min / median / max', np.round(np.percentile(values, [0, 50, 100]), 5))
    compare(matches)


def build(fetch):
    BANK.mkdir(parents=True, exist_ok=True)
    data = dict(instrument='viol', technique='tasto',
                credit='Kristina Wolfe, Orchidea viola da gamba 0.1. Bass sul tasto tones trimmed, looped and converted to FLAC.',
                url='https://www.orch-idea.org/datasets/', archive=v.URL, license=v.LICENSE,
                notes=select(source(fetch)))
    validate(data)
    with tempfile.TemporaryDirectory(dir=BANK) as tmp:
        path = Path(tmp)/'manifest.json'
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False)+'\n')
        path.replace(BANK/path.name)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--fetch', action='store_true', help='Fetch missing isolated sul tasto WAVs')
    mode.add_argument('--check', action='store_true', help='Verify the local sul tasto bank and compare with ordinary')
    args = parser.parse_args()
    if args.check:
        validate(json.loads((BANK/'manifest.json').read_text()))
    else:
        build(args.fetch)
