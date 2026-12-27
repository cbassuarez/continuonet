import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from designs import *
from evaluate import run

MORE=(
   ('half','C','2/4','C3 B2:6 | A2 F2 | D3 G2 | C3 E3 | F3 D3 | G2*2 | C3*2',28012),
   ('arrival','Dm','2/4','D2 F2:6 | G2 Bb2 | G3 A2:# | D2 F2:6 | A2 D3 | G3 A3:# | D3*2',28020),
   ('new','C','3/4','C3*2 E3:6 | A3*2 F3 | G2*2 D3 | C3*2 G3 | A3 F3*2 | D3*2 G2 | C3*3',28073),
   ('entry','C','6/8','C3*1.5 E3*1.5 | F2*1.5 G2*1.5 | E2:6*1.5 D3*1.5 | C3*1.5 A2*1.5 | F2*1.5 G2*1.5 | C3*3',28088),
   ('plain','G','2/4','G3 B3 | A3 F#3:6 | D3 A2 | G3 D3 | B2 G2 | A2 D3 | G3*2',27106),
   ('lower','Am','4/4','A2*2 C3 D3 | F3 D3 E2:#*2 | A3*2 G3 F3 | D3*2 E3:#*2 | A2*4',27109),
   ('step','F','4/4','F2*2 G2 A2 | Bb2 G2 C3*2 | F3 D3 Bb2*2 | G2*2 C3*2 | F2*4',27326),
   ('below','Em','3/4','E3 G3 B3 | C4 A3 B2:# | E2 B2*2 | C3*2 B2:# | E3*3',27334),
)


def cases():
    original=freeze()
    assert original==json.loads((HERE/'frozen.json').read_bytes())
    seen=set()
    items=[]
    for j,(name,key,meter,text,seed) in enumerate(MORE):
        shape=relative(key,meter,text)
        assert shape not in seen
        seen.add(shape)
        for k in range(3):
            cfg=dict(key=key,text=text,meter=meter,clauses=[6],bpm=(108,86,95)[k],seed=[seed,28400+2*j,28401+2*j][k],
                      instrument=('organ','harpsichord')[(j+k)%2],school=('couperin','diruta','continuo')[k],
                      timing='micro',florid=(.25,0,1)[k])
            items.append(dict(group='additional',name=name,cfg=cfg))
    return dict(previous=digest(HERE/'frozen.json'),code=digest(HERE/'clauses.py'),plan=digest(HERE/'CLAUSES.md'),
                items=items)


if __name__=='__main__':
    path=HERE/'additional.json'
    if sys.argv[1]=='freeze':
        save(path,cases())
    else:
        assert cases()==json.loads(path.read_bytes())
        run(cases()['items'],'clauses',digest(path))
