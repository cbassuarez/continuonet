import os, sys, json, zipfile, hashlib
from pathlib import Path
for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[name] = '1'
import numpy as np
D = Path(__file__).resolve().parent
P = D.parents[1] / Path('local/round165/player-87834deebbb4')
ZIP = P.with_suffix('.zip')
MODEL = 'models/reinforced.npz'
def digest(x): return hashlib.sha256(x).hexdigest()
assert digest(ZIP.read_bytes()) == '148e2c6cee226f148d0ed897449a0a308776179058c7251424d779447c817c7e'
with zipfile.ZipFile(ZIP) as z:
    files = json.loads(z.read('r165/manifest.json'))['files']
    assert all((P / f).read_bytes() == z.read(f) and digest(z.read(f)) == h for f,h in files.items())
assert files[MODEL]=='e6e556a24e4989632d73913350325c99e038c456634dae2a41345e789ba19f00'
os.chdir(P)
sys.path.insert(0,str(P))
import reader, play, keyaudit
stock = play.selected()
native_choose = play.choose
def control():
    return dict(key='C', meter='3/4', text='C3*2 E3:6*1 | A2*3 | D3*1 G3*2 | C3*3', seed=635912, passes=1,
        instrument='harpsichord', school='continuo', bpm=74, style='air', timing='micro', closing='key', florid=.75)
