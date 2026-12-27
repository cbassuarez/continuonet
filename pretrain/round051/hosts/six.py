"""Post hoc diagnostic of equal-quarter bass motion from the R050 contrast screen."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import probe as p

def tasks():
    assert p.sha(p.PRE/'round050/contrast/screen.py')=='4585781c7433c44dce71b2603fdc43621b1be5f7be77f81aa247a4d020ac4fa0'
    grids=p.read(p.PRE/'round050/contrast/results.json')['exercises'][:2]
    for k,text in enumerate(grids):
        for meter in ('3/4','6/8'):
            for seed in range(50101,50106):
                for passes in (2,3):
                    yield f'six-{k}-{meter[0]}-{seed}-{passes}',dict(text=text,meter=meter,seed=seed,bpm=80,
                        passes=passes,finish='C3*3',instrument='harpsichord',timing='micro',
                        key='C',florid=1,school='continuo')
if __name__=='__main__':
    p.begin()
    for name,cfg in tasks():
        try:r,_=p.observe(cfg)
        except p.reader.NoReading as e:r=dict(error=str(e)[:480])
        (p.OUT/f'{name}.json').write_text(p.dump(dict(r,id=name,cfg=cfg))+'\n')
