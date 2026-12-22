"""Rescan the local harpsichord collection for neighboring-key patterns.

Run from the checkout with the V14, V15 and V20 training data linked at
local/work. No network or writes to the training archive. All times are
seconds on a 5 ms onset grid. A pattern is not a named or verified ornament.
"""
from bisect import bisect_left, bisect_right
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
from statistics import median
import sys

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / 'local/work'
OUT = ROOT / 'local/micro-data'
CACHE = OUT / 'scan-cache'
DETECTOR = ROOT / 'player/sound14.py'


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def store(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(',', ':')) + '\n')


def peaks(events):
    """Require energy in both harmonic bands and local prominence as in V14."""
    ts = [e[0] for e in events]
    for t, p, w, b in events:
        if w >= .53 and b >= .05:
            nearby = events[bisect_left(ts, t-.024):bisect_right(ts, t+.024)]
            if w >= .77 * max(x[2] for x in nearby):
                yield (t, p, w, b)


def regenerate(item):
    """Cache only dominant peaks, with the V15 spoken-credit cut intact."""
    track, src = item
    mp3 = WORK / 'sources15' / (track + '.mp3')
    path = CACHE / (track + '.json')
    assert digest(mp3) == src['sha256'], track
    signature = dict(sha256=src['sha256'], detector=digest(DETECTOR), seconds=src['scan_seconds'],
                     filter='V14 .53 .05 .77 24ms, tail cut 35s')
    if path.exists() and load(path)['signature'] == signature:
        return
    sys.path.insert(0, str(DETECTOR.parent))
    import sound14
    x = sound14.audio(mp3)[:-35*sound14.RATE]
    assert abs(len(x)/sound14.RATE - signature['seconds']) < .0001, track
    events = sound14.taps(x)[0] if signature['seconds'] > 6 else []
    store(path, dict(signature=signature, events=list(peaks(events))))


def prepare():
    CACHE.mkdir(exist_ok=True, parents=True)
    os.environ['VECLIB_MAXIMUM_THREADS'] = '1'
    items = [(k, v) for k, v in load(WORK/'timing20/timing.json')['sources'].items() if v['group'] == 'magna']
    with ProcessPoolExecutor(max_workers=3) as pool:
        for i, _ in enumerate(pool.map(regenerate, items), 1):
            if i % 50 == 0 or i == len(items):
                print('Scanned', i, 'of', len(items), flush=True)


def sources():
    records = load(WORK/'timing20/timing.json')['sources']
    records.update(load(WORK/'timing20/external.json')['sources'])
    # The other two marked V14 checks are external throughout, including
    # the second reading of Couperin's fifth prelude. No organ or synth.
    french = (ROOT/'player/corpus14/french/README.md').read_text()
    for file, player, work, license in [
        ('cueva-lcouperin-12.mp3', 'María Cueva Méndez', 'Louis Couperin, Prélude non mesuré No. 12 in F', 'CC BY-SA 4.0'),
        ('schroeter-fcouperin-5.ogg', 'Robert Schröter', 'François Couperin, Cinquième Prélude', 'CC BY-SA 3.0'),
    ]:
        track = Path(file).stem
        path = WORK/'v14/corpus14/peaks'/(track+'.json')
        raw = load(path)
        assert raw['sha256'] + '  ' + file in french
        url = next(line.split("'")[1] for line in french.splitlines() if line.endswith('-o ' + file))
        records[track] = dict(player=player, work=work, license=license, download=url,
                              credits='player/corpus14/french/README.md', instrument='harpsichord',
                              split='external', sha256=raw['sha256'], scan_seconds=raw['seconds'],
                              scan_sha256=digest(path), scan=str(path.relative_to(WORK)))
    assert len(records) == len({s['sha256'] for s in records.values()}) == 697
    for source in records.values():
        source.setdefault('group', 'v14')
        assert source['instrument'] == 'harpsichord'
        assert source['license']
    return records


def read_peaks(track, source):
    path = WORK / source['scan']
    assert digest(path) == source['scan_sha256']
    raw = load(path)
    assert raw['sha256'] == source['sha256'] and raw['seconds'] == source['scan_seconds']
    if source['group'] == 'magna':
        path = CACHE / (track+'.json')
        source['regenerated_sha256'] = digest(path)
        source['local_audio'] = 'sources15/' + track + '.mp3'
        return load(path)['events']
    if source['group'] == 'v14':
        directory = WORK/'v14/corpus14'/('supplement' if track=='stith-lebegue-1-d' else 'french')
    else:
        directory = WORK/'v15/corpus15'/source['group']
    audio = directory / raw['source']
    assert digest(audio) == source['sha256'], track
    source['local_audio'] = str(audio.relative_to(WORK))
    return list(peaks(raw['events']))


def dominant(events):
    """One local pitch peak per chord cluster, retaining separate registers."""
    ts = [e[0] for e in events]
    for i, (t, p, w, b) in enumerate(events):
        nearby = range(bisect_left(ts, t-.032), bisect_right(ts, t+.032))
        if all(abs(events[j][1]-p)>3 or (w, -i)>=(events[j][2], -j) for j in nearby):
            yield (t, p, w, b)


def contours(events, start):
    """Return, alternation, or one change across a pivot key.

    Other registers are allowed to move. An intervening nearby tone,
    including a missed return or second ambiguous pivot, ends a chain.
    Gaps can fluctuate freely inside absolute bounds.
    """
    first = events[start]
    if first[1] < 51:
        return
    seq = [first]
    gaps = []
    pivot = None
    double = False
    for i in range(start + 1, len(events)):
        t, p, w, b = events[i]
        gap = round(t-seq[-1][0], 5)
        if gap > (.55 if len(seq)==1 else .34):
            return
        prev = seq[-1][1]
        if abs(p-prev)>3:
            continue
        if p<51 or gap<.05:
            return
        if pivot and len(seq)==pivot+1 and p==prev:
            # A repeated new neighbor before settling into the second pair
            # remains exploratory, as it could hide a missing pivot attack.
            double = True
        elif abs(p-prev) not in (1, 2):
            return
        elif len(seq)>=2 and p != seq[-2][1]:
            if double and len(seq)==pivot+2:
                if p != seq[pivot-1][1]:
                    return
            elif pivot or len(seq)<3 or (p-prev)*(seq[-2][1]-prev)>=0:
                return
            else:
                pivot = len(seq)
        seq.append(events[i])
        gaps.append(gap)
        if len(seq)<3 or median(gaps)>.185:
            continue
        if pivot:
            if len(seq)<pivot+2+int(double):
                continue
            kind = 'turn' if pivot==3 and len(seq)==5 else 'switch'
        else:
            kind = 'return' if len(seq)==3 else 'alternation'
        if kind == 'return' and max(gaps)>.24:
            continue
        weights = [e[2] for e in seq]
        quality = median(weights)
        if quality<.68:
            continue
        # Cut ambiguous three-attack figures and double pivots out of
        # fitting. For four attacks retain the prior V15 evidence floor.
        core = not double and len(seq)>=4 and (len(seq)>4 or (quality>=.825 and min(weights)>=.67))
        yield dict(keys=[e[1] for e in seq], onset=first[0], gaps=gaps.copy(),
                   kind=kind, tier='core' if core else 'exploratory',
                   up=seq[1][1]>first[1], confidence=round(quality, 4),
                   balance=round(median(e[3] for e in seq), 4),
                   minimum_strength=min(weights), pivot=pivot, doubled=double)


def detect(raw):
    events = list(dominant(raw))
    choices = [r for i in range(len(events)) for r in contours(events, i)]
    # Prefer an unbroken chain to the collection of overlapping snippets
    # it contains. Exclude simultaneous rival lines in the same span.
    spans = []
    choices.sort(key=lambda r: (len(r['keys']), r['confidence']), reverse=True)
    for r in choices:
        a = r['onset']
        z = round(a+sum(r['gaps']), 5)
        if all(z+.024 < left or right+.024 < a for left, right in spans):
            spans.append((a, z))
            yield r


def check():
    def fixture(pitches, gaps=None):
        seq = []
        t = .0025
        for p, g in zip(pitches, (gaps or [.09]*(len(pitches)-1)) + [0]):
            seq.append((t, p, .9, .2))
            t += g
        return list(detect(seq))

    assert not fixture([60, 62, 64, 65, 67])
    assert not fixture([60, 62, 60], [.02, .15])
    assert not fixture([60, 62, 60], [.7, .08])
    assert fixture([60, 62, 60])[0]['tier']=='exploratory'
    assert fixture([60, 62, 60, 59, 60])[0]['kind']=='turn'
    for pitches, kind in [
        ([60, 62]*6, 'alternation'),
        ([60, 62]*6+[60, 59, 60, 59, 60], 'switch'),
        ([60, 62]*6+[60, 59, 59, 60, 59, 60], 'switch'),
    ]:
        gaps = [.43, .065, .305, .085, .22, .125] + [.07]*(len(pitches)-7)
        rows = fixture(pitches, gaps)
        assert len(rows)==1 and rows[0]['kind']==kind
        assert rows[0]['keys']==pitches and rows[0]['gaps']==gaps
        assert rows[0]['doubled']==(pitches[-5]==pitches[-4])


def summarize(rows):
    return dict(gestures=len(rows), attacks=sum(len(r['keys']) for r in rows),
                players=len({r['player'] for r in rows}), tracks=len({r['track'] for r in rows}),
                kinds=Counter(r['kind'] for r in rows), lengths=Counter(len(r['keys']) for r in rows))


def transient_check(records, rows):
    """Second measurement, not a label. One longest training row per player
    and two repeated figures chosen after inspecting the training examples.
    Compare transient coincidence to the same grid displaced by 30 ms.
    """
    import subprocess
    import numpy as np

    core = [r for r in rows if r['split']=='train' and r['tier']=='core']
    chosen = [max((r for r in core if r['player']==p), key=lambda r:len(r['keys']))
              for p in sorted({r['player'] for r in core})]
    chosen += [r for r in core if r['track']=='stith-fcouperin-ordre1'
               and r['onset'] in (1068.8325, 1091.7025) and r not in chosen]
    output = []
    for r in chosen:
        path = WORK/records[r['track']]['local_audio']
        start = max(0, r['onset']-.5)
        buf = subprocess.check_output(['ffmpeg', '-loglevel', 'error', '-ss', str(start),
              '-t', str(sum(r['gaps'])+1), '-i', str(path), '-ar', '32000', '-ac', '1', '-f', 'f32le', '-'])
        # Broadband 1.5-11.5 kHz spectral rises over 5 ms, with 20 ms
        # windows, 1 ms hop, no pitch or harmonic template.
        x = np.frombuffer(buf, dtype='<f4')
        frames = np.lib.stride_tricks.sliding_window_view(x, 640)[::32]
        spectrum = np.abs(np.fft.rfft(frames*np.hanning(640), axis=1))[:,30:230]**.6
        rise = np.linalg.norm(np.maximum(spectrum[5:]-spectrum[:-5], 0), axis=1)
        mx = np.lib.stride_tricks.sliding_window_view(np.pad(rise, 18), 37).max(axis=1)
        times = np.flatnonzero((rise==mx)&(rise>2*np.median(rise)))+12.5
        on = 1000*(r['onset']-start + np.r_[0, np.cumsum(r['gaps'])])
        def hits(shift):
            return [int(i) for i,t in enumerate(on) if np.any(np.abs(times-t-shift)<=18)]
        output.append(dict(track=r['track'], onset=r['onset'], attacks=len(on),
                           confirmed_transients=hits(0), shifted_transients=hits(30)))
    store(OUT/'scan-transients.json', output)


def build():
    check()
    prepare()
    records = sources()
    seen = {}
    rows = []
    splits = ('train', 'dev', 'test', 'external')
    for k, s in sorted(records.items(), key=lambda kv:(splits.index(kv[1]['split']), kv[0])):
        raw = read_peaks(k, s)
        last = -1
        part = sorted(detect(raw), key=lambda r:r['onset'])
        for r in part:
            assert last+.024 < r['onset']
            last = round(r['onset'] + sum(r['gaps']), 5)
            assert last <= s['scan_seconds']
            assert len(r['gaps'])+1 == len(r['keys'])
            assert all(abs(g*200-round(g*200)) < 1.e-5 for g in r['gaps'])
            r.update(player=s['player'], track=k, work=s['work'], split=s['split'], origin='peaks')
            # Keep quantized duplicates visible but outside training/evaluation.
            signature = tuple(r['keys']), tuple(r['gaps'])
            if r['tier']=='core':
                if signature in seen:
                    r.update(tier='exploratory', matches=seen[signature])
                else:
                    seen[signature] = (k, r['onset'])
        s.update(candidate_count=len(part), core_count=sum(r['tier']=='core' for r in part))
        rows.extend(part)

    path = OUT/'scan.jsonl'
    with path.open('w') as f:
        for row in rows:
            print(json.dumps(row, ensure_ascii=False, allow_nan=False, separators=(',', ':')), file=f)
    store(OUT/'scan-sources.json', records)
    audit = dict(sha256=digest(path), detector=digest(DETECTOR), extractor=digest(Path(__file__)),
                 sources_sha256=digest(OUT/'scan-sources.json'),
                 repeated_core_signatures=sum('matches' in r for r in rows),
                 fields='5 ms grid, seconds. Keys relative to A440. Pivot indexes first changed neighbor from zero. Strength and balance describe spectral evidence, not probability.',
                 excluded='V15 excluded IMSLP directory, organ, synthetic, Magnatune final 35 s and <=6 s remaining, ambiguous overlaps. Earlier scan fields in source ledger refer to the original V20 selection.',
                 tracks=len(records), zero_tracks=sum(not s['candidate_count'] for s in records.values()),
                 seconds=sum(s['scan_seconds'] for s in records.values()), all=summarize(rows))
    for split in splits:
        part = [r for r in rows if r['split']==split]
        audit[split] = {tier:summarize([r for r in part if r['tier']==tier]) for tier in ('core','exploratory')}
    (OUT/'scan-audit.json').write_text(json.dumps(audit, indent=2, ensure_ascii=False)+'\n')
    print(json.dumps(audit))
    transient_check(records, rows)


if __name__=='__main__':
    build()
