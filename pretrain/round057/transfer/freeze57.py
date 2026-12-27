"""Write once before any native reading. Only import the notation parser."""
from pathlib import Path
from fractions import Fraction
import json,sys,runpy
D=Path(__file__).resolve().parent
PRE=D.parents[1]
sys.path.insert(0,str(PRE/'round049/transfer'))
from design49 import d,historic,old
LINES=[
 ('D','continuo',None,'D3*3 | B2*1.5 F#3:6*1.5 | G3*2 E3 | C#3:6 A2*2'),
 ('Bb','diruta',None,'Bb2*2 D3:6 | Eb3*3 | C3 F3 A2:6 | F2*3'),
 ('Em','diruta',None,'E3*1.5 G3:6*1.5 | C3 D3*2 | G2 A2*2 | F#3:6 B2:5#3*2'),
 ('F','continuo',None,'F2*3 | Bb2*1.5 G2*1.5 | E3:6*3 | D3 C3*2'),
 ('Cm','diruta','V','C3*2 G2 | F3*1.5 D3:6*1.5 | Eb3*2 C3 | Ab2:763*1.5 G2:85n3*1.5'),
 ('Dm','continuo','v','D3*1.5 F3:6*1.5 | A2 E3:6 G3 | Bb2:763*3 | A2:853*3'),
]
def make():
    assert __debug__ and sys.dont_write_bytecode
    src=json.loads((PRE/'round056/transfer/frozen.json').read_bytes())
    pins=src['sources']
    pins['056/transfer/panel']=src['panel']
    pins['053/fresh/panel']=d.digest(PRE/'round053/fresh/panel.json')
    past=[j for _,j in d.cases()]
    for name,pin in pins.items():
        p=PRE/('round'+name+'.json')
        assert d.digest(p)==pin
        doc=json.loads(p.read_bytes())
        past.extend(historic(doc) if not name.startswith('033') else (dict(j,seed=-1) for j in doc['grounds']))
    past.extend(cfg for _,cfg in runpy.run_path(str(PRE/'round051/panel.py'))['cases']())
    prior={d.shape(c['text']) for c in past}
    seeds={v['seed'] for v in past}
    seen=set()
    panel=[]
    for k,(key,school,degree,text) in enumerate(LINES):
        assert text.count('|')==3
        tokens=text.replace('|',' ').split()
        width=len(tokens)
        assert 6<=width<=8
        end=tokens[0].split('*')[0]+'*3'
        full=' | '.join([text]*2+[end])
        single=text+' | '+end
        form=d.shape(text)
        shapes={d.shape(q) for q in (text,single,full)}
        assert len(shapes)==3 and not (prior|seen)&shapes,k
        assert all(q[i:i+len(form)]!=form for q in prior|seen for i in range(1+len(q)-len(form))),k
        seen.update(shapes)
        for bar in full.split('|'):
            assert sum(Fraction(t.split('*')[1]) if '*' in t else 1 for t in bar.split())==3
        s=d.figures.read(full,key,3.)
        assert s['length']==27 and not s['inferred'] and len(s['slots'])==2*width+1
        assert all(x.b%12==s['tonic'] for x in s['slots'][::width])
        assert all(x.b%12==(s['tonic']+7)%12 for x in s['slots'][width-1::width])
        seed=571019+103*k
        assert seed not in seeds
        seeds.add(seed)
        for meter,styles in [('3/4',['chaconne','passacaille']),('6/8',['sicilienne','gigue'])]:
            for inst in ('harpsichord','organ'):
                cfg=dict(text=text,key=key,meter=meter,school=school,bpm=80,instrument=inst,timing='micro',
                         closing='key',seed=seed,passes=2,finish=end)
                if degree:
                    parsed=old.parse(cfg,degree)
                    assert all(s['slots'][j].d>=1.5 for j in parsed['approaches'])
                panel.append(dict(line=k,width=width,styles=styles,degree=degree,whole=cfg))
    assert len(panel)==24 and len(seen)==18 and 'reader' not in sys.modules
    d.freeze(D/'panel.json',panel)
    d.freeze(D/'frozen.json',dict(plan=d.digest(D/'PLAN.md'),design=d.digest(D/'freeze57.py'),
          panel=d.digest(D/'panel.json'),prior_shapes=len(prior),disjoint_shapes=len(seen),sources=pins,
          helpers={p:d.digest(PRE/p) for p in ('round042/panel.py','round051/panel.py',
             'round040/transfer/freeze.py','round043/transfer/freeze.py','round045/transfer/design.py',
             'round049/transfer/design49.py','round033/recognize/run.py','round054/behavior/read54.py')}))
    print(len(prior),d.digest(D/'panel.json'),d.digest(D/'frozen.json'))
if __name__=='__main__':make()
