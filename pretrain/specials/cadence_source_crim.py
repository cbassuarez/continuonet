"""Independent score check for this study, limited to previously credited MEI editions."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from cadence_sources import NAMES, NAT, OLD, OUT, PPQ, ROOT, Note, join, ticks, windows, write

ID = '{http://www.w3.org/XML/1998/namespace}id'


def read(raw, entry):
    # The older study audited the octave discrepancy in these exact encodings
    # against the PDFs. Recheck every pitch, tie and per-staff mean on read.
    if sha256(raw).hexdigest() != entry['sha256']:
        raise ValueError(entry['file'])
    doc = ET.fromstring(raw)
    score = doc.find('.//{*}score')
    initial = score.find('{*}scoreDef')
    assert initial.get('ppq') == '256'
    staves = {s.get('n'): int(s.get('trans.semi',0)) for s in initial.findall('.//{*}staffDef')}
    assert staves.keys() == entry['staff'].keys()
    bass = max(staves, key=int)
    notes, pos, clock, num = {}, {}, 0, 0
    for elem in score.iter():
        tag = elem.tag.split('}')[-1]
        if tag == 'scoreDef':
            length = ticks(int(elem.get('meter.count')), Fraction(4,int(elem.get('meter.unit'))))
        if tag != 'measure':
            continue
        num += 1
        assert len(elem.findall('{*}staff')) == len(staves)
        for staff in elem.findall('{*}staff'):
            k = staff.get('n')
            at = clock
            layer, = staff.findall('{*}layer')
            for n in layer.iter():
                tag = n.tag.split('}')[-1]
                if tag not in ('note','rest','mRest','space'):
                    continue
                end = at + (length if tag=='mRest' else ticks(n.get('dur.ppq'), Fraction(1,256)))
                if tag=='note':
                    octv = int(n.get('oct'))
                    letter = NAMES.index(n.get('pname').upper())
                    midi = int(n.get('pnum')) - staves[k]
                    assert abs(midi - (12*(octv+1) + NAT[letter])) <= 2
                    assert int(n.get('oct.ges', octv))*12 - octv*12 == staves[k]
                    assert n.get(ID) not in notes
                    notes[n.get(ID)] = (k, Note(at,end,midi,octv*7+letter))
                    if k == bass:
                        pos[at] = (elem.get('n'), length/PPQ, (at-clock)/PPQ)
                at = end
            assert at == clock+length
        clock += length
    assert num == entry['notes']['measures'] and len(notes) == entry['notes']['notes']
    source, target = set(), set()
    for tie in score.findall('.//{*}tie'):
        a, b = tie.get('startid')[1:], tie.get('endid')[1:]
        assert a not in source and b not in target
        assert notes[a][0] == notes[b][0] and notes[a][1].end == notes[b][1].on
        source.add(a)
        target.add(b)
    assert len(source) == entry['notes'].get('ties',0)
    raw_parts = defaultdict(list)
    for key,(k,n) in notes.items():
        raw_parts[k].append((n,key in source,key in target))
    parts = {}
    for k, ns in sorted(raw_parts.items(),key=lambda v:int(v[0])):
        part = join(ns)
        assert round(mean(n.midi for n in part),2) == entry['pitch_means'][k]
        if k==bass:
            lower = part
        else:
            parts[f"staff{k} {entry['staff'][k]}"] = part
    return lower, parts, pos


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archive', type=Path, default=OLD/'round-009/sources/mei4.zip')
    p.add_argument('--out', type=Path, default=OUT)
    args = p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    ledger = json.loads((ROOT/'player/REENTRY-CREDITS.json').read_bytes())['scores']
    counts, rows, files = Counter(), [], {}
    with ZipFile(args.archive) as z:
        for key, entry in sorted(ledger.items()):
            if not key.startswith('crim/'):
                continue
            assert any('Attribution-NonCommercial 4.0' in s for s in entry['credits']['availability'])
            name = entry['file']
            parts = read(z.read(name), entry)
            info = dict(corpus='crim', work='crim/'+entry['group'], source=name, composer=entry['author'])
            sample = list(windows(info, *parts, {}, counts, (1,2,5,7)))
            files[name] = len(sample)
            rows.extend(sample)
    audit = dict(counts=counts, files=files, work_groups=len({r['work'] for r in rows}),
                 composers=len({r['composer'] for r in rows}),
                 semitones=sum(abs(r['bass'][1]-r['bass'][0])==1 for r in rows),
                 rows_sha256=write(args.out/'crim.jsonl',rows))
    (args.out/'crim-audit.json').write_text(json.dumps(audit,indent=1)+'\n')
    print({k:v for k,v in audit.items() if k!='files'})


if __name__ == '__main__':
    main()
