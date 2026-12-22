"""Render the CRIM witnesses as written, without calling a realization model."""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from cadence_sources import PPQ, ROOT, OLD
from cadence_source_crim import read
from listening import BANK, prepare, save

# Score, absolute arrival (quarters), measure, offset, lead-in, continuation,
# sorted landing notes, link to the edited edition, listening cue.
CASES = {
    'phinot-115': ('0012_2', 932, 115, 4, 12, 14, [57,64,69,72], '6374-L6549',
                   'B♭–A. The superius arrives on C natural. All four release at 8.13 s, '
                   'rest for a second and repeat the same A minor at 9.13 and 10.13 s.'),
    'phinot-35': ('0012_1', 284, 35, 0, 8, 16, [57,64,69,73], '1635-L1732',
                  'B♭–A. Here the superius sings C♯ over the same three lower pitches. The score holds A major '
                  'for sixteen quarter notes. The strings die away naturally.'),
    'padovano-37': ('0044_3', 288, 37, 0, 12, 12, [52,59,64,67], '3108-L3307',
                    'F–E. Listen for G natural, then the other cantus entering on B a second later.'),
    'padovano-203': ('0044_3', 1632, 203, 0, 12, 12, [52,56,59,64,71], '16078-L16240',
                     'F–E. Quintus gives G♯. The bass holds E for four seconds while the upper voices move.'),
    'palestrina-80': ('0038_3', 636, 80, 4, 12, 12, [52,59,67,76], '4520-L4647',
                      'F–E. The alto gives G natural, moves to E and returns to G as the bass goes on to C.'),
}
LEAD = .13
QUARTER = .5


def excerpt(archive, ledger, name):
    code, t, bar, beat, before, after, landing, lines, cue = CASES[name]
    filename = 'CRIM_Mass_' + code + '.mei'
    entry = ledger['crim/' + filename]
    bass, upper, locations = read(archive.read(filename), entry)
    where = locations[t*PPQ]
    assert (int(where[0]), where[2]) == (bar, beat)
    lo, hi = (t-before)*PPQ, (t+after)*PPQ
    parts = {}
    for label, notes in {**upper, 'Bassus': bass}.items():
        # Reject cuts through notes, including any tied across an excerpt boundary.
        ns = [n for n in notes if lo < n.end and n.on < hi]
        assert all(lo <= n.on < n.end <= hi for n in ns)
        parts[label] = [[(n.on-lo)/PPQ, (n.end-lo)/PPQ, n.midi] for n in ns]
    all_notes = [n for ns in parts.values() for n in ns]
    assert sorted(m for a,b,m in all_notes if a <= before < b) == landing
    assert sorted(m for a,b,m in all_notes if a == before) == landing
    assert next(m for a,b,m in parts['Bassus'] if b == before) == landing[0] + 1
    if name == 'phinot-115':
        assert sorted((a-before,b-before,m) for a,b,m in all_notes if b>before) == [
            (a,b,m) for a,b in [(0,4),(6,8),(8,14)] for m in landing]
    if name == 'phinot-35':
        assert all(b==before+16 for a,b,m in all_notes if a==before)
    return dict(edition=entry, measure=bar, offset=beat, start_quarter=t-before,
                landing_seconds=LEAD+before*QUARTER, duration_quarters=before+after,
                parts=parts)


def render(clip):
    from instrument import render as r
    import sound
    size = r.frames(clip['duration_quarters']*QUARTER+1.8)
    out = np.zeros((size,2), dtype=np.float32)
    for notes in clip['parts'].values():
        for on,end,m in notes:
            a,b = (r.frames(LEAD+q*QUARTER) for q in (on,end))
            y = r.voice('harpsichord',m,b-a)
            out[a:a+len(y)] += y[:size-a]
            z = .36*r.sample('release',m)
            out[b:b+len(z)] += z[:size-b]
    out = sound.room(out)
    out[-r.frames(.22):] *= np.linspace(1,0,r.frames(.22))[:,None]
    return out


def write_index(dst, clips):
    rows = ['# Five Renaissance score readings on harpsichord', '',
            'These are direct readings of the encoded vocal parts. The player adds no harmony, '
            'ornaments or learned decisions. Accidentals follow the editors. The passages illustrate '
            'major and minor arrivals over a descending semitone. Calling them half cadences in a later '
            'tonal system is an interpretation.', '',
            '| Score | Arrival | Listen for | Audio |', '| --- | --- | --- | --- |']
    for name,c in clips.items():
        code, t, bar, beat, before, after, landing, lines, cue = CASES[name]
        url = c['edition']['url'].replace('raw.githubusercontent.com','github.com').replace(
            'CRIM-online/', 'CRIM-online/blob/') + '#L' + lines
        label = name.split('-')[0].title() + ' ' + {'0012_2':'Gloria','0012_1':'Kyrie'}.get(code,'Credo')
        rows.append(f"| [{label} m. {bar}]({url}) | {c['landing_seconds']:.2f} s | "
                    f"{cue} | [MP3]({name}.mp3) · [WAV]({name}.wav) |")
    rows += ['', '## Reading and sources', '',
             'Each part keeps its own pitches, note lengths, rests and attacks. Ties sound once. '
             'Coincident unisons layer two samples. Each excerpt starts and ends between notes. '
             'A clip ending need not mark a break in the score. Quarter = 120, '
             'A4 = 415 Hz, quarter-comma meantone, one 8′ harpsichord with simulated room. '
             'Tempo, tuning, instrument and cuts are listening choices. A pluck can decay before the '
             'written release. This is a multitrack reading of singing parts, with no fingering check.', '',
             '* Dominique Phinot, *Missa Si bona suscepimus*. Edited by Vincent Besson, Marco Gurrieri '
             'and Richard Freedman.',
             '* Annibale Padovano, *Missa Domine a lingua dolosa*. Edited by Pyrros Bachimas, Vincent '
             'Besson and Michael Winter.',
             '* Giovanni Pierluigi da Palestrina, *Missa Spem in alium*. Edited by Kévin Roger and Vincent Besson.',
             '* Score excerpts adapted from [Citations, The Renaissance Imitation Mass](https://crimproject.org/), '
             'Richard Freedman, Haverford College and CESR. [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).',
             '* English Zuckermann kit harpsichord and key returns from the '
             '[Versilian Community Sample Library](https://versilian-studios.com/vcsl/), Versilian Studios, '
             '[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).', '',
             '[Source notes and audio checks](checks.json) include each part as triples of onset and release '
             'in quarters from the excerpt start, followed by MIDI pitch. Audio has a 0.13 s lead-in. '
             'The same gain applies to all files. Both formats were decoded and checked for length and true peak.', '']
    (dst/'INDEX.md').write_text('\n'.join(rows))


def run(dst):
    prepare()
    from instrument import render as r
    assert (r.HERE/'samples.json').read_bytes() == (BANK/'samples.json').read_bytes()
    r.HERE = BANK
    ledger = json.loads((ROOT/'player/REENTRY-CREDITS.json').read_bytes())['scores']
    with ZipFile(OLD/'round-009/sources/mei4.zip') as z:
        clips = {name:excerpt(z,ledger,name) for name in CASES}
    tracks = {name:render(c) for name,c in clips.items()}
    levels = [r.meter(x) for x in tracks.values()]
    gain = 10**(min(-19.8-max(v[0] for v in levels),-2.4-max(v[1] for v in levels))/20)
    dst.mkdir(parents=True, exist_ok=False)
    for name,x in tracks.items():
        c = clips[name]
        c['audio'] = save(dst/name,x*gain)
        print(name,c['audio'],flush=True)
        if name == 'phinot-115':
            for ext in ['wav','mp3']:
                raw,_ = r.ff('-v','error','-i',str(dst/(name+'.'+ext)),'-f','f32le','-')
                decoded = np.frombuffer(raw,'<f4').reshape(-1,2)
                a = r.frames(c['landing_seconds']+6*QUARTER)
                width = r.frames(.25)
                change = float(r.db(decoded[a:a+width])-r.db(decoded[a-width:a]))
                assert change>20, change
                c['audio']['reentry_db_above_rest_'+ext] = round(change,2)
    (dst/'checks.json').write_text(json.dumps(clips,ensure_ascii=False,indent=2)+'\n')
    write_index(dst,clips)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=ROOT/'local/specials/scores')
    run(parser.parse_args().out.resolve())
