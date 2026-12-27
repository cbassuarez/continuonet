"""Freeze the exercise matrix without importing the player."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
PRE=HERE.parents[1]
OLDER=('022/cadence/playback','025/stress/frozen','026/binds/frozen','027/travel/confirmed',
       '028/anticipation/results','028/counts/results','028/frozen','028/live','028/stream/frozen',
       '028/whole','028/withdrawal/frozen','029/confirm','029/frozen','029/prepare/cases',
       '029/verify','034/stress/gaps','034/stress/panel','035/transfer/panel')
LINES=[
 ('Cm','4/4',68,'continuo','C3*2 D3:6 Eb3:6 | G2*2 C3 F2 | Ab2:763*2 G2:85{}3*2','C3*4'),
 ('Cm','3/4',87,'couperin','C3 Bb2:6*2 | Ab2*1.5 Eb3:6*1.5 | F3*2 D3:6 | Ab2:763 G2:85{}3*2',None),
 ('Cm','6/8',79,'diruta','C3*1.5 G2*1.5 | Eb3 F3:6*2 | Ab3:763*1.5 G3:85{}3*1.5','C3*3'),
 ('Cm','2/4',97,'santamaria','C3*2 | F2 Ab2:6 | Bb2*1.5 G2*.5 | C3:6*2 | Ab2:763*2 | G2:85{}3*2',None),
 ('Em','4/4',91,'diruta','E3 G3:6 A3*2 | D3:6*2 F#3:6 E3 | C3:763*3 B2:85{}3',None),
 ('Em','3/4',64,'santamaria','E3*2 B2 | D3*2 G2:6 | A2:6*3 | C3:763*1.5 B2:85{}3*1.5','E2*3'),
 ('Em','6/8',74,'continuo','E3*3 | D3:6 E3 G3:6 | B2*1.5 A2*1.5 | C3:763 B2:85{}3*2',None),
 ('Em','2/4',84,'couperin','E2 G2:6 | C3*2 | B2 D3:6 | G3:6*2 | C3:763*2 | B2:85{}3*2','E3*2'),
 ('Gm','4/4',81,'santamaria','G2*1.5 A2:6*.5 C3*2 | F2*2 Bb2:6*2 | Eb3:763 D3:85{}3*3','G2*4'),
 ('Gm','3/4',101,'diruta','G2 C3:6*2 | D3 Bb2:6 A2:6 | G2*3 | Eb2:763*2 D2:85{}3',None),
 ('Gm','6/8',70,'couperin','G3*1.5 F3:6*1.5 | D3*3 | C3 Bb2:6 G2 | Eb3:763*1.5 D3:85{}3*1.5',None),
 ('Gm','2/4',88,'continuo','G2*2 | Bb2:6 D3 | G3 F3:6 | A2:6*2 | Eb3:763*2 | D3:85{}3*2','G2*2'),
]

def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def strings(o):
    if isinstance(o,str):
        if ':763' in o:yield o
    elif isinstance(o,(dict,list)):
        for x in (o.values() if isinstance(o,dict) else o):yield from strings(x)


def shape(text):
    names=re.findall(r'(?<!\w)([A-G])([#bn]?)[1-5](?!\d)',text)
    notes=['C D EF G A B'.index(letter)+{'#':1,'b':-1}.get(acc,0) for letter,acc in names]
    assert len(notes)>=2,text
    return tuple((v-u)%12 for u,v in zip(notes,notes[1:]))


def make():
    older=set()
    pins={}
    for source in OLDER:
        path=PRE/('round'+source+'.json')
        pins[source]=digest(path)
        older.update(map(shape,strings(json.loads(path.read_bytes()))))
    shapes={}
    items=[]
    roles=Counter()
    for key,meter,bpm,school,line,end in LINES:
        name=key+'-'+meter
        value=shape(line)
        assert value not in older and value not in shapes.values(),(name,value)
        shapes[name]=value
        for text in (line,end):
            if not text:continue
            for measure in text.split('|'):
                assert sum(Fraction(s.split('*')[1]) if '*' in s else 1 for s in measure.split())==4*Fraction(meter)
        for instrument,seed,degree in product(('harpsichord','organ'),(38161,38183),('V','v')):
            third=('n' if key=='Cm' else '#') if degree=='V' else ''
            cfg=dict(text=line.format(third),passes=2 if end else 3,key=key,instrument=instrument,
                     seed=seed,school=school,bpm=bpm,meter=meter,timing='micro')
            if end:cfg['finish']=end
            items.append(dict(design=name,degree=degree,cfg=cfg))
            roles.update(['return']*(cfg['passes']-1)+['pre-ending' if end else 'terminal'])
    assert len(shapes)==12 and len(items)==96 and roles=={'return':144,'pre-ending':48,'terminal':48}
    pin=dict(method=digest(HERE/'freeze.py'),plan=digest(HERE/'PLAN.md'),sources=pins,
             earlier_shapes=len(older),shapes=shapes,roles=roles)
    return items,pin


if __name__=='__main__':
    items,pin=make()
    panel=HERE/'panel.json'
    def freeze(path,doc):
        data=(json.dumps(doc,indent=1)+'\n').encode()
        if path.exists():assert path.read_bytes()==data
        else:path.write_bytes(data)
    freeze(panel,items)
    pin['panel']=digest(panel)
    freeze(HERE/'frozen.json',pin)
    print(pin['panel'],len(items),pin['earlier_shapes'],pin['roles'])
