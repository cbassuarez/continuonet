"""Original inputs, no reported case. Pair settings within each ground."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from compound169 import case
def examples(label):
    if label in ('range','reserve'):
        lows=(
           ('C','C3 F3 E3:6 A2 D3 G2 B2:6 C3 F3 G2 C3'),
           ('Em','E3 B2:# G2 A2 D3 G2 F#2:6 E3 C3 B2:# E3'),
           ('Bb','Bb2 E3:6 F3 D3:6 G2 Eb3 C3 F3 Bb2'),
           ('Gm','G2 Bb2 C3 D3:# G2 Eb3 F3 Bb2 A2:6 D3:# G2'),
           ('G','G2 A2 D3 B2:6 C3 E3 D3 F#2:6 G2'),
           ('Cm','C3 F3 D3:6 G2:n3 C3 Bb2 Eb3 Ab2 G2:n3 C3'))
        if label=='reserve':
            lows=(
              ('A','A2 E3 C#3:6 F#2 B2 D3 E3 A2'),
              ('F','F2 C3 Bb2 A2:6 D3 G2 C3 F2 G2 C3 F2'),
              ('Bm','B2 D3 F#2:# G2 A2 D3 E3 C#3:6 F#2:# B2'),
              ('D','D3 C#3:6 D3 F#2:6 G2 B2 E3 A2 F#2:6 A2 D3'),
              ('G','G2 D3 B2:6 A2 C3 D3 E3 F#3:6 G2'),
              ('Am','A2 D3 G2 C3 E3:# A2 F3 D3 E3:# A2'))
        off=1390300 if label=='range' else 1390700
        for j,(key,bass)in enumerate(lows):
            for rep in range(12):
                for name in ('chaconne','passacaille'):
                    yield f'{key}-{rep}-{name}',case(off+20*j+rep,meter='3/4',key=key,bass=bass,style=name,
                        bpm=(92,103,116,128)[rep%4],timing=('micro','inegal','auto')[rep%3],
                        f=1 if rep%4 in (1,2) else .75 if rep<8 else .5,
                        school=('continuo','couperin','diruta')[rep//4])
    else:raise KeyError(label)
