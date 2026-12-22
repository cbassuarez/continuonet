"""Timing anchor from ACoRD. Only MIDI contacts near the aligned written bass."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from statistics import median
from zipfile import ZipFile
import argparse
import csv
import json
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'player'))
import align

DIGEST = '4cb6efca4bb28b596aa97934e41084909b1fd7bb43e2caa0c11f1e9e04dbfe8c'


def inputs(path):
    if sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError('Unexpected ACoRD archive')
    scores, takes, manual = {}, {}, {}
    with ZipFile(path) as z:
        for f in sorted(z.namelist()):
            if not f.startswith('ACoRD'):
                continue
            if f.endswith('.musicxml'):
                work = int(Path(f).stem)
                if work <= 3:
                    scores[work] = align.load_score(z.read(f))
            elif '/Performances/' in f and f.endswith('.mid'):
                player, w, _, take = Path(f).stem.split('_')
                if int(w) <= 3:
                    takes[int(w), player, int(take)] = align.load_midi(z.read(f))
            elif '/Manual_bass_alignments/' in f and f.endswith('.csv'):
                player, w, take = Path(f).parent.name.split('_')
                if int(w) <= 3:
                    rows = csv.DictReader(z.read(f).decode().splitlines())
                    manual[int(w), player, int(take)] = {
                        int(r['partid'][1:]): int(r['ppartid'][1:]) for r in rows if r['matchtype']=='0'}
    assert len(takes) == 105
    for k, ns in takes.items():
        score = scores[k[0]]
        indices = manual[k] if k in manual else dict(align.find_bass(score, ns))
        yield k, ns, score, indices, k in manual


def collect(path, counts):
    for (work, player, take), ns, score, indices, manual in inputs(path):
        for i, j in zip(score, list(score)[1:]):
            if i not in indices or j not in indices:
                continue
            k, end = indices[i], indices[j]
            base, on, length = ns[k]
            assert base == score[i][0]
            stop = ns[end][1]
            if base > 57 or stop-on < .30:
                continue
            counts['anchors'] += 1
            if any(p < base and t <= on and t+d > on+.015 for p, t, d in ns[:k]):
                continue
            low = [(p, t, d) for p, t, d in ns[k:end] if p <= base+2 and t < stop-.04]
            if len(low) < 3 or low[2][0] != base or abs(low[1][0]-base) not in (1,2):
                continue
            counts['returns'] += 1
            (_, u, d), (_, v, sustain) = low[1:3]
            if not (.04 <= u-on <= .24 and .04 <= v-u <= .21 and
                    .125 <= v-on <= .38 and sustain >= .085 and
                    -.04 <= u-on-length <= .08 and -.04 <= v-u-d <= .08):
                continue
            yield dict(work=work, take=take, player=player, event=i, manual=manual,
                       bass=base, interval=low[1][0]-base,
                       timing=[round(x*1000, 3) for x in (u-on, v-u, u-on-length, v-u-d)])


def estimate(rows):
    # Repeated takes of a written position count once per performer.
    groups = defaultdict(list)
    for r in rows:
        groups[r['player'], r['work'], r['event']].append(r['timing'])
    def middle(xs):
        return [round(median(x), 3) for x in zip(*xs)]
    return dict(contacts=len(rows), groups=len(groups), manual=sum(r['manual'] for r in rows),
                players=len({r['player'] for r in rows}), works=sorted({r['work'] for r in rows}),
                timing_ms=middle([middle(v) for v in groups.values()]))


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('--archive', type=Path, default=ROOT/'local/work/acord.zip')
    cli.add_argument('--out', type=Path, required=True)
    cli.add_argument('--evidence', type=Path)
    args = cli.parse_args()
    counts = Counter()
    rows = list(collect(args.archive, counts))
    if args.evidence:
        args.evidence.write_text(json.dumps(rows, indent=2)+'\n')
    fit = dict(source_sha256=DIGEST, counts=counts,
               order=['initial IOI', 'return IOI', 'initial release gap', 'return release gap'],
               all=estimate(rows), lower=estimate([r for r in rows if r['interval']<0]),
               upper=estimate([r for r in rows if r['interval']>0]),
               leave_player_out=[estimate([r for r in rows if r['player'] != p])
                                 for p in sorted({r['player'] for r in rows})])
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out/'returns.json').write_text(json.dumps(fit, indent=2)+'\n')
    print(fit)


if __name__ == '__main__':
    main()
