"""Newly written bass exercises. The restricted draw asks about opportunity, not natural prevalence."""
import numpy as np
from panel104 import continued
materials=(
 ('ground-D','D3*3 | A2:#*3 | Bb2*3 | F3*3 | G3:6*3 | D3*3 | Bb2:6*3 | A2:#*3','Dm','3/4','passacaille'),
 ('stride','F3*2 A2:6*2 | Bb2*2 D3:6*2 | C3*2 E3:6*2 | F3*2 Bb2*2 | C3*2 F2*2','F','4/4','air'),
 ('pair','A2*3 E3*3 | F#3:6*3 C#3:6*3 | D3*3 B2:6*3 | E3*3 A2*3','A','6/4','sicilienne'),
 ('long-G','G2*3 | B2:6*3 | C3*3 | G3*3 | E3:6*3 | A2*3 | D3*3 | G2*3','G','3/4','chaconne'),
 ('ground-A','A3*3 | E3:#*3 | F3*3 | C3*3 | D3*3 | F3:6*3 | E3:#*3 | A2*3','Am','6/8','sicilienne'),
 ('triple','C3*2 E3:6*4 | F3*2 A2:6*4 | G2*2 B2:6*4 | C3*2 E3:6*4 | F3*2 D3*4 | G2*2 C3*4','C','3/2','chaconne'),
 ('return','Eb3*3 | C3*3 | F3*3 | D3:6*3 | Eb3*3 | C3*3 | Ab2*3 | Bb2*3 | Eb3*3','Eb','3/4','passacaille'),
 ('halt','E3*2 A2*2 | D3*2 G2*2 | C3*2 A2*2 | B2:#*4 | E3*2 C3*2 | A2*2 F#3:6*2 | B2:#*2 E3*2','Em','2/2','air'))
def grounds(tag):
    assert tag in ('new','conditioned','levels')
    for j,(name,text,key,meter,style)in enumerate(materials):
        first=741110+500*j
        draw=[s for s in range(first+32,first+492)if .40<=np.random.default_rng([s,540054]).random()<.69]
        pool=range(first,first+12)if tag=='new'else draw[:8]if tag=='conditioned'else draw[8:10]
        for i,seed in enumerate(pool):
            for f in ([0.,.35,.50,.75,1.]if tag=='levels'else [1.]):
                c=dict(key=key,meter=meter,text=text,style=style,
                  bpm=(74,86,106,96)[(i//2+j)%4],timing='auto',closing='key',
                  school=('continuo','diruta','santamaria','couperin')[(j+i)%4],passes=1,
                  seed=seed,florid=f,instrument='organ'if i%4==3 else 'harpsichord')
                yield (name,i,'open' if (i+j)%2 else 'plain',f),continued(c)if (i+j)%2 else c
