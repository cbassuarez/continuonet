"""Scan historical figured-bass transcriptions for long single-bass approaches.

Counts are bounds and reading aids. They are not cadence or harmony annotations.
"""
from collections import Counter, defaultdict
from csv import DictReader
from fractions import Fraction as F
from hashlib import sha256
import io
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from clausula_sources import FILES, SRC, slots, adjacent

WORK = SRC.parent
OUT = WORK.parent/'rhythm/micro-10/long-bass'
ARCHIVES = {k: WORK/f'chorales/{k}.zip' for k in ('Kittel_JC','Rein_JB','Zinck_BF','Schiorring')}
ARCHIVES['concerts'] = WORK/'v20/corpus20/concerts.zip'


def runs(low):
    """Yield whole contiguous runs on one pitch class preceding a fourth or fifth."""
    for i,(end,d,key) in enumerate(low):
        j = i
        while (j and (key-low[j-1][2])%12 == 5 and low[j-1][1] > 0
               and low[j-1][0]+low[j-1][1] == low[j][0]):
            j -= 1
        if j < i and d > 0:
            yield j,i


def collapse(updates):
    out = []
    for t,figures in updates:
        if not out or out[-1][1] != figures:
            out.append([t,figures])
    return out


def inspect(name,low,top,figures):
    """Count nonblank figure updates only. Preserve raw tokens and collapsed times."""
    for j,i in runs(low):
        a,b = low[j][0],low[i][0]
        end = b+low[i][1]
        updates = [[float(t),figures[t]] for t in sorted(figures) if a <= t < b and figures[t]]
        distinct = collapse(updates)
        def excerpt(line):
            return [[float(t),float(d),k] for t,d,k in line if a<=t<end or t<a<t+d]
        yield dict(piece=name,start=float(a),arrival=float(b),positions=len(distinct)+1,
                   bass=excerpt(low),upper=excerpt(top),approach=distinct,raw=updates,
                   arrival_figures=collapse([[float(t),figures[t]] for t in sorted(figures)
                                             if b<=t<end and figures[t]]))


def mxl(blob):
    # The last nine .mxl files contain bare XML. Honor offsets in both formats.
    if blob.startswith(b'<?xml'):
        root = ET.fromstring(blob)
    else:
        with ZipFile(io.BytesIO(blob)) as z:
            member = next(k for k in z.namelist() if k.endswith('.xml') and 'META' not in k)
            root = ET.fromstring(z.read(member))
    assert len(root.findall('part')) == 1
    low,top,figs = [],[],defaultdict(list)
    base = F(0)
    for measure in root.find('part').findall('measure'):
        t = end = base
        for node in measure:
            if node.tag == 'attributes' and node.findtext('divisions'):
                div = F(node.findtext('divisions'))
            if node.tag == 'figured-bass':
                terms = []
                for f in node.findall('figure'):
                    pre = f.findtext('prefix','')
                    mod = {'flat':'b','sharp':'#','natural':'n'}.get(pre,pre)
                    term = mod+f.findtext('figure-number','')+f.findtext('suffix','')
                    if term:
                        terms.append(term)
                label = '/'.join(terms)
                if label and label not in figs[t]:
                    figs[t].append(label)
            if node.tag not in ('backup','forward','note') or node.find('chord') is not None:
                continue
            d = F(node.findtext('duration','0'))/div
            if node.tag=='note' and node.find('pitch') is not None:
                p = node.find('pitch')
                midi = (int(p.findtext('octave'))+1)*12+int(float(p.findtext('alter','0')))
                midi += [0,2,4,5,7,9,11]['CDEFGAB'.index(p.findtext('step'))]
                (low if node.findtext('staff')=='2' else top).append((t,d,midi))
            t += -d if node.tag=='backup' else d
            end = max(end,t)
        base = end
    return low,top,figs


def tsv(z,path):
    def read(member):
        return DictReader(io.StringIO(z.read(member).decode('utf-8-sig')),delimiter='\t')
    figs = defaultdict(list)
    for r in read(path):
        if r['event'] == 'FiguredBass':
            label = '/'.join(v.strip('_') for k,v in r.items()
                             if k.startswith('thoroughbass_level') and v.strip('_'))
            t = F(r['quarterbeats_all_endings'])
            if label and label not in figs[t]:
                figs[t].append(label)
    if not figs:
        return
    notes = [r for r in read(path.replace('chords','notes')) if not r.get('gracenote')]
    bass = max(int(r['staff']) for r in notes)
    low = sorted((F(r['quarterbeats_all_endings']),4*F(r['duration']),int(r['midi']))
                 for r in notes if int(r['staff'])==bass)
    yield from inspect(Path(path).name.split('.')[0],low,[],figs)


def keyboard_and_sat(piece):
    """Distinguish explicit figure locations from passing notes in the upper parts."""
    line = list(slots(piece,Counter()))
    for j,a in enumerate(line):
        if a['part'] or j==0:
            continue
        i = j
        while i and adjacent(line[i-1],line[i]) and (a['b']-line[i-1]['b'])%12==5:
            i -= 1
        if i==j:
            continue
        span = line[i:j+1]
        raw = collapse([[s['t'],s['raw']] for s in span[:-1] if s['raw']])
        notes = [(pitch,e['on']+offset,e['on']+offset+d) for e in
                 piece['seq'][span[0]['i']:a['i']+1] for pitch,offset,d in e['up']]
        ticks = sorted({s['t'] for s in span}|{t for p,t,u in notes if span[0]['t']<t<a['t']})
        changes = []
        for t in ticks:
            active = sorted({p for p,b,e in notes if b <= t < e})
            bass = a['b'] if t==a['t'] else span[0]['b']
            pcs = sorted({(p-bass)%12 for p in active}-{0})
            if not changes or pcs != changes[-1]['intervals'] or t==a['t']:
                changes.append(dict(q=t,pitches=active,intervals=pcs))
        yield dict(piece=piece['id'],arrival_index=a['i'],positions=len(raw)+1,figures=raw,
                   arrival=a['t'],sounding=changes,
                   source_events=piece['seq'][span[0]['i']:a['i']+1])


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    audit,examples,hashes = {},{},{}
    for src,path in ARCHIVES.items():
        hashes[str(path.relative_to(WORK))] = sha256(path.read_bytes()).hexdigest()
        with ZipFile(path) as z:
            tabs = [p for p in z.namelist() if p.endswith('.chords.tsv')]
            rows = [r for p in tabs for r in tsv(z,p)]
            audit[src] = dict(files=len(tabs),positions=Counter(r['positions'] for r in rows))
            examples[src] = [r for r in rows if r['positions']>=5]
            if src=='Kittel_JC':
                files = [p for p in z.namelist() if p.endswith('.mxl')]
                raw = [r for p in files for r in inspect(Path(p).stem,*mxl(z.read(p)))]
                audit['multibass_xml'] = dict(files=len(files),positions=Counter(r['positions'] for r in raw))
                found = sorted([r for r in raw if r['positions']>=6],key=lambda x:-x['positions'])
                assert [r['positions'] for r in found]==[11,8,7,6]
                assert [q-66 for q,_ in found[0]['approach']]==[0,2,4,6,9,10,12,13.25,14.5,15.5]
                assert found[0]['bass']==[[66,6,50],[72,6,50],[78,6,38],[84,6,43]]
                examples['multibass_xml'] = found
                (OUT/'kittel191.json').write_text(json.dumps(found[0],indent=2)+'\n')
    for file in FILES:
        data = (SRC/file).read_bytes()
        hashes[str((SRC/file).relative_to(WORK))] = sha256(data).hexdigest()
        pieces = [p for p in json.loads(data) if any(e['figs'] for e in p['seq'])]
        rows = [r for piece in pieces for r in keyboard_and_sat(piece)]
        audit[file] = dict(pieces=len(pieces),positions=Counter(r['positions'] for r in rows),
                           sounding=Counter(len(r['sounding']) for r in rows))
        examples[file] = [r for r in rows if len(r['sounding'])>=6 or r['positions']>=5]
    (OUT/'audit.json').write_text(json.dumps(dict(counts=audit,sha256=hashes),indent=2)+'\n')
    (OUT/'examples.json').write_text(json.dumps(examples,indent=1)+'\n')
    print(json.dumps(audit,indent=1))


if __name__ == '__main__':
    main()
