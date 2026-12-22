"""Link editorial DCML cadence labels and key regions to the sounding, written bass."""
from bisect import bisect_right
from collections import Counter, defaultdict
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import argparse
import json
import re

from cadence_sources import LEDGER, MORE, NAMES, NAT, OLD, OUT, PPQ, SOURCES
from cadence_sources import Note, Skip, dcml, table, ticks, windows, write

ADDITIONAL = {
    'peri': ('peri_euridice', 'c59082d5998354e5a2fe9377dd70c03db16c884c496803ddb1449698490dbebc'),
    'scarlatti': ('scarlatti_sonatas', '62cef23c0f0b46485f23f085ea6354abd4b870e6732cc0960adfefe3661d3adf'),
    'couperin': ('couperin_clavecin', '0711a19b5668a083645d4217b3a7be77e23a9e35aea789e2c1e1e31e493f9821')
}
MINOR = (0, 2, 3, 5, 7, 8, 10)
DEGREES = ('I', 'II', 'III', 'IV', 'V', 'VI', 'VII')


def keys(r):
    """Roman degrees refer to the major or natural minor collection in this edition."""
    base = r['globalkey'].split('.')[0]
    degree = r['localkey']
    global_pc = (NAT[NAMES.index(base[0].upper())] + base[1:].count('#') - base[1:].count('b')) % 12
    minor = base[0].islower()
    local_pc, local_minor = global_pc, minor
    for position in reversed(degree.split('/')):
        match = re.fullmatch(r'([b#]*)([iIvV]+)', position)
        if not match:
            raise ValueError(degree)
        scale = MINOR if local_minor else NAT
        local_pc = (local_pc + scale[DEGREES.index(match[2].upper())]
                    + match[1].count('#') - match[1].count('b')) % 12
        local_minor = match[2].islower()
    return global_pc, local_pc, minor, local_minor


def fifth(r):
    """Return only annotated root-position major/minor chords on either fifth."""
    if r['figbass'] not in ('', '7') or r['chord_type'][:1] not in ('M', 'm'):
        return None
    g, local, gm, lm = keys(r)
    if not r.get('root') or r.get('bass_note') != r['root']:
        return None
    # Root and bass_note are numbers of fifths from the local key, even for V/V.
    root = (local + 7*int(r['root'])) % 12
    primary = root == (g+7)%12
    subordinate = root == (local+7)%12
    if not (primary or subordinate):
        return None
    return dict(global_key=g, local_key=local, global_minor=gm, local_minor=lm,
                global_name=r['globalkey'], local_name=r['localkey'], root=root,
                primary_fifth=primary, local_fifth=subordinate, quality=r['chord_type'][0],
                chord_type=r['chord_type'], figbass=r['figbass'], numeral=r['numeral'],
                chord=r['chord'], cadence=r.get('cadence') or None, phrase=r['phraseend'] or None)


def keyboard(data):
    """Track the lowest newly attacked key on the bottom staff. Do not split a held key."""
    raw = []
    for r in table(data):
        if r.get('grace_note') or r.get('gracenote'):
            continue
        t = ticks(r['quarterbeats_all_endings'])
        end = t + ticks(r['duration'], 4)
        layer = (int(r['staff']), int(r['voice']), int(r['midi']))
        raw.append((t, end, layer, r['tied']))
    bottom = max(k[0] for a, b, k, tie in raw)
    active = {}
    uncertain = []
    attacks = defaultdict(list)
    for t, end, key, tie in sorted(raw):
        if tie in ('0','-1'):
            start = active.pop((t,key), None)
            if start is None:
                # A tie changing layer is not a new attack. Quarantine this
                # fragment and adjacent transitions, including dangling ends.
                uncertain.append((t, end))
                continue
        else:
            start = t
        if tie in ('1','0'):
            if (end, key) in active:
                raise Skip('ambiguous tie')
            active[end, key] = start
        else:
            attacks[start].append((end, key[0], key[2]))
    uncertain.extend((start, end) for (end, key), start in active.items())
    sounding = []
    bass = []
    for t, group in sorted(attacks.items()):
        sounding = [v for v in sounding if v[0] > t] + group
        low = min(m for e, s, m in sounding)
        sole = [v for v in sounding if v[2]==low]
        if len(sole) == 1 and sole[0] in group and sole[0][1] == bottom:
            bass.append(Note(t, sole[0][0], low, 0))
    return bass, uncertain


def align(info, bass, harmonies, c, excluded, uncertain):
    times = [ticks(r['quarterbeats_all_endings']) for r in harmonies]
    assert times == sorted(times)
    locations = {s.on:j for j,s in enumerate(bass)}
    repeated = {on for on, count in Counter(times).items() if count>1}
    for index, r in enumerate(harmonies):
        item = fifth(r)
        if not item:
            continue
        t = times[index]
        c['annotations'] += 1
        row = dict(info, **item, arrival=t/PPQ, measure=r['mn'], beat=float(F(r['mn_onset'])*4),
                   meter=float(F(r['timesig'])*4))
        i = locations.get(t)
        if t in repeated:
            why = 'multiple harmony annotations'
        elif i is None:
            why = 'no bass attack'
        elif bass[i].midi % 12 != item['root']:
            why = 'written bass differs from analysis'
        elif i==0 or bass[i-1].end != t:
            why = 'no adjacent approach'
        elif ((i > 1 and bass[i-2].end > bass[i-1].on)
              or (i+1<len(bass) and bass[i+1].on < bass[i].end)):
            why = 'overlapping bass'
        elif any(end > bass[max(0, i-2)].on and start < bass[min(len(bass)-1, i+1)].end
                 for start, end in uncertain):
            why = 'unmatched tie in context'
        else:
            why = None
        if why:
            c[why] += 1
            excluded.append(dict(row, exclusion=why))
            continue
        a, b = bass[i-1:i+1]
        prev = bass[i-2] if i>=2 else None
        nxt = bass[i+1] if i+1 < len(bass) else None
        before = 'edge' if prev is None else 'note' if prev.end == a.on else 'rest'
        after = 'edge' if nxt is None else 'note' if b.end == nxt.on else 'rest'
        p = bisect_right(times, a.on)-1
        prior = harmonies[p] if p>=0 else {}
        if p>=0 and (times[p] in repeated or
                     prior['duration_qb'] and float(prior['duration_qb'])+times[p]/PPQ <= a.on/PPQ):
            prior = {}
        row.update(t=a.on/PPQ, bass=[a.midi, b.midi], approach=b.midi-a.midi,
                   dur=[(a.end-a.on)/PPQ, (b.end-b.on)/PPQ], before=before, after=after,
                   prev=prev.midi if before=='note' else None,
                   next=nxt.midi if after=='note' else None,
                   following=nxt.midi-b.midi if after=='note' else None,
                   next_dur=(nxt.end-nxt.on)/PPQ if after=='note' else None,
                   prev_chord=prior.get('chord') or None,
                   prev_quality=prior.get('chord_type','')[:1] or None,
                   prev_figbass=prior.get('figbass') if prior.get('chord') else None)
        c['matched'] += 1
        c[row['cadence'] or 'unmarked'] += 1
        yield row


def eligible(family, name, ledger, dev):
    if family=='corelli':
        return name.startswith('op03' if dev else 'op01')
    if family=='schutz':
        return name.startswith('op08')
    if family=='scarlatti':
        return int(name[1:]) <= 30
    if family=='couperin':
        return not name.startswith('08_')
    if family=='peri':
        return True
    return 'notes/'+name+'.notes.tsv' in ledger


def collect(family, ledger, args, audit, excluded, peri_rows):
    if family in ADDITIONAL:
        archive, expected = ADDITIONAL[family]
        folder = OLD/'round-009/sources'
    else:
        archive = SOURCES[family]
        expected = MORE.get(family) or ledger['archive_index'][archive]['archive_sha256']
        folder = OLD/('round-006' if family in MORE else 'round-003/lines')/'sources'
    files = {r['file']: r for r in ledger['scores'] if r['archive']==archive and r['split']=='train'}
    path = (args.data or folder)/(archive+'.zip')
    digest = sha256(path.read_bytes()).hexdigest()
    if digest != expected:
        raise ValueError(f'Unexpected archive {path} ({digest})')
    with ZipFile(path) as z:
        root = z.namelist()[0]
        meta = {r['piece']: r for r in table(z.read(root+'metadata.tsv'))}
        c = Counter()
        log = audit[family] = dict(sha256=digest, revision=z.comment.decode(), files={}, counts=c)
        for name, credit in sorted(meta.items()):
            if not eligible(family, name, files, args.dev):
                continue
            notes = 'notes/'+name+'.notes.tsv'
            harmony = 'harmonies/'+name+'.harmonies.tsv'
            if root+harmony not in z.namelist():
                c['no harmony table'] += 1
                continue
            data, labels = z.read(root+notes), z.read(root+harmony)
            harmonies = list(table(labels))
            record = log['files'][notes] = dict(notes=sha256(data).hexdigest(), harmony=sha256(labels).hexdigest(),
                credits={k:v for k,v in credit.items() if v and k in ('composer','copyright','workTitle',
                    'movementTitle','source','annotators','reviewers','typesetter','electronic editor','electronic encoder')})
            group = {'corelli':name[:7], 'peri':'Euridice', 'couperin':'art_de_toucher',
                     'monteverdi':re.sub(r'(?<=\d)[a-z]$', '', name)}.get(family, files.get(notes,{}).get('group',name))
            marked = any(r.get('cadence') for r in harmonies)
            info = dict(corpus=family, work=family+'/'+group, source=notes,
                        composer=credit['composer'], labelled_score=marked)
            uncertain = []
            try:
                if family in ('scarlatti', 'couperin'):
                    bass, uncertain = keyboard(data)
                else:
                    bass, parts, pos = dcml(data, family, c)
            except Skip as e:
                c['score skipped '+str(e)] += 1
                record['excluded'] = str(e)
                continue
            if family == 'peri':
                annotations = {ticks(r['quarterbeats_all_endings']):r['cadence'] for r in harmonies if r['cadence']}
                peri_rows.extend(windows(info, bass, parts, pos, annotations, log.setdefault('voices',Counter()),
                                         distances=(1,2,5,7)))
            rows = list(align(info, bass, harmonies, c, excluded, uncertain))
            record['matched'] = len(rows)
            yield from rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data', type=Path)
    p.add_argument('--out', type=Path, default=OUT)
    p.add_argument('--dev', action='store_true', help='Corelli op. 3 diagnostic only')
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    ledger = json.loads(LEDGER.read_bytes())
    audit, matched, excluded, unmarked, peri_rows = {}, [], [], [], []
    families = ('corelli',) if args.dev else ('peri','corelli','scarlatti','couperin','monteverdi','frescobaldi','schutz')
    for family in families:
        for row in collect(family, ledger, args, audit, excluded, peri_rows):
            (matched if row['labelled_score'] else unmarked).append(row)
        print(family,audit[family]['counts'])
    target = 'tonal-dev' if args.dev else 'tonal'
    audit['matches_sha256'] = write(args.out/(target+'.jsonl'), matched)
    audit['excluded_sha256'] = write(args.out/(target+'-excluded.jsonl'), excluded)
    audit['unmarked_sha256'] = write(args.out/(target+'-unmarked.jsonl'), unmarked)
    if not args.dev:
        audit['peri_sha256'] = write(args.out/'peri.jsonl', peri_rows)
    (args.out/(target+'-audit.json')).write_text(json.dumps(audit, indent=1, ensure_ascii=False)+'\n')


if __name__ == '__main__':
    main()
