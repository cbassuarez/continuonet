"""Corelli's written duet and bass. Same clock through tonic, V and v."""
from pathlib import Path
from zipfile import ZipFile
from collections import Counter
from hashlib import sha256
import argparse
import json

from courante import audio, BANK, prepare, save, LEAD
from cadence_sources import dcml, table, OLD, PPQ, ticks, MORE


def excerpt(archive):
    assert sha256(archive.read_bytes()).hexdigest()==MORE['corelli']
    with ZipFile(archive) as z:
        fn, = [n for n in z.namelist() if n.endswith('op01n08c.notes.tsv')]
        hf = fn.replace('/notes/','/harmonies/').replace('.notes.','.harmonies.')
        tones = z.read(fn)
        labels = {ticks(r['quarterbeats_all_endings']):(r['chord'],r['cadence'])
                  for r in table(z.read(hf))}
    assert [labels[i*PPQ] for i in (20,26,27)]==[('i','PAC'),('V','HC'),('v','')]
    counts = Counter()
    low, voices, _ = dcml(tones,'corelli',counts)
    assert len(voices)==2
    events = {}
    for key,notes in {**voices,'continuo':low}.items():
        xs = [(n.on/PPQ,n.end/PPQ,n.midi) for n in notes if n.on<29*PPQ and n.end>10*PPQ]
        assert xs and all(10<=a<b<=29 for a,b,m in xs)
        events[key] = xs
    def sounding(q):
        return sorted(m for ns in events.values() for a,b,m in ns if a<=q<b)
    assert sounding(20)==[48,72,72] and sounding(26)==[55,71,79] and sounding(27)==[43,79,82]
    assert [m for a,b,m in events['staff1.voice1'] if 24<=a<=26]==[72,74,72,71]
    assert [m for a,b,m in events['staff2.voice1'] if 25<=a<=26]==[77,79]
    return events


def run(dst, archive):
    notes = excerpt(archive)
    dst.mkdir(parents=True,exist_ok=False)
    prepare()
    from instrument import render as r
    assert (r.HERE/'samples.json').read_bytes()==(BANK/'samples.json').read_bytes()
    r.HERE=BANK
    # Separate tracks for two violins. Keep coincident unisons on both tracks.
    tracks = {k:[[a-10+LEAD,b-10+LEAD-.022,idx,m] for a,b,m in ns]
              for idx,(k,ns) in enumerate(notes.items())}
    size = r.frames(19+1.8)
    mix = audio([note for v in tracks.values() for note in v],size)
    loud,peak = r.meter(mix)
    gain = 10**(min(-19.8-loud,-2.4-peak)/20)
    results = {'parts_in_quarters':notes,'seconds':{'i':10.13,'V':16.13,'v':17.13},
               'full':save(dst/'corelli',mix*gain)}
    for k,v in tracks.items():
        results[k] = save(dst/k.replace('.','-'),audio(v,size)*gain)
    (dst/'passage.json').write_text(json.dumps(results,indent=1)+'\n')
    print(results['full'])


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--out',type=Path,required=True)
    cli.add_argument('--archive',type=Path,default=OLD/'round-006/sources/corelli.zip')
    args=cli.parse_args()
    run(args.out.resolve(),args.archive.resolve())
