"""Build a bass viol sampler from Kristina Wolfe's isolated Orchidea tones."""
import argparse
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import subprocess
import tempfile
import wave
from zipfile import ZipFile
from zlib import crc32

import numpy as np

ROOT = Path(__file__).resolve().parents[2] / 'local/instrument_practice'
SRC = ROOT / 'sources/viol'
BANK = ROOT / 'banks/viol'
URL = 'https://www.orch-idea.org/data/db/Orchidea_VdG_0.1.zip'
LICENSE = 'https://creativecommons.org/licenses/by/4.0/'
SIZE = 1123995720
DIRECTORY = SIZE - 1048576
RATE = 44100
HOP = 441
KEYS = range(38, 70)
OPEN = (62, 57, 52, 48, 43, 38)  # hands.TUNINGS, treble first
FIFTHS = (-3, 4, -1, -6, 1, -4, 3, -2, 5, 0, -5, 2)
PATH = re.compile(r'VdG/BVdG-ord(?:sul[A-Za-z]|open)?-[A-G]#?[1-5]-[^/]+\.wav')
TARGET = {'p': .0635, 'mf': .08, 'f': .101}


def target(m):
    k = FIFTHS[m % 12]
    return 415 * 5**(k / 4) * 2**((m - 69 - 7 * k) // 12)


def portion(start, stop):
    raw = subprocess.check_output(['curl', '-fsSL', '--retry', '3', '--range', f'{start}-{stop}',
                                   '--max-filesize', str(stop-start+1), URL])
    if len(raw) != stop-start+1:
        raise ValueError('The source archive changed')
    return raw


def source(fetch):
    """The ZIP stores WAVs without compression. Leave other instruments and unlabelled audio behind."""
    index = SRC / 'directory.bin'
    if fetch and not index.exists():
        SRC.mkdir(parents=True, exist_ok=True)
        index.write_bytes(portion(DIRECTORY, SIZE-1))
    with ZipFile(index) as z:
        rows = [r for r in z.infolist() if PATH.fullmatch(r.filename) or r.filename == 'licenseandreadme.txt']
    groups = []
    for r in rows:
        path = SRC / r.filename
        if path.exists() or not fetch:
            continue
        start = r.header_offset + DIRECTORY
        if not groups or start-groups[-1][1] > 2400000 or start-groups[-1][0] > 18000000:
            groups.append([start, 0, []])
        groups[-1][1] = start + r.file_size + 512
        groups[-1][2].append((r, start))
    for start, stop, items in groups:
        raw = portion(start, stop)
        for r, offset in items:
            i = offset-start
            if raw[i:i+4] != b'PK\x03\x04' or r.compress_type != 0:
                raise ValueError('Missing uncompressed member')
            i += 30 + sum(struct.unpack_from('<HH', raw, i+26))
            data = raw[i:i+r.file_size]
            if crc32(data) != r.CRC:
                raise ValueError(r.filename)
            path = SRC / r.filename
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    for r in rows:
        if crc32((SRC/r.filename).read_bytes()) != r.CRC:
            raise ValueError('Source checksum mismatch ' + r.filename)
    names = sorted(r.filename for r in rows if PATH.fullmatch(r.filename))
    if len(names) != 298 or LICENSE not in (SRC / 'licenseandreadme.txt').read_text():
        raise ValueError('Unexpected library')
    return names


def read(name):
    with wave.open(str(SRC/name)) as w:
        if w.getparams()[:3] != (1, 2, RATE):
            raise ValueError('Unexpected sample format ' + name)
        return np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(float) / 32768


def rms(x):
    return float(np.sqrt(np.mean(x*x)))


def envelope(x):
    bins = x[:len(x)//HOP*HOP].reshape(-1, HOP)
    return np.sqrt(np.convolve((bins*bins).mean(axis=1), [.25, .5, .25], 'same'))


def segment(x):
    # Some files have two strokes separated by silence. Never loop through a new attack.
    env = envelope(x)
    level = np.percentile(env, 85)
    active = np.flatnonzero(env > .145 * level)
    runs = np.split(active, np.flatnonzero(np.diff(active) > 10)+1)
    i = max(range(len(runs)), key=lambda i: runs[i][-1]-runs[i][0])
    run = runs[i]
    start, end = int(run[0]), int(run[-1])+1
    # Split at the energy minimum *between strokes*, even if room tone is
    # still audible. Do not cross back into the preceding note on a late take.
    low, high = 0, len(env)
    if i:
        edge = int(runs[i-1][-1])
        low = edge + int(env[edge:start].argmin())
    if i+1 < len(runs):
        high = end + int(env[end:runs[i+1][0]].argmin()) + 1
    floor = .02 * level
    begin = start
    while begin > low and start-begin < 18 and env[begin-1] > floor:
        begin -= 1
    begin = max(low, begin-1)
    tail = end
    while tail < high and tail-end < 100 and env[tail] > .003*level:
        tail += 1
    tail = min(high, tail+3)
    signal = x[begin*HOP:tail*HOP].copy()
    return signal, begin, start-begin, end-begin


def pitch(x, expected):
    # Strong upper partials frequently outrank the bass fundamental. Estimate
    # their common root, taking the weighted median across the harmonic series.
    fft = 32768
    z = np.abs(np.fft.rfft(np.hanning(len(x))*x, fft))**2
    h = np.arange(1, 11)
    bins = expected*h*fft/RATE
    peaks = np.array([i+int(np.argmax(z[i:j])) for i, j in
                      zip(np.floor(.954*bins).astype(int), np.ceil(1.047*bins).astype(int))])
    a, b, c = np.log(z[peaks-1]+1e-16), np.log(z[peaks]+1e-16), np.log(z[peaks+1]+1e-16)
    roots = (peaks+.5*(a-c)/(a+c-2*b-1e-14))*RATE/(fft*h)
    w = z[peaks]**.7
    order = np.argsort(roots)
    hz = roots[order[np.searchsorted(np.cumsum(w[order]), .5*w.sum())]]
    return float(hz), float(z[peaks].sum()/max(1e-9, z.sum()))


def inspect(name):
    _, style, note, dynamic, *_ = Path(name).stem.split('-')
    nominal = 12*(int(note[-1])+1) + 'C D EF G A B'.index(note[0]) + note.count('#')
    if not 36 <= nominal <= 69:
        return
    expected = 440 * 2**((nominal-69)/12)
    x, offset, lo, hi = segment(read(name))
    if hi-lo < 100:
        return
    probes = [pitch(x[i*HOP:(i+35)*HOP], expected) for i in np.linspace(lo+9, hi-43, 9).astype(int)]
    f, power = np.array(probes).T
    hz = float(np.median(f))
    m = min(KEYS, key=lambda k: abs(np.log2(hz/target(k))))
    drift = np.percentile(abs(1200*np.log2(f/hz)), 80)
    env = envelope(x)[lo+12:hi-10]
    swings = np.percentile(env, 90)/max(np.percentile(env, 10), 1e-9)
    clipping = np.mean(abs(x) > .999)
    tag = style[3:].lower()
    course = {'suld': 6, 'sulg': 5, 'sulc': 4, 'sule': 3, 'sula': 2}.get(tag)
    if tag == 'open' and m in OPEN:
        course = OPEN.index(m)+1
    if course and m < OPEN[course-1]:
        course = None
    if drift > 35 or np.median(power) < .025 or clipping > 0:
        return
    cost = drift/20 + .23*max(0., swings-1.9) + .24*max(0., 2.4-(hi-lo)*.01)
    cost += .4*max(0., 1-np.median(power)/.1)
    return dict(name=name, m=m, dynamic=dynamic, hz=hz, course=course, cost=float(cost),
                drift=float(drift), seconds=(hi-lo)*.01, clipped=float(clipping), offset=offset)


def choose(pool, m, layer):
    # Preserve the recorded dynamic in the metadata. Allow a neighbouring root
    # when the instrument lacks a clean corresponding layer on the exact key.
    allowed = {'p': ['p', 'pp', 'mp', 'ppp'], 'mf': ['mf', 'mp'], 'f': ['f', 'ff']}[layer]
    def cost(a):
        return (a['cost'] + 1.45 * abs(12*np.log2(a['hz']/target(m)))
                + .38*allowed.index(a['dynamic']))
    return sorted((a for a in pool if a['dynamic'] in allowed
                   and abs(12*np.log2(a['hz']/target(m))) < 1.4), key=cost)


def match(x, src, stop, width, radius):
    """Find a phase-coherent overlap with comparable energy at both ends."""
    ref = x[stop-width:stop]
    room = x[src-width-radius:src+radius+1]
    def correlate(y, a):
        dot = np.correlate(y, a, 'valid')
        power = np.r_[0, np.cumsum(y*y)]
        amp = np.sqrt((power[len(a):]-power[:-len(a)])/(a@a+1e-20))
        score = dot/(amp*(a@a)+1e-20)
        return score, amp
    a, b = correlate(room[::4], ref[::4])
    idx = 4 * int(np.argmax(a - .15 * abs(np.log(b+1e-9))))
    i = max(0, idx-7)
    a, b = correlate(room[i:idx+width+8], ref)
    quality = a - .15 * abs(np.log(b+1e-9))
    k = int(np.argmax(quality))
    return src-radius+i+k, float(a[k]), float(quality[k])


def behavior(x, edge, hz, level):
    """Describe a single acoustic stroke before introducing a loop or fading its end."""
    env = envelope(x)
    def crossing(v):
        return int(np.flatnonzero(np.convolve((env > v*level).astype(int), [1, 1], 'valid') == 2)[0])
    attack = crossing(.2)
    # 120 ms windows. A short attack is allowed to be noisy before the tone
    # locks. Consecutive 20 ms advances must both find a coherent source.
    settled = None
    previous = False
    for i in range(attack, min(len(env)-12, max(100, attack+30)), 2):
        chunk = x[i*HOP:(i+12)*HOP]
        f, strength = pitch(chunk, hz)
        valid = abs(1200*np.log2(f/hz)) < 15 and strength >= .015 and rms(chunk) >= level*.3
        if previous and valid:
            settled = (i+4)/100  # center of the first coherent window
            break
        previous = valid
    tail = np.flatnonzero(env[edge:] >= level*.1)
    decay = int(tail[-1])+1 if len(tail) else 0
    centers, frequencies = [], []
    for i in np.linspace(max(attack+10, 15), edge-22, 11).astype(int):
        frame = x[i*HOP:(i+20)*HOP]
        f, _ = pitch(frame, hz)
        frequencies.append(1200*np.log2(f/hz))
        spectrum = abs(np.fft.rfft(frame*np.hanning(len(frame))))**2
        frequencies_hz = np.fft.rfftfreq(len(frame), 1/RATE)
        keep = (frequencies_hz > 30) & (frequencies_hz < 9000)
        centers.append(np.average(frequencies_hz[keep], weights=spectrum[keep]))
    spread = lambda seq: float(np.percentile(seq, 90) - np.percentile(seq, 10))
    return dict(attack=attack/100, settle=settled, decay=decay/100, decayMeasured=decay+edge < len(env)-1,
                bowCents=round(spread(frequencies), 2), brightnessHz=round(float(np.median(centers)), 2),
                brightnessSpreadHz=round(spread(centers), 2),
                attackDb=round(float(20*np.log10(rms(x[:4410])/level)), 2))


def prepare(row):
    x, offset, lo, hi = segment(read(row['name']))
    env = envelope(x)
    level = np.median(env[lo+12:hi-10])
    bow = np.flatnonzero(env[:hi] > .62*level)
    if not len(bow):
        return
    # Keep the end of the actual bow stroke. The second voice can join just
    # before its last fall in energy, leaving the recorded room intact.
    edge = max(lo+55, int(bow[-1])-5)
    end = min(len(x), (edge+120)*HOP)
    x = x[:end].copy()
    width = int(.105*RATE)
    radius = round(.75*RATE/row['hz'])
    pairs = []
    duration = edge-lo
    for start in np.linspace(.20, .48, 6):
        a = (lo+round(start*duration))*HOP
        if a-width-radius < lo*HOP:
            continue
        for finish in np.linspace(.66, .94, 8):
            b = (lo+round(finish*duration))*HOP
            if b-a < .48*RATE:
                continue
            u, corr, quality = match(x, a, b, width, radius)
            body = env[u//HOP:b//HOP]
            spread = np.std(np.log(body+1e-8))
            # Avoid a pulsing loop and short audible cycles.
            score = quality - .13*spread + .04*min(1.6, (b-u)/RATE)
            pairs.append((score, u, b, corr))
    if not pairs:
        return
    _, a, b, corr = max(pairs)
    if corr < .74:
        return
    original = x.copy()
    fade = .5 - .5*np.cos(np.linspace(0, np.pi, width))
    x[b-width:b] = x[b-width:b]*(1-fade) + x[a-width:a]*fade
    x[:88] *= np.linspace(0, 1, 88)
    x[-1323:] *= .5+.5*np.cos(np.linspace(0, np.pi, 1323))
    pcm = np.clip(np.rint(x*32768), -32768, 32767).astype('<i2')
    assert pcm[b-1] == pcm[a-1]
    windows = np.linspace(a, b-35*HOP, 7).astype(int)
    hz = float(np.median([pitch(x[i:i+35*HOP], row['hz'])[0] for i in windows]))
    if abs(1200*np.log2(hz/row['hz'])) > 25:
        return
    data = dict(source=row['name'], sourceDynamic=row['dynamic'], hz=round(hz, 5),
                loop=[round(a/RATE, 9), round(b/RATE, 9)], release=edge/100,
                seconds=round(len(x)/RATE, 8), match=round(corr, 5), trim=offset/100)
    if row['course']:
        data['recordedCourse'] = row['course']
        if '-ordopen-' in row['name']:
            data['open'] = True
        elif row['m'] > OPEN[row['course']-1]:
            data['open'] = False
    level = rms(x[a:b])
    data.update(behavior(original, edge, hz, level))
    return data, pcm, level


def write_flac(path, pcm):
    raw = pcm.tobytes()
    with tempfile.TemporaryDirectory(dir=BANK) as folder:
        staged = Path(folder) / path.name
        subprocess.run(['flac', '-s', '--verify', '--no-padding', '--force-raw-format',
                        '--endian=little', '--sign=signed', '--channels=1', '--bps=16',
                        '--sample-rate=44100', '--input-size='+str(len(raw)), '-o', str(staged), '-'],
                       input=raw, check=True)
        encoded = staged.read_bytes()
        if not path.exists() or path.read_bytes() != encoded:
            staged.replace(path)
    return sha256(encoded).hexdigest()


def build(fetch):
    pool = [r for name in source(fetch) if (r := inspect(name))]
    BANK.mkdir(parents=True, exist_ok=True)
    generated = {}
    notes = {}

    def make(row):
        name = row['name']
        if name not in generated:
            generated[name] = None
            take = prepare(row)
            if take:
                desc, pcm, level = take
                path = BANK / ('viol-' + Path(name).stem.removeprefix('BVdG-').replace('#', 's') + '.flac')
                desc.update(file=path.name, sha256=write_flac(path, pcm))
                generated[name] = desc, level
        return generated[name]

    for m in KEYS:
        choices = []
        def add(row, layer):
            if any(r['source'] == row['name'] for r in choices):
                return False
            item = make(row)
            if not item:
                return False
            desc, level = item
            entry = dict(desc, gain=round(TARGET[layer]/level, 7), layer=layer)
            course = row['course']
            if course and row['m'] == m and 0 <= m-OPEN[course-1] <= 7:
                entry.update(course=course, fret=m-OPEN[course-1])
            choices.append(entry)
            return True

        for layer in TARGET:
            if not any(add(row, layer) for row in choose(pool, m, layer)):
                raise ValueError(f'No viable {m} {layer}')
        # Keep alternative fingerings when a second physical string was sampled.
        candidates = sorted((a for a in pool if a['course'] and a['m'] == m
                             and 0 <= m-OPEN[a['course']-1] <= 7
                             and abs(1200*np.log2(a['hz']/target(m))) < 60),
                            key=lambda r: (r['dynamic'] not in ('mf', 'p', 'f'), r['cost']))
        for row in candidates:
            layer = {'mp':'mf', 'pp':'p', 'ppp':'p', 'ff':'f'}.get(row['dynamic'], row['dynamic'])
            if '-ordopen-' in row['name'] or not any(r.get('course') == row['course'] and
                                                      r['layer'] == layer for r in choices):
                add(row, layer)
        notes[str(m)] = choices
    data = dict(instrument='viol',
                credit='Kristina Wolfe, Orchidea viola da gamba 0.1. Bass tones trimmed, looped and converted to FLAC.',
                url='https://www.orch-idea.org/datasets/', archive=URL, license=LICENSE, notes=notes)
    validate(data)
    with tempfile.NamedTemporaryFile('w', dir=BANK, delete=False) as staged:
        staged.write(json.dumps(data, indent=2, ensure_ascii=False)+'\n')
    Path(staged.name).replace(BANK/'manifest.json')


@lru_cache(None)
def decode(name, digest):
    path = BANK / name
    assert sha256(path.read_bytes()).hexdigest() == digest
    raw = subprocess.check_output(['flac', '-d', '-s', '--stdout', '--force-raw-format',
                                   '--endian=little', '--sign=signed', str(path)])
    return np.frombuffer(raw, '<i2').astype(float)/32768


def validate(data):
    shifts, corr, lengths, releases, peaks, errors, attacks = [], [], [], [], [], [], []
    by_layer = Counter()
    for m in KEYS:
        choices = data['notes'][str(m)]
        assert [r['layer'] for r in choices[:3]] == list(TARGET)
        assert len({r['file'] for r in choices}) == len(choices)
        for r in choices:
            if 'course' in r:
                assert r['recordedCourse'] == r['course']
                assert OPEN[r['course']-1] + r['fret'] == m and 0 <= r['fret'] <= 7
            assert 0 <= r['attack'] < r['release']
            assert r['settle'] is None or r['attack'] <= r['settle'] < r['release']
            assert 0 <= r['decay'] <= r['seconds']-r['release']+.001
            x = decode(r['file'], r['sha256'])
            a, b = [round(t*RATE) for t in r['loop']]
            assert 0 < a < b < r['release']*RATE < len(x)
            assert x[b-1] == x[a-1] and x[0] == x[-1] == 0
            assert abs(rms(x[a:b])*r['gain'] - TARGET[r['layer']]) < 1e-6
            cents = 1200*np.log2(target(m)/r['hz'])
            if abs(cents) > 60:
                by_layer[r['layer']] += 1
            shifts.append(abs(cents))
            corr.append(r['match'])
            lengths.append((b-a)/RATE)
            releases.append(len(x)/RATE-r['release'])
            peaks.append(np.max(abs(x))*r['gain'])
            attacks.append(20*np.log10(rms(x[:4410])*r['gain']/TARGET[r['layer']]))
            # Independent period estimate from autocorrelation over the whole loop.
            # A second repeat includes the real end-to-start join.
            y = np.tile(x[a:b], 2)
            lag = RATE/r['hz']
            q = np.arange(int(.98*lag), int(1.02*lag)+2)
            ref = y[:b-a]
            z = np.correlate(y[q[0]:q[-1]+len(ref)], ref, 'valid')
            i = int(np.argmax(z))
            if i in (0, len(z)-1):
                raise ValueError('Unstable period ' + r['file'])
            l, c, u = z[i-1:i+2]
            period = q[i]+.5*(l-u)/(l+u-2*c)
            errors.append(abs(1200*np.log2(lag/period)))
    for name, values in [('correction cents', shifts), ('overlap', corr), ('loop seconds', lengths),
                         ('release seconds', releases), ('gain-adjusted peak', peaks),
                         ('first 100 ms dB vs body', attacks), ('period discrepancy cents', errors)]:
        print(name, np.round(np.percentile(values, [0, 5, 50, 95, 100]), 4), flush=True)
    print('distinct FLACs', decode.cache_info().currsize, 'neighbouring roots', by_layer)
    assert max(shifts) < 145 and max(peaks) < .8 and max(errors) < 25


if __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('--fetch', action='store_true', help='Fetch missing isolated source tones')
    args.add_argument('--check', action='store_true', help='Verify on-disk bank only')
    options = args.parse_args()
    if options.check:
        validate(json.loads((BANK/'manifest.json').read_text()))
    else:
        build(options.fetch)
