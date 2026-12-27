"""Pinned previous reports, comparison measurements and explicit exclusions."""
import json,sys,os
from pathlib import Path
from hashlib import sha256

def sha(b):return sha256(b).hexdigest()
def load(x):return json.loads(x.read_bytes())

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
LOCAL=ROOT/'local/round044/guard'
REF=LOCAL/'exclusions.json'
Q=ROOT/'pretrain/round043'
SOURCE=ROOT/'local/round043'
R043=SOURCE/'player-5e8929a885f9'
PINS={Q/'guard/check.py':'48639557714f9c8ba957ec66fdd0d148e7400120164243628148db752b9b0de6',
      Q/'guard/run.py':'14155940312232749c87084075d1ecb78441efe5b5d2b3f7dddafc14fdf5bcf3',
      Q/'transfer/panel.json':'c08a84695a47af5f30768e73b004c9207fb587855f9910b31294430297a5e69a',
      SOURCE/'transfer/player-9dbbd899f0ff.json':'a6ea95c6c400ae78b7a44fd9b8afee07f958a896472d79d02026ee5c8c0ee0fa',
      SOURCE/'transfer/player-5e8929a885f9.json':'5274c6a4e195947ecb8774303fa909e138cd655c10cc71e85369bb7f499129d4',
      SOURCE/'guard/5e8929a885f9-all.json':'f758a4028a38a6b35a9da138b057cda33419ace8ca93593575445997a022f993'}
for name,pin in PINS.items():assert sha(name.read_bytes())==pin
sys.path.insert(0,str(Q/'guard'))
import check as prior
import run as oldguard
CASES=load(Q/'transfer/panel.json')
OLD=load(SOURCE/'transfer/player-9dbbd899f0ff.json')['results']
CURRENT=load(SOURCE/'transfer/player-5e8929a885f9.json')['results']
GUARDS=load(SOURCE/'guard/5e8929a885f9-all.json')['results']
TARGETS=[74,90,92,72]


def enter(path):
    assert sys.dont_write_bytecode and __debug__
    player=Path(path).resolve()
    m=load(player/('r043' if player==R043 else 'r044')/'manifest.json')
    assert m['sha256']==sha(json.dumps(m['files'],sort_keys=True).encode())
    for rel,h in m['files'].items():assert sha((player/rel).read_bytes())==h
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader
    assert Path(reader.__file__).parent==player
    return m['sha256']


def options():
    cfg=CASES[74]['cfg']
    for tag,extra in dict(study=dict(study={'mode':'cadence'}),answer=dict(answer=19),
            off=dict(anticipate=False),marked=dict(clauses=[10]),breath=dict(breath=True),
            echo=dict(repeat={'event':11,'lag':8,'hide':True}),upper=dict(upper='meter'),
            stroke=dict(stroke={'event':1,'mode':'held_up'}),recall=dict(
               continuation={'recall':{'event':1,'lag':8,'mode':'full'}}),
            projected=dict(continuation={},projection=prior.proof.projection(1)),
            preview=dict(continuation={'keep':18}),split=dict(continuation={'keep':19}),
            retained=dict(continuation={'keep':20})).items():
        yield tag,dict(cfg,**extra)


def baseline():
    seal=enter(R043)
    LOCAL.mkdir(parents=True,exist_ok=True)
    records={}
    for name,cfg in options():
        oldguard.reset()
        row,=prior.chain('explicit-'+name,[cfg])
        oldguard.reset()
        records[name]=row
        print(name,row.get('midi','')[:10],row.get('mode'),row.get('reason'),flush=True)
    REF.write_text(json.dumps(dict(seal=seal,script=sha(Path(__file__).read_bytes()),records=records),indent=1)+'\n')


if __name__=='__main__':baseline()
