"""Original short bass lines with an identical two-attack preview on either arm."""
from pathlib import Path
import hashlib,json
HERE=Path(__file__).resolve().parent
LINES=[
 ('arc','C','2/2',68,'C3 D3 F3 E3:6'),
 ('fall','Dm','4/4',72,'F3:6 E3:6 D3 A2'),
 ('answer','G','2/2',72,'G2 A2 D3 B2:6'),
 ('neighbor','Am','4/4',66,'A2 B2:6 A2 E3'),
 ('turn','F','3/4',78,'A2:6*2 Bb2 | G2*2 C3'),
 ('rise','Gm','3/4',84,'G2*2 C3 | Bb2:6*2 D3'),
 ('separate','C','3/4',89,'E3:6 D3*2 | F2 G2*2'),
 ('thirds','Dm','3/4',88,'D3 F3*2 | G2 A2*2'),
]
def cases():
    for j,(name,key,meter,bpm,text) in enumerate(LINES):
        tok=text.replace('|',' ').split()
        assert len(tok)==4
        for seed in range(30101+6*j,30107+6*j):
            for board in ('harpsichord','organ'):
                cfg=dict(text=text,key=key,meter=meter,bpm=bpm,school='continuo',instrument=board,
                     seed=seed,passes=1,finish=' '.join(tok[:2]),timing='micro',closing='key',florid=1)
                yield dict(design=name,cfg=cfg,k=1,keep=4)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

if __name__=='__main__':
    data=dict(inputs={n:digest(HERE/n) for n in ('PLAN.md','panel.py')},
              archive='a3a2707f420df4f054987fc72766dd832c169a9979e14e06e9b3b9b03a1c64f8',
              manifest='dafad5717f3d493f7b77c422ce32a0fa9d5162802e2232da9415feca7e2a1c61',
              modes=['held_up','held_down','crush','passing','alternate'],cases=list(cases()))
    target=HERE/'frozen.json'
    target.write_text(json.dumps(data,sort_keys=True,separators=(',',':'))+'\n')
    print(len(data['cases']),digest(target))
