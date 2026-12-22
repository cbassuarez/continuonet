"""Standalone data adapter for the exact R009 optimizer."""
import gzip
import hashlib
import json
from pathlib import Path
import sys
import os

HERE = Path(__file__).resolve().parent
PLAYER = HERE.parents[1] / 'player'
sys.path.insert(0, str(PLAYER))
INDEX = json.loads((HERE / 'inputs.json').read_bytes())
DATA = Path(os.getenv('CONTINUO_REENTRY_DATA', HERE / 'data')).resolve()
OUT = Path(os.getenv('CONTINUO_REENTRY_RESULTS', HERE / 'fits')).resolve()

def read(path):
    name = Path(path).name
    if name not in INDEX:
        raise KeyError('Unknown study file ' + name)
    return json.loads(gzip.decompress((DATA / name).read_bytes()))

def check(stage):
    if stage != 'before-fit':
        raise ValueError(stage)
    for name, expected in INDEX.items():
        path = DATA / name
        if not path.is_file():
            raise SystemExit(f'Requires prepared features in {DATA}. See pretrain/reentry/README.md.')
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError('Input does not match the study ' + name)
    if OUT == PLAYER or OUT.is_relative_to(PLAYER):
        raise ValueError('Choose a fit destination outside player')
    OUT.mkdir(parents=True, exist_ok=True)

def write(path, value):
    if Path(path).name != path:
        raise ValueError(path)
    data = (json.dumps(value, indent=1, ensure_ascii=False, allow_nan=False) + '\n').encode()
    dest = OUT / path
    if dest.exists():
        if dest.read_bytes() != data:
            raise FileExistsError(dest)
    else:
        with dest.open('xb') as fd:
            fd.write(data)
