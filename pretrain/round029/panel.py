"""Original exercises and the two user-specified harmonic readings."""
from pathlib import Path
from hashlib import sha256
import json
HERE=Path(__file__).resolve().parent
SCORES=[
 ('up','C','3/4',80,'C3*2 E3:6 | F3*2 D3:6 | E3:6 G2*2','C3*3'),
 ('turn','Gm','6/8',86,'G2*1.5 Bb2:6*1.5 | C3*1.5 A2:6*1.5 | D3:#*3','G2*3'),
 ('down','Dm','2/4',96,'D3 C3:6 | Bb2:6 G2 | E2:6 A2:#','D3*2'),
 ('far','F','4/4',82,'A3:6*2 F3 C3 | Bb2*2 C3*2','F2*4'),
 ('major','Cm','4/4',76,'C3*2 F2:6*2 | Ab2:763*2 G2:85n3*2','C3*4'),
 ('minor','Cm','4/4',76,'C3*2 F2:6*2 | Ab2:763*2 G2:853*2','C3*4')]
def panel():
    for name,key,meter,bpm,text,finish in SCORES:
        for board in ('harpsichord','organ'):
            for j,school in enumerate(('continuo','couperin','diruta','santamaria')):
                seed=291000+100*[r[0] for r in SCORES].index(name)+10*int(board=='organ')+j
                cfg=dict(text=text,key=key,meter=meter,bpm=bpm,timing='micro',closing='key',
                         instrument=board,school=school,florid=1)
                preview=' '.join(text.replace('|',' ').split()[:2])
                yield dict(name=name,width=len(text.replace('|',' ').split()),
                           jobs=[dict(cfg,passes=1,seed=seed+1000*k,finish=preview if k<2 else finish)
                                 for k in range(3)])
if __name__=='__main__':
    f=dict(cases=list(panel()),inputs={n:sha256((HERE/n).read_bytes()).hexdigest() for n in ('PLAN.md','panel.py')})
    (HERE/'frozen.json').write_text(json.dumps(f,indent=1)+'\n')
