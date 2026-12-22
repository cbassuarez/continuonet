"""Written clausula candidates. Count the arrival once, never infer a phrase boundary."""
import csv
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

LOCAL = Path(__file__).resolve().parents[2] / 'local'
SRC = LOCAL / 'work/v2'
OUT = LOCAL / 'rhythm/micro-09/stages'
FILES = ('written.json', 'extra/written_extra.json')
EPS = 1e-6
# The arrival is the final stage. Select by figures and bass only.
FORMS = [('D', '64', '54', 'D'), ('64', '54', 'D'), ('54', 'D'), ('D',)]


def third(event, raw, fifths):
    degree = ('CDEFGAB'.index(event['n'][0]) + 2) % 7
    name = 'CDEFGAB'[degree]
    expected = int(fifths > 0 and name in 'FCGDAEB'[:fifths]) - int(fifths < 0 and name in 'BEADGCF'[:-fifths])
    accidental = {'sharp': 1, 'flat': -1, 'natural': 0, '': expected}[dict(raw).get(3, '')]
    return ([0, 2, 4, 5, 7, 9, 11][degree] + accidental - event['b']) % 12


def shape(raw):
    d = {n for n, _ in raw}
    if not d:
        return '_'
    if d <= {3, 5, 8}:
        return '53'
    if 7 in d and d <= {3, 5, 7, 8}:
        return '7'
    if dict(raw).get(4):
        return 'other'
    if d == {6, 4}:
        return '64'
    return '54' if d in ({5, 4}, {4}) else 'other'


def slots(piece, audit):
    for i, e in enumerate(piece['seq']):
        figures = e['figs'] or [([], e['d'])]
        bad = len(figures) > 1 and (abs(sum(d for _, d in figures) - e['d']) > EPS or
                                    any(d <= 0 for _, d in figures))
        if bad:
            audit['ambiguous_duration'] += 1
            yield dict(i=i, t=e['on'], d=e['d'], b=e['b'], role='other', part=0, raw=[], third=None)
            continue
        t = e['on']
        for k, (raw, d) in enumerate(figures):
            d = e['d'] if len(figures) == 1 else d
            yield dict(i=i, t=t, d=d, b=e['b'], role=shape(raw), part=k, raw=raw,
                       third=third(e, raw, piece['fifths']))
            t += d


def adjacent(p, q):
    return abs(p['t'] + p['d'] - q['t']) < EPS


def event_notes(e, sat):
    """BCFB groups by voice. Extra keyboard notes have lost voice identity."""
    voice = -1
    for pitch, offset, length in e['up']:
        if offset <= EPS:
            voice += 1
        yield pitch, e['on'] + offset, e['on'] + offset + length, voice if sat else None
    assert voice == 2


def observe(piece, span, sat):
    seq = piece['seq']
    arrival = span[-1]
    end = arrival['t']
    e = seq[arrival['i']]
    at = list(event_notes(e, sat))
    before = list(event_notes(seq[span[-2]['i']], sat))
    active = lambda s: [m for m, a, b, _ in event_notes(seq[s['i']], sat) if a <= s['t']+EPS < b]
    carried = [sorted(m for m,a,b,_ in event_notes(seq[s['i']], sat)
                      if a < s['t']-EPS and b > s['t']+EPS) for s in span]
    held = carried[-1]
    entering = [(m, v) for m, a, b, v in at if abs(a-end) < EPS]
    departures = [(m, v) for m, a, b, v in before if abs(b-end) < EPS]
    up = sorted({m for m, v in departures if (m+1)%12 == e['b']%12 and any(n == m+1 for n, _ in entering)})
    same = sorted(m for m,v in departures if m in up and (m+1,v) in entering) if sat else None
    onsets = sorted([[round(a-end, 6), m] for m, a, _, _ in at if end+EPS < a < end+arrival['d']-EPS])
    first = span[0]['t']
    inner = sorted([[round(a-first, 6), m] for idx in range(span[0]['i'], arrival['i'])
                    for m, a, _, _ in event_notes(seq[idx], sat) if a >= max(first, seq[idx]['on'])-EPS])
    return dict(held_into_arrival=held, carried_at_stages=carried, rise_from=up,
                same_voice_rise=same, attacks_inside_arrival=onsets,
                upper_at_stages=[active(s) for s in span], approach_attacks=inner)


def extract(piece, source, audit):
    seq = piece['seq']
    stream = list(slots(piece, audit))
    for j, a in enumerate(stream):
        if not j or a['part']:
            continue
        p = stream[j-1]
        if not adjacent(p, a) or (a['b'] - p['b']) % 12 != 5:
            continue
        audit['fourth_or_fifth'] += 1
        if a['role'] not in ('53', '_') or p['role'] not in ('53', '_', '7'):
            audit['other_figures'] += 1
            continue
        if p['third'] != 4 or a['third'] not in (3, 4):
            audit['other_third'] += 1
            continue
        for form in FORMS:
            if j < len(form):
                continue
            span = stream[j-len(form):j+1]
            if not all(adjacent(s, t) and s['b']%12 == p['b']%12 for s,t in zip(span, span[1:])):
                continue
            def compatible(s, role):
                if role != 'D':
                    return s['role'] == role
                if s is p:
                    return True  # the last approach has already been checked
                return s['role'] in ('53', '7') and s['third'] == 4
            if not all(compatible(s, role) for s, role in zip(span, form)):
                continue
            break
        else:
            raise AssertionError('Unmatched approach')
        tier = ('bare_bass' if p['role'] == '_' and len(span) == 2 else
                'implicit_third' if not any(n == 3 for n,_ in p['raw']) else 'explicit_third')
        audit[tier] += 1
        prev = stream[j-len(form)-1] if j > len(form) else None
        k = j+1
        nxt = stream[k] if k < len(stream) and adjacent(a, stream[k]) else None
        stages = [dict(index=s['i'], part=s['part'], q=s['t'], length=s['d'],
                       bass=seq[s['i']]['n'], raw=s['raw'], role=s['role']) for s in span]
        yield dict(source=source, piece=piece['id'], fifths=piece['fifths'], count=len(span),
                   tier=tier, arrival_index=a['i'], q=a['t'], stages=stages,
                   earlier_same_bass=bool(prev and adjacent(prev, span[0]) and (prev['b']-p['b'])%12 == 0),
                   next_bass=seq[nxt['i']]['n'] if nxt else None,
                   final_window=a['i'] == len(seq)-1,
                   **observe(piece, span, source == 'BWV'))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    checks, rows, logs = {}, [], defaultdict(Counter)
    for rel in FILES:
        raw = (SRC/rel).read_bytes()
        checks[rel] = sha256(raw).hexdigest()
        for piece in json.loads(raw):
            source = piece['id'].split('_')[0]
            report = logs[source]
            report['pieces'] += 1
            report['events'] += len(piece['seq'])
            if not any(e['figs'] for e in piece['seq']):
                report['no_figures_in_piece'] += 1
                continue
            rows.extend(extract(piece, source, report))
    indexed = {(r['piece'], r['arrival_index']):r for r in rows}
    assert len(indexed) == len(rows)
    for key, n in [(('BWV_145.05_FB',44),4), (('BWV_6.06_FB',29),5), (('Schiorring_062_Litaniet',214),5)]:
        assert indexed[key]['count'] == n
    assert indexed['BWV_145.05_FB',44]['rise_from'] == [65]
    assert indexed['BWV_145.05_FB',44]['same_voice_rise'] == []
    assert indexed['BWV_128.05_FB',22]['same_voice_rise'] == [66]
    assert indexed['Schiorring_001_Ach!_Herre_from',12]['held_into_arrival'] == [62]
    assert indexed['Schiorring_062_Litaniet',214]['carried_at_stages'][3] == [59,64]
    assert all(len(r['stages']) == r['count'] and r['count'] in range(2,6) for r in rows)
    assert all(set(r['same_voice_rise'] or []) <= set(r['rise_from']) for r in rows)
    assert shape([[4,''],[3,'']]) == 'other'
    table = []
    for source, audit in logs.items():
        assert audit['fourth_or_fifth'] == sum(audit[k] for k in
                    ('other_figures','other_third','bare_bass','implicit_third','explicit_third'))
        for tier in ('explicit_third','implicit_third','bare_bass'):
            for n in range(2,6):
                g = [r for r in rows if r['source']==source and r['tier']==tier and r['count']==n]
                if not g:
                    continue
                table.append(dict(source=source,tier=tier,stages=n,windows=len(g),pieces=len({r['piece'] for r in g}),
                                  held=sum(bool(r['held_into_arrival']) for r in g),
                                  rising=sum(bool(r['rise_from']) for r in g),
                                  same_voice_rising=sum(bool(r['same_voice_rise']) for r in g) if source=='BWV' else None,
                                  moving_inside_arrival=sum(bool(r['attacks_inside_arrival']) for r in g),
                                  next_slot=sum(bool(r['next_bass']) for r in g)))
    assert sum(x['windows'] for x in table) == len(rows)
    with (OUT/'counts.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(table[0]))
        writer.writeheader()
        writer.writerows(table)
    (OUT/'audit.json').write_text(json.dumps(dict(sha256=checks, counts=logs), indent=2)+'\n')
    (OUT/'windows.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
    print((OUT/'counts.csv').read_text())


if __name__ == '__main__':
    main()
