"""Independent transfer to written Couperin signs. No weights learned here."""
from collections import Counter, defaultdict
from fractions import Fraction
import json
import sys
from zipfile import ZipFile

import numpy as np
from fit import DATA, HERE, LOCAL, OUT, ROOT, digest, save, score, summarize
from practice23 import features

sys.path.insert(0, str(ROOT / 'pretrain/microrhythm'))
from placement_score import EXCLUDE, bass_line, measures, read

SOURCE = DATA / 'score/rows.jsonl'
GROUPS = LOCAL / 'rhythm/micro-04/prior/audit.json'
HASH = '9ba3b0b051e939e5c7225137582ab90f05891cb0c59cb335f86cbfe26619aa8a'
NAMED = ('short_trill', 'mordent', 'turn', 'grace')


def positions(archive, name, voices):
    """One position per sounding fresh bottom with at least one fresh upper attack."""
    bars = measures(read(archive, name, 'measures'))
    ends = {m['seg']: m['end'] for m in bars.values()}
    notes = [n for n in read(archive, name, 'notes') if not n.get('gracenote')]
    ticks, at = bass_line(notes, max(int(n['staff']) for n in notes))
    grouped = defaultdict(list)
    for r in voices:
        if r['bass_attack'] and r['beat'] < r['meter_q']:
            grouped[r['segment'], Fraction(r['t_q'])].append(r)
    for (seg, t), rows in sorted(grouped.items()):
        r = rows[0]
        bass, attack, _ = at(t)
        assert attack and bass is not None and all(s['bass'] == bass for s in rows)
        # A held bass can continue through ties and changes above its pitch.
        # End at a new low attack, an exposed pitch, a rest or a segment boundary.
        end = ends[seg]
        motion = None
        for tick in ticks:
            if tick <= t:
                continue
            if tick >= end:
                break
            following, new, _ = at(tick)
            if following != bass or new:
                end = tick
                if following is not None:
                    motion = following - bass
                break
        assert end > t
        x = features(float(end - t), r['beat'], r['timesig'], r['fig_active'] or r['fig'], motion)
        labels = set(s['code'] for s in rows)
        if 'other' not in labels:
            yield x, labels.intersection(NAMED)


def main():
    audit = json.loads((SOURCE.parent / 'audit.json').read_text())
    assert digest(SOURCE) == audit['rows_sha256'] == HASH
    groups = json.loads(GROUPS.read_text())['groups']
    rows = defaultdict(list)
    for r in map(json.loads, SOURCE.open()):
        assert r['name'] != EXCLUDE
        rows[r['group'], r['name']].append(r)
    assert len(rows) == 99
    frozen = json.loads((HERE / 'study.json').read_text())
    weights = {k: np.array(v) for k, v in frozen['arms'].items()}
    result = defaultdict(dict)
    for collection, source in audit['archives'].items():
        path = LOCAL / 'work/v20/corpus20' / (collection + '.zip')
        assert digest(path) == source['sha256']
        with ZipFile(path) as archive:
            for (group, name), voices in rows.items():
                if (group == 'clavecin') != (collection == 'clavecin'):
                    continue
                spans = list(positions(archive, name, voices))
                x = np.array([s[0] for s in spans])
                y = np.array([bool(s[1]) for s in spans], dtype=bool)
                labels = Counter(label for _, signs in spans for label in signs)
                contribution = bool(y.any() and not y.all())
                details = score(x, y, weights, False) if contribution else {}
                result[groups[group]][name] = dict(group=group, positions=len(spans),
                                                   positive=int(y.sum()), signs=dict(sorted(labels.items())),
                                                   scores=details)
    stats = {}
    for split, works in result.items():
        bywork = {(w['group'], n, 1): w['scores'] for n, w in works.items() if w['scores']}
        selected = frozen['selected']
        stats[split] = dict(groups=sorted({w['group'] for w in works.values()}),
                            movements=len(works), ranked=len(bywork),
                            positions=sum(w['positions'] for w in works.values()),
                            positive=sum(w['positive'] for w in works.values()),
                            signs=dict(sum((Counter(w['signs']) for w in works.values()), Counter())),
                            wins=sum(int(t[selected][0] < t['lottery'][0]) for t in bywork.values()),
                            scores=summarize(bywork))
        print(split, len(works), len(bywork), stats[split]['positions'], stats[split]['positive'],
              stats[split]['scores'][selected])
    OUT.mkdir(exist_ok=True, parents=True)
    save(OUT / 'transfer.json', result)
    save(HERE / 'transfer.json', dict(selected=frozen['selected'], rows=HASH, archives=audit['archives'],
                                     groups=digest(GROUPS), extractor=digest(ROOT / 'pretrain/microrhythm/placement_score.py'),
                                     details=digest(OUT / 'transfer.json'), splits=stats))


if __name__ == '__main__':
    main()
