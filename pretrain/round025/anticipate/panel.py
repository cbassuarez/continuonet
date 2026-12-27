"""Fixed original score probes. One source design per row, not per draw."""
from itertools import product

FRESH=(
    # Alternating full and partial bars. The sixth rises an octave into the close.
    ('upper','Dm','2/4','D3*2 | F3:6 G3 | A2:#*2 | D3 C3 | G2:6*2 | Bb3:763*2 | A3:',2),
    # Weak first bass, moving third and a long approach in three.
    ('lower','Am','3/4','A2 E3:#*2 | A2*3 | G3 F3:6*2 | D3:6*3 | F2:763*3 | E2:',3),
    # The last preparation lies in a lower octave than the descending bass.
    ('wide','Gm','4/4','G2*2 Bb2:6*2 | C3 D3:# G2*2 | F2*2 C2:6*2 | Eb3:763*4 | D3:',4),
    # One bar contains both terminal harmonies, with a different earlier approach.
    ('split','Fm','6/8','F2*3 | Ab2:6*1.5 C3:n3*1.5 | F3*1.5 Eb3*1.5 | Bb2:6*3 | Db3:763*1.5 C3:',1.5),
    # Interior repeated bass and a compact two-beat close.
    ('repeat','Cm','2/4','C3 F2 | G2:n3*2 | C3*2 | Bb2*2 | Bb2 F3:6 | Ab3:763*2 | G3:',2),
    # Split figures earlier in the statement, held terminal bass.
    ('prepared','Em','2/4','E3*2 | B2:4-#*2 | E3 D3 | A3:6*2 | C3:763*2 | B2:',2),
)
DRAWS=((26871,86,'santamaria'),(26894,112,'diruta'),(25636,106,'diruta'))
INSTRUMENTS=('harpsichord','organ')
DEGREES=('V','v')


def requests():
    for name,key,meter,body,length in FRESH:
        for (seed,bpm,school),degree,instrument in product(DRAWS,DEGREES,INSTRUMENTS):
            figures='853' if degree=='v' else '85n3' if key in ('Fm','Cm') else '85#3'
            cfg=dict(key=key,meter=meter,bpm=bpm,school=school,seed=seed,
                     instrument=instrument,text=body+figures+'*'+str(length),timing='micro',florid=1)
            yield name,degree,cfg
