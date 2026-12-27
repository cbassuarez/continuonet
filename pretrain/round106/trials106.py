"""New written grounds. Separate shuffled ordinary seeds from a request-enriched test."""
import numpy as np
from panel104 import continued
grounds=(
    ('Major', 'D3*2 G3*2 | E3*2 F#3*2 | B2*2 E3*2 | A2*2 D3*2','D','4/4','air'),
    ('Thirds', 'F3*3 | D3*3 | Bb2*3 | G2*3 | C3*3 | A2*3 | D3*3 | Bb2*3 | C3*3 | F2*3','F','3/4','chaconne'),
    ('Six', 'F3*2 Bb2*2 | G2*2 C3*2 | A2*2 D3*2 | G2*2 E3*2 | F3*2 D3*2 | C3*2 F2*2','F','2/2','air'),
    ('Compound', 'G3*3 | E3*3 | C3*3 | A2*3 | D3*3 | G2*3','G','6/8','sicilienne'),
    ('Long', 'A2*3 | D3*3 | G2*3 | C3*3 | F3*3 | D3*3 | E3:#*3 | A2*3','Am','3/4','passacaille'),
    ('Other', 'C3*3 | Bb2:6*3 | Ab2:6*3 | G2:#*3','Cm','3/4','passacaille'))
def cases(name):
    assert name in ('fresh','draw','off')
    for j,(label,text,key,meter,style)in enumerate(grounds):
        here=618510+j*300
        if name=='fresh':values=range(here,here+16)
        if name=='off':values=range(here+16,here+22)
        if name=='draw':values=[s for s in range(here+22,here+299)
              if np.random.default_rng([s,540054]).random()<.18][:12]
        for k,seed in enumerate(values):
            c=dict(text=text,key=key,meter=meter,style=style,passes=1,bpm=(68,114,89,102)[(j+k//2)%4],
                instrument='harpsichord',school=('continuo','santamaria','couperin','diruta')[(j+k)%4],
                seed=seed,florid=(0,.25,.5)[k//2]if name=='off'else 1.,timing='auto',closing='key')
            yield (label,k,'open' if k%2 else 'counted',c['florid']),continued(c)if k%2 else c
