"""Source identity and observation-only common inputs."""
from pathlib import Path
from hashlib import sha256
import json,sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'local/round030/power'
PINS={
    'pretrain/round025/returns/measurements.json':'4f4598d17b13e925a3e5ba002703e89701075a30097f38d7d733072f4a0c0b7a',
    'pretrain/round026/sequence/stream26.py':'3039a43cc1e2b811d46e6ae5615d280604bec5b0484c70587d1ac025915983ae',
    'pretrain/round026/sequence/results.json':'b65367986f29e340028379f17cb15a18a79634acce7c7f15952601b45804610c',
    'pretrain/round026/pace/pace.py':'5f1724ff73496b757fb0978c7a301f181fbd7fcca22b892baf5481f6922b6d7f',
    'pretrain/round027/earlier/cue27.py':'048795ede971c75e6ea055687f15109e654d9288858ec71ae41a92609589bb3f',
    'pretrain/round027/earlier/results.json':'01a24d650cb7eb682635f15dbc33ccd5a9ccded371171934f21cc58303157a85',
    'local/round027/earlier/pairs.json':'839c9b17c2f6ff9109e5edf107681013aeb36ed6bf1edb50adfd54b0e41f3315',
    'local/round027/player-649a11f52f6e/r027/manifest.json':'f68801bb8d232f8f3782417deda3c9dd82f798d339ea88d51a1268694a7aaf5b',
    'local/round027/player-649a11f52f6e/r027/state.bin':'99cb8e752b55fc350919b3db5e52866789084e945d3aac3bb72354ef05018159'}
for path,pin in PINS.items():
    assert sha256((ROOT/path).read_bytes()).hexdigest()==pin,path
sys.path.insert(0,str(ROOT/'pretrain/round027/earlier'))
import cue27 as cue
cue.start()
from r027 import memory27 as net


def write(p,obj):
    p.write_text(json.dumps(obj,indent=1,allow_nan=False,default=lambda v:v.item())+'\n')
