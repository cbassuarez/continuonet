"""Paired, descriptive counts of Couperin signs at annotated closes. No fitting."""
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
import csv
import io
import json
from pathlib import Path
from random import Random
import operator
import re
from statistics import mean, median
import unicodedata
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2] / 'local'
SCORE = ROOT / 'rhythm/micro-05/score'
CORPUS = ROOT / 'work/v20/corpus20'
OUT = ROOT / 'rhythm/micro-07/marks'
OUTCOMES = ['penult_only', 'arrival_only', 'both', 'neither']
DATASETS = ('concerts', 'clavecin')


def genre(title):
    simple = unicodedata.normalize('NFKD', title.lower()).encode('ascii', 'ignore').decode()
    names = ('sarabande allemande courante gavotte gavote gigue prelude chaconne siciliene '
             'sicilienne air menuet menuets muzette musete rigaudon forlane ouverture '
             'ritournele loure fuguete rondeau').split()
    for token in names:
        if re.search(r'\b' + token + r'\b', simple):
            return {'gavote': 'gavotte', 'siciliene': 'sicilienne', 'menuets': 'menuet',
                    'muzette': 'musette', 'musete': 'musette'}.get(token, token)
    return 'unspecified'


def site(r):
    return {k: r[k] for k in ('mc', 'mn', 't_q', 'beat', 'timesig', 'keys', 'voice', 'bass',
                              'chord_id', 'd', 'holds', 'code', 'arts', 'grace', 'after')}


def identify(rows, harmonies, title, dataset):
    results = []
    by_time = defaultdict(list)
    for r in rows:
        by_time[Fraction(r['t_q'])].append(r)
    seen = set()
    chords = [Fraction(h['quarterbeats_all_endings']) for h in harmonies if h['numeral']]
    for h in harmonies:
        if not h['cadence']:
            continue
        end = Fraction(h['quarterbeats_all_endings'])
        assert end not in seen
        seen.add(end)
        chord = next(hh for hh in reversed(harmonies) if hh['numeral'] and
                     Fraction(hh['quarterbeats_all_endings']) < end)
        start = Fraction(chord['quarterbeats_all_endings'])
        matches = by_time[end]
        record = dict(dataset=dataset, piece=rows[0]['name'], collection=rows[0]['group'],
                      title=title, genre=genre(title),
                      section='final' if end == max(chords) else 'internal',
                      cadence=h['cadence'], kind=h['cadence'].split('.')[0],
                      mc=int(h['mc']), t_q=str(end), harmony_q=str(start),
                      harmony=chord['label'], arrival_label=h['label'], voices=len(matches))
        results.append(record)
        if not matches:
            record['skip'] = 'no fresh arrival'
            continue
        arrival = min(matches, key=lambda x: x['voice'])
        record['arrival'] = site(arrival)
        before = [r for r in rows if r['segment'] == arrival['segment'] and
                  r['voice'] == arrival['voice'] and r['t'] < arrival['t']]
        if not before:
            record['skip'] = 'no preceding attack in segment'
            continue
        last = before[-1]
        if abs(last['t'] + max(last['holds']) - arrival['t']) > 1e-6:
            record['skip'] = 'gap or overlap at arrival'
            continue
        record['last'] = site(last)
        candidates = [i for i, r in enumerate(before) if Fraction(r['t_q']) <= start and
                      float(start) < r['t'] + max(r['holds']) - 1e-6]
        if len(candidates) != 1:
            record['skip'] = 'missing or ambiguous harmonic host'
            continue
        host = before[candidates[0]]
        record['penult'] = site(host)
        record['fresh'] = host['t_q'] == str(start)
        chain = before[candidates[0]:] + [arrival]
        record['linked'] = all(not a['tie_uncertain'] and abs(a['t'] + max(a['holds']) - b['t']) < 1e-6
                               for a, b in zip(chain, chain[1:]))
        record['intervening'] = len(chain) - 2
    assert seen and max(seen) == max(chords)
    return results


def unlabeled(rows, notes):
    """Bass up a fourth/down a fifth, without consulting any harmonic annotations."""
    top = {r['t_q']: r for r in rows if r['voice'] == 1 and r['bass_attack']}
    bottom = max(int(n['staff']) for n in notes)
    line = defaultdict(list)
    for n in notes:
        if int(n['staff']) == bottom and not n.get('gracenote'):
            line[Fraction(n['quarterbeats_all_endings'])].append(n)
    times = sorted(line)
    for t, u in zip(times, times[1:]):
        p, a = top.get(str(t)), top.get(str(u))
        if not p or not a or p['segment'] != a['segment'] or a['bass'] - p['bass'] not in (5, -7):
            continue
        if len(line[t]) != 1 or len(line[u]) != 1 or t + 4*Fraction(line[t][0]['duration']) != u:
            continue
        if p['bass'] != int(line[t][0]['midi']) or a['bass'] != int(line[u][0]['midi']):
            continue
        yield dict(piece=p['name'], penult=p, arrival=a, interval=a['interval'])


def outcome(r, key):
    p, a = (r[s]['code'] != 'plain' for s in (key, 'arrival'))
    return ('both' if p and a else 'penult_only' if p else 'arrival_only' if a else 'neither')


def group(rows, key):
    out = defaultdict(list)
    for r in rows:
        out[r[key]].append(r)
    return dict(sorted(out.items()))


def stats(rows, key='penult', bootstrap=False):
    counts = Counter(outcome(r, key) for r in rows)
    n = len(rows)
    pieces = group(rows, 'piece')
    rates = [[mean(r[k]['code'] != 'plain' for r in part) for k in (key, 'arrival')]
             for part in pieces.values()]
    gaps = [p - a for p, a in rates]
    q = lambda x: round(x, 5)
    result = dict(n=n, pieces=len(pieces), counts={s: counts[s] for s in OUTCOMES},
                  penult=q((counts['penult_only'] + counts['both']) / n) if n else None,
                  arrival=q((counts['arrival_only'] + counts['both']) / n) if n else None,
                  equal_piece_gap=q(mean(gaps)) if n else None,
                  piece_votes=[sum(v > 0 for v in gaps), sum(v < 0 for v in gaps), gaps.count(0)])
    if bootstrap and len(gaps) >= 5:
        rng = Random(122207)
        means = sorted(sum(rng.choices(gaps, k=len(gaps))) / len(gaps) for _ in range(4000))
        result['piece_bootstrap95'] = [q(means[100]), q(means[3899])]
    return result


def detail(rows):
    valid = [r for r in rows if 'penult' in r]
    last = [r for r in rows if 'last' in r]
    sides = ('penult', 'arrival')
    return dict(annotated=len(rows), skipped=Counter(r['skip'] for r in rows if 'skip' in r),
                harmonic=stats(valid, bootstrap=True), immediate=stats(last, 'last'),
                immediate_same_cases=stats(valid, 'last'),
                exact_attack=stats([r for r in valid if r['fresh']]),
                clean_line=stats([r for r in valid if r['linked'] and r['voices'] == 1 and
                                  all(len(r[s]['keys']) == 1 for s in sides)]),
                marks={s: Counter(r[s]['code'] for r in valid) for s in sides},
                median_written_q={s: median(r[s]['d'] for r in valid) if valid else None for s in sides},
                duration={name: stats([r for r in valid if fn(r['penult']['d'], r['arrival']['d'])])
                          for name, fn in [('shorter', operator.lt), ('equal', operator.eq),
                                           ('longer', operator.gt)]})


def describe(rows):
    return dict(all=detail(rows),
                kind={k: detail(v) for k, v in group(rows, 'kind').items()},
                section={k: detail(v) for k, v in group(rows, 'section').items()},
                section_kind={k: {a: detail(b) for a, b in group(v, 'kind').items()}
                              for k, v in group(rows, 'section').items()})


def sensitivity(rows, bass):
    positions = {(r['piece'], r['t_q']) for r in rows}
    remainder = [r for r in bass if (r['piece'], r['arrival']['t_q']) not in positions]
    return dict(
        top_over_bass={k: Counter(str((max(a['keys']) - a['bass']) % 12)
                                  if a['bass'] is not None else 'missing'
                                  for a in (r['arrival'] for r in v))
                       for k, v in group([r for r in rows if 'penult' in r], 'kind').items()},
        bass_up_fourth_or_down_fifth={
            k: {name: stats([r for r in v if r['interval'] in intervals], bootstrap=True)
                for name, intervals in [('octave_or_unison', [0]), ('third', [3, 4]), ('all', range(12))]}
            for k, v in [('any', bass), ('excluding_annotated_cadences', remainder)]})


def paired_dances(rows):
    """Exploratory comparison within concerts containing both titles."""
    matched = {}
    for name, part in group(rows, 'collection').items():
        dances = group([r for r in part if 'penult' in r and r['genre'] in ('allemande', 'sarabande')], 'genre')
        if len(dances) == 2:
            matched[name] = {g: stats(cases) for g, cases in dances.items()}
    return matched


def save(name, payload):
    (OUT / name).write_text(json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + '\n')


def main():
    if not __debug__:
        raise RuntimeError('Use normal Python with assertions enabled')
    OUT.mkdir(parents=True, exist_ok=True)
    audit = json.loads((SCORE / 'audit.json').read_text())
    raw = (SCORE / 'rows.jsonl').read_bytes()
    assert sha256(raw).hexdigest() == audit['rows_sha256']
    scores = group(map(json.loads, raw.splitlines()), 'name')
    assert '08_huitieme_prelude' not in scores
    all_rows, missing, summary = [], [], {}
    presets = {'unit': 'One pair of first-staff chord hosts at consecutive annotated harmonies',
               'use': 'Descriptive only. Already sounding hosts contribute their original marks. '
                      'Never infer another onset, a required ornament or a continuo probability.'}
    for dataset in DATASETS:
        path = CORPUS / (dataset + '.zip')
        archive = audit['archives'][dataset]
        assert sha256(path.read_bytes()).hexdigest() == archive['sha256']
        rows, bass = [], []
        with ZipFile(path) as z:
            def read(name):
                raw = z.read(archive['root'] + '/' + name).decode('utf-8-sig')
                return list(csv.DictReader(io.StringIO(raw), delimiter='\t'))
            titles = {v['piece']: v['movementTitle'] for v in read('metadata.tsv')}
            for name in sorted(titles.keys() & scores.keys()):
                bass.extend(unlabeled(scores[name], read(f'notes/{name}.notes.tsv')))
                try:
                    harmonies = read(f'harmonies/{name}.harmonies.tsv')
                except KeyError:
                    missing.append(name)
                    continue
                rows.extend(identify(scores[name], harmonies, titles[name], dataset))
        all_rows.extend(rows)
        report = describe(rows)
        report['sensitivity'] = sensitivity(rows, bass)
        report['matched_dances'] = paired_dances(rows)
        report['genres'] = {k: describe(v) for k, v in group(rows, 'genre').items()}
        report['cadences'] = {k: detail(v) for k, v in group(rows, 'cadence').items()}
        summary[dataset] = report
        presets[dataset] = {s: {k: v['harmonic'] for k, v in part.items()}
                            for s, part in report['section_kind'].items()}
        print(dataset, report['all']['harmonic'], report['all']['skipped'])
    assert len(missing) + len(group(all_rows, 'piece')) == len(scores) == 99
    data = ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in all_rows)
    pairs = OUT / 'pairs.jsonl'
    if not pairs.exists() or pairs.read_text() != data:
        pairs.write_text(data)
    save('counts.json', dict(omitted=missing, sources=audit['archives'], score_sha256=audit['rows_sha256'],
                             **summary))
    save('presets.json', presets)


if __name__ == '__main__':
    main()
