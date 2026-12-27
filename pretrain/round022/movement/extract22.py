"""Convert ACoRD performed upper contacts into R022 decision rows. Never write performer MIDI."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import argparse
import json
import sys
import numpy as np
import movement22 as m

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / 'local/round022/movement'
ARCHIVE = ROOT / 'local/work/acord.zip'
EXPECTED = '4cb6efca4bb28b596aa97934e41084909b1fd7bb43e2caa0c11f1e9e04dbfe8c'
SPLIT = {'train': (1, 2, 3), 'dev': (4,), 'test': (5,)}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def inputs(source):
    if digest(source) != EXPECTED:
        raise ValueError('Use the credited original ACoRD ZIP archive.')
    sys.path.insert(0, str(ROOT / 'player'))
    import align, corpus
    scores = {w: corpus.prepare(rows, corpus.SIG[w]) for w, rows in corpus.scores(source).items()}
    events, takes, bass, _ = align.readzip(source)
    return scores, events, takes, bass, align.find_bass


def observations(data, split):
    scores, events, takes, bass, find_bass = data
    assert len(takes) == 175 and len(bass) == 35
    for key, raw in sorted(takes.items()):
        w, player, take = key
        if w not in SPLIT[split]:
            continue
        links = bass[key] if key in bass else find_bass(events[w], raw)
        linked = defaultdict(list)
        for idx, j in links:
            linked[idx].append(j)
        notes = [(pitch, round(a * 1e6), round((a+d) * 1e6)) for pitch, a, d in raw]
        counts = Counter((pitch, on) for pitch, on, off in notes if off > on)
        anchors, score = [], []
        for s in scores[w]:
            idx = s['id']
            assert s['b'] == events[w][idx][0]
            score.append(dict(b=s['b'], d=s['d'], accent=s['accent'],
                              pcs=s['parts'][0]['tones'], connected=s['do'] is not None))
            at = None
            if len(linked[idx]) == 1:
                pitch, a, b = notes[linked[idx][0]]
                if pitch == s['b'] and counts[pitch, a] == 1 and b > a:
                    at = a
            anchors.append(at)
        matched = {j for _, j in links}
        contacts = [n for j, n in enumerate(notes) if j not in matched and n[2] > n[1]]
        rows = list(m.sequence(score, anchors, contacts))
        yield key, rows, 'annotated' if key in bass else 'estimated'


def extract(data, split, out=OUT):
    sequences = list(observations(data, split))
    n, t = len(sequences), max(len(rows) for _, rows, _ in sequences)
    x = np.zeros((n, t, len(m.FEATURES['long'])), dtype=float)
    old = np.zeros((n, t, len(m.FEEDBACK)), dtype=float)
    y = np.full((n, t), -1, dtype=np.int8)
    accents = np.zeros_like(y, dtype=bool)
    player_ids, works, take_ids = [], [], []
    totals, outcomes, exclusions, joins = Counter(), Counter(), Counter(), Counter()
    per_player = defaultdict(Counter)
    per_work = defaultdict(Counter)
    for b, ((work, player, take), rows, kind) in enumerate(sequences):
        works.append(work)
        player_ids.append(player)
        take_ids.append(take)
        totals[kind + '_takes'] += 1
        for i, obs, historical, actual, why in rows:
            old[b,i-1] = historical
            totals['joins'] += 1
            if actual is None:
                exclusions[why] += 1
                continue
            x[b,i-1] = obs
            choice = actual['choice']
            y[b,i-1] = m.CLASSES.index(choice)
            accents[b,i-1] = actual['accent']
            if actual['accent']:
                joins[choice] += 1
            totals['used'] += 1
            outcomes[choice] += 1
            per_player[player][choice] += 1
            per_work[work][choice] += 1
    assert (y >= 0).any(axis=1).all()
    meta = dict(split=split, works=SPLIT[split], players=len(set(player_ids)), counts=totals,
                excluded=exclusions, outcomes=outcomes, accented=joins,
                by_player=per_player, by_work=per_work)
    out.mkdir(parents=True, exist_ok=True)
    arrays = dict(x=x, older=old, y=y, accent=accents, player=player_ids,
                  work=works, take=take_ids)
    np.savez_compressed(out / (split+'.npz'), **arrays)
    meta['archive_sha256'] = EXPECTED
    meta['sha256'] = digest(out / (split+'.npz'))
    meta['dependencies'] = {
        str(p.relative_to(ROOT)): digest(p)
        for p in [HERE/'movement22.py', HERE/'extract22.py', ROOT/'player/align.py',
                  ROOT/'player/legacy/score.py', ROOT/'player/corpus.py']}
    (out / (split+'.json')).write_text(json.dumps(meta, indent=2, sort_keys=True)+'\n')
    print(split, totals, outcomes, 'accent', joins, 'excluded', exclusions)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, default=ARCHIVE)
    parser.add_argument('split', nargs='+', choices=SPLIT)
    args = parser.parse_args()
    raw = inputs(args.archive)
    for name in args.split:
        extract(raw, name)
