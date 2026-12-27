"""Original exercises and sealed R027 references only."""
from hashlib import sha256
from pathlib import Path
from collections import Counter
from unittest.mock import patch
import json
import os
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SOURCE=ROOT/'pretrain/round027/travel'
PIN='649a11f52f6eb9f6d304d621b52d689af5116556815cbc9f11869904e0be3a48'
P=ROOT/'local/round027/player-649a11f52f6e'
OUT=ROOT/'local/round028/hand'


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def save(path,obj):
    path.write_text(json.dumps(obj,indent=1,allow_nan=False,sort_keys=True)+'\n')


def check():
    manifest=json.loads((P/'r027/manifest.json').read_bytes())
    assert manifest['sha256']==PIN
    assert all(digest(P/k)==v for k,v in manifest['files'].items())
    assert digest(SOURCE/'confirmed.json')=='94a2e3ad18ded85a105070b68b08bcf5bf8d72118cdc155aa4f8ec098067e1aa'


def previous():
    raw=json.loads((SOURCE/'confirmed.json').read_bytes())
    return [dict(group=g,**d) for g in ('pilot','fresh','controls') for d in raw[g]]


os.chdir(P)
sys.path[:0]=[str(P),str(HERE)]
from r024 import ledger24,phrasing24
from r024.physical import physical24
from r026.binds import binds26
import reader,keyaudit,legacy06,substitution15
