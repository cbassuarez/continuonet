"""Freeze further newly written exercises before reading any outcomes."""
import json
from hashlib import sha256
from pathlib import Path
HERE=Path(__file__).resolve().parent
designs=[
 ('Gm','3/4','G2 C3:6 D3 | Eb3:763 D3:85{}3*2','G2*3',77,'#',2),
 ('Cm','6/8','C3*1.5 Eb3:6*1.5 | F3:6*1.5 Ab2:763*1.5 | G2:85{}3*3','C3*3',85,'n',2),
 ('Em','4/4','E3*2 B2:6 C3:6 | C3:763*2 B2:85{}3*2','E3*4',90,'#',3),
 ('Dm','2/4','D3*2 | F3:6 E3:6 | G2:6 Bb2:763 | A2:85{}3*2','D3*2',82,'#',2)]
def cases():
    for j,(key,meter,text,finish,bpm,alter,passes) in enumerate(designs):
        for instrument in ('harpsichord','organ'):
            for seed in range(28601,28607):
                school=('santamaria','couperin','continuo','diruta')[(j+seed)%4]
                for degree in ('V','v'):
                    yield dict(design=key,degree=degree,cfg=dict(text=text.format(alter if degree=='V' else ''),
                          passes=passes,key=key,instrument=instrument,seed=seed,school=school,bpm=bpm,meter=meter,
                          timing='micro',finish=finish))
if __name__=='__main__':
    files={k:sha256((HERE/k).read_bytes()).hexdigest() for k in ('CONFIRM.md','offer.py','confirm.py','designs.py')}
    (HERE/'frozen.json').write_text(json.dumps(dict(cases=list(cases()),files=files),indent=1)+'\n')
