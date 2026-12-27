from pathlib import Path
import json
D=Path(__file__).resolve().parent
PRE=D.parents[1]
LOCAL=PRE.parent/'local/round060/recovery'
def jobs():
    fresh=[
      ('Cm','6/8','C3*3 | Eb3*3 | G2*3 | Ab2:763*3 | G2:85n3*3','C3*3'),
      ('F','3/4','F2*3 | A2:6*3 | Bb2*3 | D3*2 G2 | C3*3','F2*3'),
      ('D','4/4','D3*4 | B2*4 | G2*4 | E3*2 C#3:6*2 | A2*4','D3*4'),
      ('Am','4/4','A2*4 | F3*4 | D3*4 | G2*2 C3*2 | F2:763*4 | E2:85#3*4','A2*4'),
      ('G','6/8','G2*3 | C3*3 | E3*3 | A2*1.5 C3*1.5 | D3*3','G2*3'),
      ('Dm','3/4','D3*3 | F3*3 | Bb2*3 | G2*2 E3:6 | A2:5#3*3','D3*3')]
    for j,(key,meter,text,finish) in enumerate(fresh):
        for inst in ('harpsichord','organ'):
            yield f'line-{j}-{inst}', dict(text=text,key=key,finish=finish,meter=meter,bpm=(68,73,78,83,88,93)[j],
             school=('continuo','couperin')[j%2],seed=605813+43*j,passes=1,instrument=inst,timing='micro',closing='key')
def known():
    old=json.loads((PRE/'round054/trials/panel.json').read_bytes())
    for k in (20,21):
        yield f'known-{k}',old[k]['jobs']['single']
def options(mode):
    if mode=='repeat':return dict(stroke=dict(mode='wave',event=0,count=2,bridge='repeat'))
    return dict(ending=mode)
