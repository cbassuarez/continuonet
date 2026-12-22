"""Independent diagnostic only. The seven Lachrimæ, from Gavioli's XML, CC BY-SA 3.0."""
import argparse
import json
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from cadence_sources import NAMES, NAT, OUT, PPQ, Note, join, mi, ticks, windows, write

URL = 'https://www.vistamaremusica.com/download/Dowland_Lachrimae_XML.zip'
DIGEST = 'd7b8b4f23c52ae79fd090d5080001b9b9e5effee955097c138383a03800804d8'
CREDIT = ('John Dowland, Lachrimæ, 1604. Edited by Maurizio M. Gavioli, 2011, VM 3, rev. 1.0. '
          'https://creativecommons.org/licenses/by-sa/3.0/; first seven pavans, '
          'linked and aligned score observations, no lute, no repeat unfolding.')


def observe(path, audit, observer=None):
    if sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError('Unexpected Dowland edition')
    with ZipFile(path) as z:
        doc = ET.fromstring(z.read('Dowland_Lachrimae_1.xml'))
    names = [p.findtext('part-name') for p in doc.findall('part-list/score-part')]
    assert names == ['Cantus','Altus','Tenor','Quintus','Bassus']
    assert not any(doc.find('.//'+e) is not None for e in ('transpose','chord','grace','backup','forward'))
    parts = doc.findall('part')
    assert all(p.findtext('measure/attributes/divisions') == '2' for p in parts)
    assert all(len(p.findall('.//divisions')) == 1 for p in parts)
    assert all(p.findtext('measure/attributes/time/beats') == '2' and
               p.findtext('measure/attributes/time/beat-type') == '2' for p in parts)
    counts = audit['counts'] = Counter()
    # Each of the first seven pavans has three repeated strains. Treat each strain
    # separately, so the jump over a repeat bar can never enter an observation.
    raw = [[] for _ in names]
    pos = {}
    strain, clock = 0, 0
    for bars in zip(*(p.findall('measure') for p in parts), strict=True):
        number = bars[0].get('number')
        assert all(b.get('number') == number for b in bars)
        for i, bar in enumerate(bars):
            t = clock
            for n in bar.findall('note'):
                end = t + ticks(F(int(n.findtext('duration')), 2))
                if n.find('pitch') is not None:
                    letter = NAMES.index(n.findtext('pitch/step'))
                    octv = int(n.findtext('pitch/octave'))
                    midi = (octv+1)*12 + NAT[letter] + int(n.findtext('pitch/alter') or 0)
                    ties = {r.get('type') for r in n.findall('tie')}
                    raw[i].append((Note(t, end, midi, octv*7+letter), 'start' in ties, 'stop' in ties))
                    if names[i] == 'Bassus':
                        pos[t] = (number, 4., (t-clock)/PPQ)
                t = end
            assert t-clock == 4*PPQ, number
        clock += 4*PPQ
        if bars[0].find('.//repeat[@direction="backward"]') is None:
            continue
        assert all(b.find('.//repeat[@direction="backward"]') is not None for b in bars)
        info = dict(corpus='dowland', composer='John Dowland', work='dowland/Lachrimae',
                    source=f'Lachrimae.{1+strain//3}.{1+strain%3}')
        lines = {label: join(ns) for label, ns in zip(names, raw)}
        bass = lines.pop('Bassus')
        if observer is not None:
            observer(info, bass, lines)
        yield from windows(info, bass, lines, pos, {}, counts)
        strain += 1
        if strain == 21:
            assert number == 'X171'
            return
        raw = [[] for _ in names]
        pos = {}
        if not strain % 3:
            clock = 0
    raise ValueError('Missing strains')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=OUT)
    parser.add_argument('--out', type=Path, default=OUT)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    audit = dict(source=URL, sha256=DIGEST, credit=CREDIT, use='diagnostic only')
    rows = list(observe(args.data/'dowland.zip', audit))
    audit['rows_sha256'] = write(args.out/'dowland.jsonl', rows)
    audit['matched'] = Counter(r['source'] for r in rows if mi(r))
    (args.out/'dowland-audit.json').write_text(json.dumps(audit, indent=1, ensure_ascii=False)+'\n')
    print(audit['counts'])
    print(audit['matched'])
    for r in rows:
        if r['source'].startswith('Lachrimae.1.'):
            print(r['measure'], r['beat'], r['bass'], r['path'], mi(r))


if __name__ == '__main__':
    main()
