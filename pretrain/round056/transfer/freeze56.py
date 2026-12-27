"""Disjoint interval shapes before calling the player."""
from pathlib import Path
from fractions import Fraction
from hashlib import sha256
import json,sys,runpy
D=Path(__file__).resolve().parent
PRE=D.parents[1]
sys.path.insert(0,str(PRE/'round049/transfer'))
from design49 import d,historic
lines=[
('C',86,'continuo',1,0,'C3*1.5 E3:6*1.5 | A2*3 | F3 D3*2 | G2*1.5 B2:6*1.5 | C3*3'),
('G',78,'couperin',1,.5,'D3*.5 | G2*3 | B2:6*2 C3 | A2*1.5 F#3:6*1.5 | D3*3 | G2*2.5'),
('Cm',72,'diruta',2,0,'C3*3 | F3*1.5 Bb2*1.5 | Eb3*2 G2 | D3:6*3 | Ab2:763*1.5 G2:85n3*1.5'),
('Dm',82,'santamaria',1,0,'D3*1.5 C3*1.5 | F3*3 | G3 A2 E3:6 | Bb2:763*3 | A2:853*3 | D3*3'),
('F',95,'diruta',1,0,'F2*2 Bb2 | A2:6*1.5 C3*1.5 | D3 G2*2 | C3*3 | F3*3'),
('Am',68,'continuo',2,0,'A2*3 | D3*3 | G2 C3*1.5 B2:6*.5 | E3*1.5 D3*1.5 | F2:763*2 E2:85#3'),
('Bb',76,'santamaria',1,1.5,'F3*1.5 | Bb2*3 | G2 Eb3*2 | D3:6*1.5 C3*1.5 | F2*3 | Bb2*1.5'),
('D',88,'couperin',2,0,'D3*1.5 B2*1.5 | G2 A2 F#3:6 | E3*3 | G3*2 E3:6 | A2*3'),
('Gm',74,'continuo',1,0,'G2*3 | C3*2 D3 | F3*1.5 Bb2*1.5 | A2:6*3 | Eb3:763*1.5 D3:853*1.5 | G2*3'),
('Em',92,'diruta',1,0,'E3 G3:6*2 | C3*3 | A2*1.5 D3*1.5 | F#3:6*1.5 A2*1.5 | B2:5#3*3 | E3*3'),
]
ends={2:'C3*3',5:'A2*3',7:'D3*3'}
def main():
    assert __debug__ and sys.dont_write_bytecode
    prev=json.loads((PRE/'round054/trials/frozen.json').read_bytes())['sources']
    prev['054/trials/panel']=d.digest(PRE/'round054/trials/panel.json')
    past=[v for _,v in d.cases()]
    for name,pin in prev.items():
        path=PRE/('round'+name+'.json')
        assert d.digest(path)==pin
        obj=json.loads(path.read_bytes())
        past.extend((dict(j,seed=-1) for j in obj['grounds']) if name.startswith('033') else historic(obj))
    past.extend(cfg for _,cfg in runpy.run_path(str(PRE/'round051/panel.py'))['cases']())
    seen={d.shape(c['text']) for c in past}
    used=set()
    panel=[]
    for index,(key,bpm,school,passes,pickup,text) in enumerate(lines):
        tail=ends.get(index)
        full=' | '.join([text]*passes+([tail] if tail else []))
        bars=full.split('|')
        def span(bar):
            return sum(Fraction(t.split('*')[1]) if '*' in t else 1 for t in bar.split())
        assert all(span(bar)==(pickup if pickup and j==0 else 3-pickup if pickup and j==len(bars)-1 else 3)
                   for j,bar in enumerate(bars))
        geometry=d.figures.read(full,key,3.)
        assert not geometry['inferred'] and geometry['length']%3==0
        shapes={d.shape(s) for s in (text,full,text+' | '+tail if tail else text)}
        assert not shapes&(seen|used),index
        used.update(shapes)
        seed=560047+73*index
        assert not {seed,seed+19}&{v['seed'] for v in past}
        width=len(text.replace('|',' ').split())
        for inst in ('harpsichord','organ'):
            for meter in ('3/4','6/8'):
                cfg=dict(key=key,bpm=bpm,school=school,passes=passes,text=text,meter=meter,seed=seed,
                         instrument=inst,timing='micro',closing='key')
                if tail:cfg['finish']=tail
                jobs={'whole':cfg}
                if index in (2,7):
                    jobs.update(lead=dict(cfg,passes=1,finish=' '.join(text.replace('|',' ').split()[:2])),
                                return_=dict(cfg,passes=1,seed=seed+19))
                panel.append(dict(design=index,pickup=pickup,width=width,quarters=geometry['length'],jobs=jobs))
    assert len(panel)==40 and sum(len(r['jobs']) for r in panel)==56 and 'reader' not in sys.modules
    d.freeze(D/'panel.json',panel)
    result=dict(plan=d.digest(D/'PLAN.md'),design=d.digest(Path(__file__)),panel=d.digest(D/'panel.json'),
             prior_shapes=len(seen),new_shapes=len(used),sources=prev)
    d.freeze(D/'frozen.json',result)
    print(result['panel'],result['prior_shapes'],result['new_shapes'])
if __name__=='__main__':main()
