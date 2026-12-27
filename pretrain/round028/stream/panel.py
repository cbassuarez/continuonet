"""Deterministic R028 stream requests. Only original exercises and supplied harmonic examples."""
from pathlib import Path
from hashlib import sha256
import json
HERE=Path(__file__).resolve().parent
PLAYER='63e9d31926b2a6bec6e54eb638330598ce42ef7ac6e789843cad75aef802dfcd'
LINES=[
 ('763-V','Cm','4/4',76,'C3*2 F2:6*2 | Ab2:763*2 G2:85n3*2','C3*4'),
 ('763-v','Cm','4/4',76,'C3*2 F2:6*2 | Ab2:763*2 G2:853*2','C3*4'),
 ('descent','C','2/4',92,'C3 B2:6 | A2 F2 | D3 G2','C3*2'),
 ('triple','D','3/4',81,'D3 F#3:6*2 | E3 A2*2 | E2 A2*2','D3*3'),
 ('compound','Em','6/8',84,'E2*1.5 A2*1.5 | B2*1.5 G2*1.5 | A3*1.5 B3:#*1.5','E3*3'),
 ('low','Bm','4/4',93,'B2*2 A2 G2 | F#2*2 C#3:6 F#3:#','B2*4')]
def freeze():
    items=[]
    for j,(name,key,meter,bpm,text,finish) in enumerate(LINES):
        for instrument in ('harpsichord','organ'):
            for i,school in enumerate(('continuo','couperin','diruta')):
                s=284701+len(items)
                cfg=dict(text=text,key=key,meter=meter,bpm=bpm,timing='micro',closing='key',
                         school=school,instrument=instrument,florid=1)
                a=dict(cfg,passes=2,finish=text.split('|')[0].strip(),seed=s)
                b=dict(cfg,passes=1,finish=finish,seed=s+1000)
                items.append(dict(name=name,first=a,second=b))
    return dict(player=PLAYER,items=items,locks={str(path.name):sha256(path.read_bytes()).hexdigest()
                for path in (HERE/'PLAN.md',HERE/'panel.py',HERE.parent/'handoff/study.py')})
if __name__=='__main__':
    (HERE/'frozen.json').write_text(json.dumps(freeze(),sort_keys=True,indent=1)+'\n')
