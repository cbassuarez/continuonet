"""All figures are the user's harmonic test or new exercises."""
from hashlib import sha256
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PILOT=('Cm','4/4','C3*2 F2:6*2 | Ab2:763*2 G2:85{}3*2','C3*4',76,'n',3)
LINES=[
 ('Dm','3/4','D3*2 G2:6 | Bb2:763 A2:85{}3*2','D3*3',78,'#',2),
 ('Fm','6/8','F2*1.5 Ab2:6*1.5 | Db3:763*1.5 C3:85{}3*1.5','F2*3',71,'n',3),
 ('Bm','2/4','B2 A2 | E3:6*2 | G2:763*2 | F#2:85{}3*2','B2*2',99,'#',2),
 ('Am','4/4','A2*2 C3:6 D3 | F3:763*2 E3:85{}3*2','',86,'#',3),
]
def panel(pilot=False):
    for j,(key,meter,text,finish,bpm,alter,passes) in enumerate([PILOT] if pilot else LINES):
        for instrument in ('harpsichord','organ'):
            for i,seed in enumerate(range(71102,71106) if pilot else range(28001,28007)):
                school='continuo' if pilot else ('continuo','diruta','santamaria','couperin')[(i+j)%4]
                for degree in ('V','v'):
                    cfg=dict(text=text.format(alter if degree=='V' else ''),passes=passes,
                             key=key,instrument=instrument,seed=seed,school=school,bpm=bpm,meter=meter,timing='micro')
                    if finish:
                        cfg['finish']=finish
                    yield dict(design=key,degree=degree,cfg=cfg)
def digest(v):
    return sha256(json.dumps(v,sort_keys=True,separators=(',',':'),default=lambda a:a.item()).encode()).hexdigest()
if __name__=='__main__':
    locked=dict(module=sha256((HERE/'ground28.py').read_bytes()).hexdigest(),
                hand=sha256((HERE/'hand/hand28.py').read_bytes()).hexdigest(),
                plan=sha256((HERE/'PLAN.md').read_bytes()).hexdigest(),
                pilot=list(panel(True)),test=list(panel()))
    (HERE/'frozen.json').write_text(json.dumps(locked,indent=1)+'\n')
