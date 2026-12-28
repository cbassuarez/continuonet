"""Run from the downloaded model repository with Python 3.14 and NumPy 2.4.2."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

EXAMPLE = """
import hashlib, json, os, sys
sys.path.insert(0,os.getcwd())
import reader
take = reader.chains(text="C3*4 | F3*4 | G3*4 | C3*4", key="C",
                     meter="4/4", bpm=84, passes=1, instrument="harpsichord", seed=71102)
midi = reader.verified24(take)
performance = reader.performance(take)
print(json.dumps(dict(contacts=len(performance["contacts"]),midi=hashlib.sha256(midi).hexdigest())))
"""


def smoke(archive):
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(archive) as z:
            if any(n.startswith('/') or '..' in Path(n).parts for n in z.namelist()):
                raise ValueError('Unsafe path')
            z.extractall(tmp)
        return json.loads(subprocess.check_output([sys.executable,'-IB','-c',EXAMPLE],cwd=tmp))


if __name__=='__main__':
    root=Path(__file__).resolve().parent
    archive=root/'player.zip'
    expected=json.loads((root/'evaluation.json').read_bytes())
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=expected['archive']:
        raise ValueError('Unexpected archive')
    result=smoke(archive)
    if result!=expected['example']:
        raise ValueError(f'Different performance: {result}')
    print(result['contacts'],result['midi'])
