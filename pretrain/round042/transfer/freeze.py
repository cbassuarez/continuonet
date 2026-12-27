"""Pair first-statement seed changes with a common second request before inference."""
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PLAYER=ROOT/'local/round041/player-724c04d7e33e'
SEEDS=((42101,42153),(42113,42153),(42131,42167),(42143,42167))

LINES=[
 ('C','4/4',76,'continuo','C3*2 D3:6*2 | E3:6*2 F3*2 | D3*2 A2*2 | F2*2 G2*2'),
 ('G','3/4',89,'couperin','G2 B2:6*2 | A2 C3*2 | D3*2 E3 | C3 D3*2'),
 ('Am','2/4',80,'diruta','A2 C3:6 | D3 B2:6 | E3 F3:6 | D3 E3:#'),
 ('F','6/8',72,'santamaria','F2*2 A2:6 | Bb2 C3*2 | D3*2 G2 | Bb2 C3*2'),
 ('Cm','4/4',68,'continuo','C3*2 F3*2 | Eb3:6*2 D3:6*2 | Bb2*2 C3*2 | Ab2:763*2 G2:85n3*2'),
 ('Dm','3/4',86,'couperin','D3*2 C3 | F3 G3*2 | E3:6 D3*2 | Bb2:763 A2:853*2'),
 ('F','4/4',74,'diruta','F2*2 G2:6*2 | A2:6 C3 D3*2 | Bb2*2 G2*2 | C3*2 A2:6*2 | D3 C3*2 Bb2 | A2:6*2 G2*2 | Bb2*2 C3*2'),
 ('D','3/4',92,'continuo','D3 F#3:6*2 | G3 E3*2 | A2*2 B2 | G2 A2*2 | D3*2 E3 | F#3:6 G3*2 | E3*2 C#3:6 | D3 A2*2'),
 ('Em','2/4',81,'santamaria','E3 D3:6 | G2 C3 | A2 B2 | E3 G3:6 | F#3:6 E3 | A2 C3 | D3 B2 | A2 B2:#'),
 ('Gm','6/8',73,'couperin','G2 Bb2:6*2 | C3 D3*2 | G3*2 F3 | Eb3 C3*2 | D3*2 Bb2:6 | G2 A2:6*2 | C3*2 Bb2 | Eb3:763 D3:85#3*2'),
 ('Cm','3/4',82,'continuo','C3*2 Eb3:6 | F3*2 D3:6 | G2*2 Bb2 | Eb3 C3*2 | F2*2 Ab2 | G2*2 C3 | D3:6*2 Eb3 | Ab2:763 G2:853*2'),
 ('Bb','4/4',88,'diruta','Bb2 D3:6 C3 F2 | G2*2 Eb3*2 | D3:6 C3 A2:6 Bb2 | Eb3*2 F3*2 | G3 D3:6 C3 F2'),
]


def digest(path):return sha256(path.read_bytes()).hexdigest()


def freeze(path,obj):
    raw=(json.dumps(obj,indent=1)+'\n').encode()
    if path.exists():assert path.read_bytes()==raw
    else:path.write_bytes(raw)


def main():
    assert __debug__ and sys.dont_write_bytecode
    sys.path.insert(0,str(PLAYER))
    import figures
    items=[]
    shapes={}
    old=set()
    for no in (35,38,39,40):
        for item in json.loads((HERE.parents[1]/f'round{no:03d}/transfer/panel.json').read_bytes()):
            old.add(shape(item['cfg']['text']))
    for j,(key,meter,bpm,school,text) in enumerate(LINES):
        n=8 if j<6 else 16
        w=4*Fraction(meter)
        parsed=figures.read(text,key,float(w))
        assert len(parsed['slots'])==n and not parsed['inferred'],(j,len(parsed['slots']))
        assert all(sum(Fraction(t.split('*')[1]) if '*' in t else 1 for t in bar.split())==w for bar in text.split('|'))
        name=f'{n}-{key}-{meter}'
        assert shape(text) not in old and shape(text) not in shapes.values()
        shapes[name]=shape(text)
        tokens=text.replace('|',' ').split()
        preview=' '.join(tokens[:2])
        end=tokens[0].split(':')[0].split('*')[0]+'*'+str(w)
        assert figures.read(end,key,float(w))['events'][0][0]%12==parsed['tonic']
        for instrument in ('harpsichord','organ'):
            for a,b in SEEDS:
                cfg=dict(key=key,meter=meter,bpm=bpm,timing='micro',school=school,
                         text=text,instrument=instrument,passes=1,closing='key')
                items.append(dict(design=name,width=n,jobs=[dict(cfg,seed=a,finish=preview),dict(cfg,seed=b,finish=end)]))
    assert len(items)==96 and len(shapes)==12
    freeze(HERE/'panel.json',items)
    freeze(HERE/'frozen.json',dict(method=digest(HERE/'freeze.py'),plan=digest(HERE/'PLAN.md'),
           panel=digest(HERE/'panel.json'),shapes=shapes,parser=digest(PLAYER/'figures.py')))
    print(digest(HERE/'frozen.json'),digest(HERE/'panel.json'))


def shape(text):
    import figures
    notes=[figures.midi(t.split('*')[0].split(':')[0]) for t in text.replace('|',' ').split()]
    return tuple((b-a)%12 for a,b in zip(notes,notes[1:]))


if __name__=='__main__':main()
