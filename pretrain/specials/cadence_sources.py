"""Extract written, part-preserving semitone windows. See CADENCE-SOURCES.md."""
from bisect import bisect_right
from collections import Counter, defaultdict
from fractions import Fraction as F
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from typing import NamedTuple
from zipfile import ZipFile
import argparse
import csv
import io
import json
import re

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'local/specials/cadence-data'
OLD = ROOT / 'local/pretrain'
LEDGER = ROOT / 'player/PERIOD-CREDITS.json'
SOURCES = {'jrp': 'jrp', 'seils': 'seils', 'monteverdi': 'monteverdi_madrigals',
           'frescobaldi': 'frescobaldi_fiori_musicali', 'schutz': 'kleine_geistliche_konzerte',
           'corelli': 'corelli'}
MORE = {'schutz': '7c8dca581a1dd6c99091f175e426ae312c69203d226d1990bf7c29d6780186fe',
        'corelli': '303add0e825f7cdb6e80e4c6ae7cbe3cd241835597a99a6fa7a4f4fa2a00925f'}
NAMES = 'CDEFGAB'
NAT = (0, 2, 4, 5, 7, 9, 11)
PPQ = 10080


class Note(NamedTuple):
    on: int
    end: int
    midi: int
    step: int  # diatonic index, distinguishes D–D sharp from D–E flat


class Skip(ValueError):
    """A part or file cannot supply an unambiguous voice."""


@lru_cache(None)
def ticks(value, factor=1):
    x = F(value) * PPQ * factor
    if x.denominator != 1:
        raise Skip('fractional tick')
    return int(x)


def join(notes):
    """Join explicitly contiguous, same-pitch written ties within one part."""
    prev = False
    result = []
    for n, start, stop in sorted(notes):
        if n.on >= n.end or not 0 < n.midi < 128:
            raise Skip('duration or pitch')
        if result and n.on < result[-1].end:
            raise Skip('polyphonic part')
        if prev != stop:
            raise Skip('unmatched tie')
        if stop:
            old = result[-1]
            if (old.end, old.midi, old.step) != (n.on, n.midi, n.step):
                raise Skip('discontinuous tie')
            result[-1] = old._replace(end=n.end)
        else:
            result.append(n)
        prev = start
    if prev or not result:
        raise Skip('unfinished tie or empty part')
    return result


@lru_cache(None)
def kern_note(s):
    m = re.search(r'(\d+(?:%\d+)?)(\.*)([a-gA-Gr]+)([#n-]*)', s)
    if not m or 'q' in s:
        raise Skip('grace or unclear kern token')
    recip, dots, letters, alter = m.groups()
    n, _, den = recip.partition('%')
    d = F(4 * int(den or 1), int(n)) if int(n) else F(4 * 2**len(n))
    d = ticks(d * (2 - F(1, 2**len(dots))))
    if letters == 'r':
        return d, None
    if len(set(letters)) != 1:
        raise Skip('uncertain spelling')
    octv = 3 + len(letters) if letters.islower() else 4 - len(letters)
    index = NAMES.index(letters[0].upper())
    midi = 12*(octv + 1) + NAT[index] + alter.count('#') - alter.count('-')
    return d, (midi, 7*octv + index, '[' in s or '_' in s, ']' in s or '_' in s)


def kern(data, counts):
    """Fixed spines only. The first kern spine is the notated last staff."""
    pos = {}
    cols = []
    omitted = set()
    bar, measure, meter = 0, '', None
    for line in data.decode('utf-8-sig').splitlines():
        if not line or line[0] == '!':
            continue
        row = line.split('\t')
        if line.startswith('**'):
            if cols:
                raise Skip('multiple spine groups')
            cols = [j for j, tag in enumerate(row) if tag == '**kern']
            raw = [[] for _ in cols]
            clock = [0]*len(cols)
            labels = ['']*len(cols)
            staff = None
        if not cols:
            raise Skip('missing spines')
        if line.startswith('*'):
            if any(v in ('*^', '*v', '*+', '*x') for v in row):
                raise Skip('moving spines')
            if line.startswith('*staff') and staff is None:
                staff = [row[j] for j in cols]
            if line.startswith('*I"'):
                labels = [row[j][3:] for j in cols]
            if re.match(r'\*M\d', row[cols[0]]):
                sig = re.fullmatch(r'\*M(\d+)/(\d+)(?:%(\d+))?', row[cols[0]])
                meter = (4 * int(sig[1]) * int(sig[3] or 1) / int(sig[2])) if sig and int(sig[2]) else None
            continue
        now = min(clock)
        if line[0] == '=':
            number = re.match(r'=+(\d+[a-z]?)', row[cols[0]])
            if number:
                bar, measure = now, number[1]
            continue
        for i, col in enumerate(cols):
            v = row[col]
            if v == '.':
                if clock[i] == now:
                    raise Skip('missing note')
                continue
            if clock[i] != now:
                raise Skip('spine clock')
            d, pitch = kern_note(v.split(' ')[0])
            if ' ' in v:
                if i == 0 or any(kern_note(u)[0] != d for u in v.split()):
                    raise Skip('chord in bass or unequal values')
                omitted.add(i)
            if pitch:
                midi, step, start, stop = pitch
                raw[i].append((Note(now, now+d, midi, step), start, stop))
                if not i:
                    pos[now] = (measure, meter, (now-bar)/PPQ if measure else None)
            clock[i] += d
    if not cols or len(set(clock)) != 1 or staff != [f'*staff{j}' for j in range(len(cols), 0, -1)]:
        raise Skip('ambiguous order or part lengths')
    parts = {}
    for i in reversed(range(1, len(cols))):
        try:
            if i in omitted:
                raise Skip('chord in upper voice')
            parts[f'{staff[i][1:]} {labels[i]}'.rstrip()] = join(raw[i])
        except Skip as e:
            counts['omit upper ' + str(e)] += 1
    return join(raw[0]), parts, pos


def table(data):
    return csv.DictReader(io.StringIO(data.decode('utf-8-sig')), delimiter='\t')


def dcml(data, family, counts):
    raw, pos = defaultdict(list), {}
    for r in table(data):
        if r.get('gracenote') or r.get('grace_note'):
            counts['grace'] += 1
            continue
        t = ticks(r['quarterbeats_all_endings'])
        d = ticks(r['duration'], 4)
        step = int(r['octave'])*7 + NAMES.index(r['name'][0])
        key = int(r['staff']), int(r['voice'])
        tie = r['tied']
        if tie not in ('', '-1', '0', '1'):
            raise Skip('invalid tie value')
        raw[key].append((Note(t, t+d, int(r['midi']), step), tie in ('1','0'), tie in ('0','-1')))
        pos[t] = (r['mn'], float(F(r['timesig'])*4), float(F(r['mn_onset'])*4))
    bass_key = max(raw)
    if family == 'frescobaldi':
        if bass_key != (2, 2):
            raise Skip('unknown organ disposition')
    elif bass_key[1] != 1:
        raise Skip('divided bass')
    bass = join(raw.pop(bass_key))
    parts = {}
    for (staff, voice), notes in sorted(raw.items()):
        if family == 'corelli' and staff > 2:  # instrumental bass doubles the continuo
            continue
        try:
            parts[f'staff{staff}.voice{voice}'] = join(notes)
        except Skip as e:
            counts['omit upper ' + str(e)] += 1
    return bass, parts, pos


def windows(info, bass, parts, pos, annotations, c, distances=(1,)):
    """No octave folding, interpolated voices, rest bridges in the bass or repeat unfolding."""
    index = {k: [n.on for n in seq] for k, seq in parts.items()}
    for i, (a, b) in enumerate(zip(bass, bass[1:])):
        if a.end != b.on or abs(a.midi-b.midi) not in distances:
            continue
        c['opportunities'] += 1
        prev = bass[i-1] if i else None
        nxt = bass[i+2] if i+2 < len(bass) else None
        before = 'edge' if prev is None else 'note' if prev.end == a.on else 'rest'
        after = 'edge' if nxt is None else 'note' if b.end == nxt.on else 'rest'
        measure, meter, beat = pos[b.on]
        row = dict(info, t=a.on/PPQ, measure=measure, meter=meter, beat=beat,
                   bass=[a.midi, b.midi], bass_steps=b.step-a.step,
                   dur=[(a.end-a.on)/PPQ, (b.end-b.on)/PPQ],
                   prev=prev.midi if before=='note' else None, before=before,
                   next=nxt.midi if after=='note' else None, after=after,
                   cadence=annotations.get(b.on), voices=[], upper=[], upper_steps=[], upper_dur=[],
                   upper_attack=[], path=[], offsets=[], continuous=[], direct=[])
        crossing = False
        for key, notes in parts.items():
            j = bisect_right(index[key], a.on)-1
            k = bisect_right(index[key], b.on)-1
            p = notes[j] if j >= 0 and notes[j].end > a.on else None
            q = notes[k] if k >= 0 and notes[k].end > b.on else None
            if (p and p.midi < a.midi) or (q and q.midi < b.midi):
                crossing = True
                break
            if p is None or q is None:
                continue
            middle = notes[j+1:k+1] if q.on < b.on else notes[j+1:k]
            continuous = all(u.end == v.on for u, v in zip(notes[j:k], notes[j+1:k+1]))
            row['continuous'].append(continuous)
            row['direct'].append(continuous and not middle)
            row['path'].append([p.midi, *(v.midi for v in middle), q.midi])
            row['offsets'].append([0., *((v.on-a.on)/PPQ for v in middle), row['dur'][0]])
            row['upper'].append([p.midi, q.midi])
            row['upper_steps'].append(q.step-p.step)
            row['upper_dur'].append([(p.end-p.on)/PPQ, (q.end-q.on)/PPQ])
            row['upper_attack'].append([p.on == a.on, q.on == b.on])
            row['voices'].append(key)
        if crossing:
            c['bass crossing'] += 1
        elif not row['upper']:
            c['no linked parts'] += 1
        else:
            c['windows'] += 1
            c['rising' if b.midi > a.midi else 'falling'] += 1
            c['linked parts'] += len(row['upper'])
            c['interior attacks'] += sum(len(path)-2 for path in row['path'])
            c['editorial cadence'] += int(bool(row['cadence']))
            if mi(row):
                c['direct mi'] += 1
            yield row


def mi(row):
    x, y = row['bass']
    return x-y == 1 and row['bass_steps'] == -1 and any(
        d and n-m == 2 and step == 1 and (n-y)%12 == 0 and n > y
        for (m, n), step, d in zip(row['upper'], row['upper_steps'], row['direct']))


def scores(family, archive, expected, files, out, distances):
    digest = sha256(archive.read_bytes()).hexdigest()
    if digest != expected:
        raise ValueError(f'Unexpected archive {archive} ({digest})')
    with ZipFile(archive) as z:
        root = z.namelist()[0]
        source = dict(sha256=digest, revision=z.comment.decode(), files={}, counts=Counter())
        out[family] = source
        if family in MORE:
            prefix = 'op08' if family=='schutz' else 'op01'
            files = {f[len(root):]: {} for f in z.namelist()
                     if f.startswith(root+'notes/'+prefix) and f.endswith('.notes.tsv')}
        is_kern = family in ('jrp', 'seils')
        if not is_kern:
            meta = {r['piece']: r for r in table(z.read(root+'metadata.tsv'))}
        for f, entry in sorted(files.items()):
            data = z.read(root+f)
            code = sha256(data).hexdigest()
            if entry and code != entry['sha256']:
                raise ValueError(f'Different score {f}')
            title = Path(f).stem.removesuffix('.notes')
            annotations = {}
            group = entry.get('group', title)
            composer = entry.get('author', family)
            record = source['files'][f] = dict(sha256=code)
            c = source['counts']
            if not is_kern:
                metadata = meta[title]
                composer = metadata['composer'] or family
                record['credits'] = {k: v for k, v in metadata.items() if v and k in (
                    'workTitle','movementTitle','composer','copyright','source','annotators',
                    'typesetter','reviewers','electronic encoder','electronic editor')}
                if family == 'corelli':
                    group = title[:7]
                if family == 'monteverdi':
                    group = re.sub(r'(?<=\d)[a-z]$', '', title)
                harmony = root + 'harmonies/' + title + '.harmonies.tsv'
                if harmony in z.namelist():
                    for r in table(z.read(harmony)):
                        if r.get('cadence'):
                            annotations[ticks(r['quarterbeats_all_endings'])] = r['cadence']
            elif family == 'jrp':
                composer = entry['credits']['COM'][0]
            info = dict(corpus=family, composer=composer, source=f, work=family+'/'+group)
            try:
                parts = kern(data,c) if is_kern else dcml(data, family,c)
            except Skip as error:
                record['exclusion'] = str(error)
                c['excluded scores'] += 1
                continue
            rows = list(windows(info, *parts, annotations, c, distances))
            record.update(work=info['work'], windows=len(rows), mi=sum(map(mi, rows)))
            c['scores with windows'] += bool(rows)
            yield from rows


def write(path, rows):
    with path.open('w', encoding='utf-8') as fp:
        for r in rows:
            fp.write(json.dumps(r, ensure_ascii=False, separators=(',',':'), allow_nan=False)+'\n')
    return sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data', type=Path, help='directory containing pinned ZIP archives, see CADENCE-SOURCES.md')
    p.add_argument('--out', type=Path, default=OUT)
    p.add_argument('--other', action='store_true', help='collect whole tones and perfect fourths/fifths')
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    ledger = json.loads(LEDGER.read_bytes())
    audit = {}
    def all_rows():
        for family, name in SOURCES.items():
            folder = args.data or OLD/('round-006' if family in MORE else 'round-003/lines')/'sources'
            files = {r['file']: r for r in ledger['scores'] if r['archive']==name and r['split']=='train'}
            expected = MORE.get(family) or ledger['archive_index'][name]['archive_sha256']
            distances = (2, 5, 7) if args.other else (1,)
            yield from scores(family, folder/(name+'.zip'), expected, files, audit, distances)
            print(family, audit[family]['counts'], flush=True)
    output = args.out / ('other.jsonl' if args.other else 'rows.jsonl')
    audit['rows_sha256'] = write(output, all_rows())
    log = 'other-audit.json' if args.other else 'audit.json'
    (args.out/log).write_text(json.dumps(audit, indent=1, ensure_ascii=False)+'\n')


if __name__ == '__main__':
    main()
