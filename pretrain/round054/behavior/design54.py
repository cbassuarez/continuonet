"""Original four-bar patterns. No reader inference in the design pass."""
from pathlib import Path
from fractions import Fraction
import sys,json,runpy
HERE=Path(__file__).resolve().parent
PRE=HERE.parents[1]
ROOT=PRE.parent
OUT=ROOT/'local/round054/behavior'
sys.path.insert(0,str(PRE/'round049/transfer'))
from design49 import historic,d
EXAMPLES=[
 ('F','F2*3 | D3*3 | G2*1.5 Bb2*1.5 | A2:6 C3*2'),
 ('C','C3*3 | A2*1.5 F3*1.5 | D3*3 | E3:6 D3 G2'),
 ('Dm','D3*3 | G2*1.5 F3*1.5 | Bb2*3 | E3:6 A2:5#3*2'),
 ('G','G2 A2 B2:6 | E3*2 C3 | F#3:6 A2*2 | D3*3'),
 ('Cm','C3*3 | F3*1.5 Eb3*1.5 | D3:6 Bb2*2 | Ab2:763*1.5 G2:85n3*1.5'),
 ('Am','A2*3 | B2:6 D3*2 | C3*3 | F2:763*1.5 E2:853*1.5'),
]
STYLES={'3/4':['chaconne','passacaille'],'6/8':['sicilienne','gigue']}
def main():
    assert __debug__ and sys.dont_write_bytecode
    inputs=PRE/'round052/transfer/frozen.json'
    sources=json.loads(inputs.read_bytes())['sources']
    sources['052/transfer/panel']=d.digest(PRE/'round052/transfer/panel.json')
    past=[j for _,j in d.cases()]
    for name,h in sources.items():
        path=PRE/('round'+name+'.json')
        assert d.digest(path)==h
        payload=json.loads(path.read_bytes())
        if name.startswith('033'):past.extend(dict(j,seed=-1) for j in payload['grounds'])
        else:past.extend(historic(payload))
    past.extend(cfg for _,cfg in runpy.run_path(str(PRE/'round051/panel.py'))['cases']())
    seen={d.shape(q['text']) for q in past}
    shapes=[d.shape(text) for key,text in EXAMPLES]
    assert not set(shapes)&seen,[i for i,v in enumerate(shapes) if v in seen]
    assert len(set(shapes))==6
    panel=[]
    for k,(key,text) in enumerate(EXAMPLES):
        notes=text.replace('|',' ').split()
        n=len(notes)
        end=notes[0].split('*')[0]+'*3'
        for bar in text.split('|'):
            assert sum(Fraction(t.split('*')[1]) if '*' in t else 1 for t in bar.split())==3
        parsed=d.figures.read(' | '.join([text,text,end]),key,3)
        assert not parsed['inferred'] and len(parsed['slots'])==2*n+1 and n<=8
        for meter,styles in STYLES.items():
            for instrument in ('harpsichord','organ'):
                seed=541043+89*k
                assert {seed,seed+37}.isdisjoint({j['seed'] for j in past})
                base=dict(text=text,key=key,meter=meter,school='continuo',bpm=80,instrument=instrument,timing='micro',closing='key')
                panel.append(dict(line=k,width=n,styles=styles,degree=('V' if '85n3' in text else 'v') if '763' in text else None,
                    lead=dict(base,seed=seed,passes=1,finish=' '.join(notes[:2])),
                    whole=dict(base,seed=seed+37,passes=2,finish=end),
                    returning=dict(base,seed=seed+37,passes=1,finish=end)))
    assert len(panel)==24 and 'reader' not in sys.modules
    d.freeze(HERE/'panel.json',panel)
    d.freeze(HERE/'frozen.json',dict(plan=d.digest(HERE/'PLAN.md'),method=d.digest(HERE/'design54.py'),
         earlier_shapes=len(seen),source=d.digest(inputs),panel=d.digest(HERE/'panel.json')))
    print(d.digest(HERE/'frozen.json'))


if __name__=='__main__':main()
