"""Build a local MIDI replay archive and run its self-tests outside the checkout."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

from perform_study import HERE, ROOT

PARENT = '7637ff22cd27ef65943e7f8ed4a32771a696af39'


def build(path):
    raw = subprocess.check_output(['git', 'archive', '--format=zip', PARENT, 'player'], cwd=ROOT)
    path.parent.mkdir(exist_ok=True, parents=True)
    with zipfile.ZipFile(io.BytesIO(raw)) as src, zipfile.ZipFile(path, 'x') as dst:
        def put(name, content):
            info = zipfile.ZipInfo('Continuo-Specials/'+name, date_time=(2026,12,22,0,0,0))
            dst.writestr(info, content, compress_type=zipfile.ZIP_DEFLATED)

        for f in src.namelist():
            if not f.endswith('/'):
                put(f, src.read(f))
        for f in sorted(HERE.rglob('*')):
            if f.is_file() and not f.is_symlink() and f.suffix in ('.json','.md','.py'):
                put(f.relative_to(ROOT).as_posix(), f.read_bytes())
        put('README.md', ('# Continuo · S01\n\nRead [the study and usage guide](pretrain/specials/README.md). '
                         'Python 3.14 with [NumPy](player/requirements.txt) suffices for standalone playback. '
                         'This archive contains the reference player at `'+PARENT+'` and the optional study. '
                         'MR06, raw corpora, sample files and listening sessions remain private. '
                         'See [source terms](player/SOURCES.md).\n').encode())
    print('SHA-256',sha256(path.read_bytes()).hexdigest(),flush=True)


def verify(path):
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(path) as src:
        assert not src.testzip()
        src.extractall(tmp)
        base = Path(tmp)/'Continuo-Specials'
        assert not (base/'local').exists()
        for script in ('pretrain/specials/check.py','pretrain/specials/left/check.py',
                       'player/check_chains.py','player/check_reader.py'):
            f = base/script
            subprocess.run([sys.executable,'-E','-s','-B',f.name], cwd=f.parent,check=True)
        # Exercise the public caller with an unwritten minor arrival.
        cmd = """from pretrain.specials.perform_study import perform
p = perform('C3:53*2 Ab2:763*2 | G2*4',key='Cm',bpm=70,seed=813,meter=4,landings={2:'v'})
assert p['cadential']['tonus'][0]['connected']==[[67,67],[72,70],[77,74]]
"""
        subprocess.run([sys.executable,'-E','-s','-B','-c',cmd],cwd=base,check=True)
        print('Passed clean MIDI replay including isolated child.')


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('path',type=Path)
    cli.add_argument('--verify-only', action='store_true')
    args = cli.parse_args()
    if not args.verify_only:
        build(args.path)
    verify(args.path)
