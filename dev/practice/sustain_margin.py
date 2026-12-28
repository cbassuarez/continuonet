"""Read-only acoustic audit of the local viol bank. No preview or model imports.

Report time in source seconds unless labelled played. The acoustic filters are
exploratory. They do not certify inaudibility or authorize a longer bow.
"""
from collections import defaultdict
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import sys
from zipfile import ZipFile
from zlib import crc32

for thread_var in ('OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS',
                   'OMP_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[thread_var] = '1'

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'pretrain/instrument_practice'))
import viol_bank as bank

FS = bank.RATE
W = int(.105*FS)
OUT = bank.ROOT / 'sustain/margin'


def hz(key, course):
    if not course:
        return bank.target(key)
    base = bank.OPEN[course-1]
    fret = key-base
    assert 0 <= fret <= 7
    return bank.target(base) * 2**(sum(math.log2(bank.target(t+fret)/bank.target(t))
                                      for t in bank.OPEN)/6)


def features(chunk, pitch):
    fundamental, strength = bank.pitch(chunk, pitch)
    power = abs(np.fft.rfft(chunk * np.hanning(len(chunk))))**2
    freq = np.fft.rfftfreq(len(chunk), 1/FS)
    keep = (freq > 30) & (freq < 9000)
    return (bank.rms(chunk), 1200*math.log2(fundamental/pitch), strength,
            float(np.average(freq[keep], weights=power[keep])))


def margin(x, r, anchor, side, limit, level):
    """Check consecutive 120 ms windows walking outward in 20 ms steps.

    Each test adds 20 ms of material and includes 100 ms already played.
    Stop at the first bad window or the protected release / onset boundary.
    """
    reach = 0
    for d in range(2*bank.HOP, limit+1, 2*bank.HOP):
        p = anchor+side*d
        end = p if side > 0 else p+12*bank.HOP
        rms, cents, strength, center = features(x[end-12*bank.HOP:end], r['hz'])
        if abs(cents) > 15 or strength < .015 or abs(20*math.log10(rms/level)) > 3:
            break
        if abs(math.log2(center/r['brightnessHz'])) > math.log2(1.3):
            break
        reach = d
    return reach/FS


def splice(x, r, fixed, moving, side, limit, min_match=.90):
    """Keep one endpoint and find the longest admissible 105 ms join.

    The moving point is displaced outward. Search every 25 ms to within
    0.75 period. A candidate must remain inside its protected region.
    """
    radius = round(.75*FS/r['hz'])
    base = x[fixed-W:fixed]
    rms, cents, strength, center = features(base, r['hz'])
    if strength < .015 or abs(cents) > 15:
        return None
    for d in range(limit, round(.1*FS)-1, -round(.025*FS)):
        q, rho, _ = bank.match(x, moving+side*d, fixed, W, radius)
        delta = (q-moving)*side
        if not .1*FS <= delta <= limit or rho < min_match:
            continue
        power, other, confidence, color = features(x[q-W:q], r['hz'])
        db = 20*math.log10(power/rms)
        if (abs(db) <= 2 and abs(other-cents) <= 15 and abs(other) <= 15 and
                confidence >= .015 and abs(math.log2(color/center)) <= math.log2(1.25)):
            return dict(extension=delta/FS, frame=q, rho=rho, db=db,
                        cents=other-cents, centroidRatio=color/center)
    return None


def take(kind, r, keys, archive):
    name = r['source']
    assert crc32((bank.SRC/name).read_bytes()) == archive.getinfo(name).CRC
    raw = bank.read(name)
    x, trim, lo, hi = bank.segment(raw)
    assert trim/100 == r['trim']
    env = bank.envelope(x)
    edge = max(lo+55, int(np.flatnonzero(env[:hi] > .62*np.median(env[lo+12:hi-10]))[-1])-5)
    assert r['release'] == edge/100
    edge *= bank.HOP
    x = x[:edge+120*bank.HOP]
    path = bank.ROOT / 'banks' / kind / r['file']
    pcm = bank.decode(path, r['sha256'])
    assert len(x) == len(pcm) == round(r['seconds']*FS)
    a, b = (round(t*FS) for t in r['loop'])
    assert np.array_equal(x[88:b-W], pcm[88:b-W])
    assert np.array_equal(x[b:-1323], pcm[b:-1323])
    assert pcm[b-1] == x[a-1]
    fade = .5-.5*np.cos(np.linspace(0, np.pi, W))
    mix = np.rint(32768*(x[b-W:b]*(1-fade) + x[a-W:a]*fade))/32768
    assert np.array_equal(mix, pcm[b-W:b])
    bank.decode.cache_clear()
    level = bank.rms(pcm[a:b])
    rate = max(hz(key, r.get('course'))/r['hz'] for key in keys)
    onset = max(0, r['attack']-.026*rate)
    protected = edge-math.ceil(.055*FS*rate)-math.ceil(.65*FS/r['hz'])
    settle = round(r['settle']*FS)
    derivative = np.diff(x[b-2*bank.HOP:b+2*bank.HOP])
    straight = abs(float(pcm[b]-pcm[b-1]))
    rms_delta = bank.rms(derivative)
    pre = margin(x, r, a, -1, a-settle, level)
    post = margin(x, r, b, 1, protected-b, level)
    earlier = splice(x, r, b, a, -1, a-settle-W)
    later = splice(x, r, a, b, 1, protected-b)
    # Test joining only through contiguous body within .03 of original
    # correlation. Moving the head also needs 105 ms before the new start.
    floor = max(.90, r['match']-.03)
    safe_left = splice(x, r, b, a, -1, round(pre*FS)-W, floor)
    safe_right = splice(x, r, a, b, 1, round(post*FS), floor)
    return dict(kind=kind, file=r['file'], keys=keys, course=r.get('course'), layer=r['layer'],
                source=name, sha256=r['sha256'], trim=trim/100,
                discardedEnd=(len(raw)-trim*bank.HOP-len(x))/FS,
                a=a/FS, b=b/FS, length=(b-a)/FS, left=(a-settle)/FS, right=(edge-b)/FS,
                release=edge/FS, decayTail=(len(x)-edge)/FS, attackToRelease=r['release']-r['attack'],
                protectedRight=(protected-b)/FS, contiguousLeft=pre, contiguousRight=post,
                existingMatch=r['match'], straightJumpRms=straight/rms_delta,
                straightJumpAbovePeak=straight > float(np.max(abs(derivative))),
                straightJumpBodyRatio=straight/level, rate=rate,
                playedFresh=(b/FS-onset)/rate, playedFreshProtected=(protected/FS-onset)/rate,
                playedSlur=(b-a)/FS/rate, playedSlurProtected=(protected-a)/FS/rate,
                leftJoin=earlier, rightJoin=later, earlier=earlier['extension'] if earlier else 0.,
                later=later['extension'] if later else 0.,
                strictLeft=safe_left['extension'] if safe_left else 0.,
                strictRight=safe_right['extension'] if safe_right else 0.)


def report(rows):
    def q(k):
        return np.quantile([r[k] for r in rows], [0,.1,.5,.9,1]).round(4).tolist()
    fields = ('trim discardedEnd length left right release decayTail attackToRelease protectedRight '
              'contiguousLeft contiguousRight existingMatch straightJumpRms straightJumpBodyRatio '
              'rate playedFresh playedFreshProtected playedSlur playedSlurProtected earlier later '
              'strictLeft strictRight')
    stats = {k: q(k) for k in fields.split()}
    stats.update(n=len(rows), jumpedAbovePeak=sum(r['straightJumpAbovePeak'] for r in rows),
                 jumped3x=sum(r['straightJumpRms'] > 3 for r in rows))
    for field in ('earlier', 'later', 'contiguousLeft', 'contiguousRight', 'strictLeft', 'strictRight'):
        stats[field+'Counts'] = {str(t): sum(r[field] >= t for r in rows) for t in (.1,.25,.5,1)}
    for field in ('playedFresh', 'playedSlur'):
        stats[field+'Counts'] = {str(t): sum(r[field] <= t < r[field+'Protected'] for r in rows)
                                  for t in (1.5,2,2.5,3,3.5,4)}
    # No change to the loop or file. Slurred entry would need moving
    # earlier and rechecking against the preceding note's actual sound.
    stats['earlierSlurEntryCounts'] = {
        str(t): sum(r['playedSlur'] <= t < r['playedSlur']+r['contiguousLeft']/r['rate'] for r in rows)
        for t in (1.5,2,2.5,3,3.5,4)}
    return stats


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    rows, manifests = [], {}
    for kind in ('viol', 'tasto'):
        manifest = (bank.ROOT / 'banks' / kind / 'manifest.json').read_bytes()
        manifests[kind] = sha256(manifest).hexdigest()
        groups = defaultdict(list)
        for key, choices in json.loads(manifest)['notes'].items():
            for r in choices:
                if kind == 'viol' or r.get('course'):
                    groups[r['file']].append((int(key), r))
        with ZipFile(bank.SRC/'directory.bin') as z:
            for entries in groups.values():
                keys, records = zip(*entries)
                assert all(r['source'] == records[0]['source'] and
                           r['sha256'] == records[0]['sha256'] for r in records)
                rows.append(take(kind, records[0], keys, z))
    assert len(rows) == len({r['source'] for r in rows})
    summary = dict(manifests=manifests, quantiles=[0,.1,.5,.9,1],
                   rate='highest manifest key rate per take, tied fret for marked courses, keyboard otherwise',
                   counts='played counts are controls crossing b but short of protected release',
                   **{k: report([r for r in rows if r['kind'] == k]) for k in manifests},
                   all=report(rows))
    for name, obj in (('rows', rows), ('summary', summary)):
        (OUT/(name+'.json')).write_text(json.dumps(obj, indent=2, allow_nan=False)+'\n')
    print(OUT, len(rows), 'verified WAV/FLAC pairs')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    main()
