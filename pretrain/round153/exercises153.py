"""Original moving bass exercises. No source performance or recording in this bank."""
from numpy.random import default_rng

# Separate sustained and compact harmonies. The focus is movement across
# several grips. An isolated long tonic is outside this experiment.
BANK=[
    ('plain','C','4/4','air','C3*2 E3:6*2 | F3*8 | D3*4 | G2*4 | E3:6*2 F3*2 | G2*2 C3*2'),
    ('through','Dm','3/4','passacaille','D3*3 | G2*6 | C3*3 | F3*6 | G2*3 | E3:6*3 | A2:#*3 | D3*3'),
    ('down','G','6/8','sicilienne','G3*3 | F#3:6*3 | E3*6 | C3*3 | D3*3 | B2:6*3 | C3*3 | D3*3 | G2*3'),
    ('span','Am','2/2','air','A2*4 | F3*12 | D3*4 | B2:6*4 | C3*4 | D3*2 E3:#*2 | A2*4'),
    ('lean','F','3/2','air','F3*3 G3*3 | A3:6*6 | Bb2*6 | G3*3 C3*3 | A2*3 D3*3 | G2*3 C3*3 | F2*6'),
    ('line','D','3/4','chaconne','D3*3 | B2*3 | E3*3 | G2*3 | F#2:6*3 | B2*3 | G2*3 | A2*3 | D3*3'),
    ('apart','Gm','4/4','air','G2*2 Bb2:6*2 | Eb3*4 | F3*4 | D3:#*4 | Bb2*2 Eb3*2 | C3*2 D3:#*2 | G2*4'),
    ('back','C','3/4','chaconne','C3*3 | E3:6*3 | D3*6 | F3*3 | A2*6 | G2*3 | D3*3 | G2*3 | C3*3'),
    ('light','Em','6/8','sicilienne','E3*3 | C3*3 | A2*3 | B2:#*3 | G3*3 | C3*3 | A2*3 | B2:#*3 | E3*3'),
    ('chain','Dm','3/4','passacaille','D3*3 | E3:6*3 | F3*3 | C3*3 | Bb2*3 | A2:#*3 | G2*3 | A2:#*3 | D3*3'),
    ('fleeting','G','2/4','air','G2*1 A2*1 | B2:6*1 C3*1 | D3*1 E3*1 | C3*1 G2*1 | A2*1 D3*1 | G2*2'),
    ('breve','C','3/2','air','C3*3 F3*3 | D3*12 | G2*12 | E3:6*3 A2*3 | D3*3 G2*3 | C3*6'),
]

def section_seeds(start,n):
    # Condition only on the initial random numbers; the reader can still
    # choose a different plan, a section, part of one or none at all.
    choices=('wave','circle','fan','arc')
    result={k:[]for k in choices}
    for seed in range(start,start+1900):
        u,v,_=default_rng([seed,540054]).random(3)
        if u>=.18:continue
        k=choices[0 if v<.58 else 1 if v<.74 else 2 if v<.86 else 3]
        if len(result[k])<n:result[k].append(seed)
        if min(map(len,result.values()))==n:break
    assert min(map(len,result.values()))==n
    for j in range(n):
        for mode in choices:yield mode,j,result[mode][j]

def samples(group):
    if group in ('first','level'):
        for h,(name,key,meter,style,score)in enumerate(BANK):
            for mode,j,seed in section_seeds(516400+h*1900,3):
                if group=='level'and j!=2:continue
                amount=1. if group=='first'else (0.,.25,.5)[h%3]
                c=dict(key=key,text=score,meter=meter,style=style,seed=seed,florid=amount,
                       instrument='harpsichord',school=('continuo','diruta','santamaria','couperin')[(h+2*j)%4],
                       bpm=(54,79,112)[j],closing='key',timing='micro',passes=1)
                yield f'{name}-{mode}-{j}',c,mode
        return
    raise ValueError(group)
