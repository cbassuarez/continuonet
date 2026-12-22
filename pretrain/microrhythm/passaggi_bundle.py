"""Private, portable five-source study. Preserve relative paths and verify all members."""
from zipfile import ZipFile,ZIP_DEFLATED
from pathlib import Path
import hashlib,json,subprocess,sys
from tempfile import TemporaryDirectory
from passaggi import OUT,save

SRC=Path(__file__).resolve().parent
BASE=SRC.parents[1]


def bundle():
    paths=[SRC/f for f in ('passaggi.py','closing_roles.py','ganassi_examples.py')]
    paths+=[OUT/f for f in ('rules-model.json','rules-fit.json','replay.json','anthology/index.html',
                              'anthology/lines.json','context/decisions.json')]
    paths+=list((OUT/'anthology/audio').glob('*.mp3'))
    paths+=[p for p in (OUT/'books').rglob('*') if p.is_file() and p.name!='README.md' or
            p.name=='README.md' and p.parent!=OUT/'books']
    archive=OUT/'Five-books-and-model.zip'
    with ZipFile(archive,'w',compression=ZIP_DEFLATED,compresslevel=2) as z:
        z.writestr('README.md','''# Five books and two repertoires

Extract the folder and open [the listening anthology](local/rhythm/micro-09/anthology/index.html). All 65 transcriptions link to the local PDFs. The edition notes are alongside the scans. The selection supplies 42 closing examples and 23 other divisions. The measured sound is a demonstration on a sampled keyboard. Written note proportions supply no measured tempo, clock, or instruction to decorate a particular close.

From this folder run the following commands with Python 3.10 or later. The first rebuilds the tables. The second tests a rising semitone as a cadence and as an ordinary division. The model holds the passage rhythm scores out of ranking after a shuffle check. Keep the printed ratios. See the author holdouts in [rules-fit.json](local/rhythm/micro-09/rules-fit.json) and the separate versus mixed comparisons in [replay.json](local/rhythm/micro-09/replay.json). The latter also indexes later contextual readings available separately in the full project.

    python3 -B pretrain/microrhythm/passaggi.py
    python3 -B pretrain/microrhythm/closing_roles.py

An application can import options from closing_roles. Use options('close', 74, -1, 60/72) or options('division', 74, -1, 60/72) for D5 approached from C♯ with one beat at 72. Pitch mapping assumes an ascending minor scale. Reserve the entire path including after, or skip that choice. The actual hands, key, written bass and resolution still require checking by the player.
''')
        for p in sorted(paths):z.write(p,p.relative_to(BASE))
    with TemporaryDirectory() as tmp, ZipFile(archive) as z:
        assert z.testzip() is None and len(set(z.namelist()))==len(z.namelist())
        z.extractall(tmp)
        for mod in ('passaggi','closing_roles'):
            subprocess.run([sys.executable,'-B',f'pretrain/microrhythm/{mod}.py'],cwd=tmp,check=True,stdout=subprocess.DEVNULL)
        for name in ['rules-fit.json','rules-model.json','context/decisions.json']:
            assert (Path(tmp)/OUT.relative_to(BASE)/name).read_bytes()==(OUT/name).read_bytes()
        print(len(z.namelist()),'files, verified standalone refit')
    def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
    media=sorted(p for p in OUT.rglob('*.mp3') if 'exploratory' not in p.parts)
    assert len(media)==87
    def verify(path):
        sub=subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(path),'-f','null','-'],capture_output=True)
        assert not sub.returncode and not sub.stderr,path
    for path in media:verify(path)
    stamps={}
    for f in [archive,*media,*paths,*SRC.glob('clausula*.py'),SRC/'compound_study.py',SRC/'passaggi_check.py',
              SRC/'passaggi_ear.py',OUT/'model.json',OUT/'fit.json',OUT/'controls/audit.json',OUT/'full.mid',
              OUT/'listen.html',OUT/'index.html',OUT/'live/summary.json']:
        stamps[str(f.relative_to(BASE))]=digest(f)
    save(OUT/'checksums.json',stamps)
    print('Verified',len(media),'MP3 files',archive.stat().st_size)


if __name__=='__main__':bundle()
