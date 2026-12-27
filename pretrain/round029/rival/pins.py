"""Frozen panel, player and retry identities. No dependency on planner observations."""
from hashlib import sha256
from pathlib import Path
import json

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'local/round029/rival'
SEAL=OUT.parent/'player-1d47a3183c3d'
PANEL=HERE.parent/'verify.json'
PINS={'panel':'3227474fffd92c927be0ce93667a839c874e5a32fb4fe131cc17ddd800d981cd',
      'archive':'a3a2707f420df4f054987fc72766dd832c169a9979e14e06e9b3b9b03a1c64f8',
      'manifest':'dafad5717f3d493f7b77c422ce32a0fa9d5162802e2232da9415feca7e2a1c61'}


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def check():
    for name,p in zip(('panel','archive','manifest'),(PANEL,SEAL.with_suffix('.zip'),SEAL/'r029/manifest.json')):
        assert digest(p)==PINS[name],name
    data=json.loads(PANEL.read_bytes())
    for n,v in data['inputs'].items():
        assert digest(PANEL.parent/n)==v,n
    for n,v in json.loads((SEAL/'r029/manifest.json').read_bytes())['files'].items():
        assert digest(SEAL/n)==v,n
    cases=data['cases']
    assert len(cases)==48 and all(len(c['jobs'])==3 for c in cases)
    return cases


def seed(i,n,a):
    return 1000000+int(sha256(f'R029.rival.v1|{i}|{n}|{a}'.encode('ascii')).hexdigest()[:7],16)


def schedule(cases):
    choices=[[[job['seed']]+([seed(i,n,1),seed(i,n,2)] if n else [])
              for n,job in enumerate(case['jobs'])] for i,case in enumerate(cases)]
    all_seeds=[s for chain in choices for job in chain for s in job]
    assert len(set(all_seeds))==len(all_seeds)==336
    return choices


def save(path,data):
    path.write_text(json.dumps(data,indent=1,allow_nan=False,default=lambda x:x.item())+'\n')


if __name__=='__main__':
    save(HERE/'seeds.json',dict(pins=PINS,plan=digest(HERE/'PLAN.md'),schedule=schedule(check())))
