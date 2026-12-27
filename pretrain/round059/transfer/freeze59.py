"""Screen written shapes before observing the ordinary player."""
from fractions import Fraction
from pathlib import Path
import json,runpy,sys
D=Path(__file__).resolve().parent
PRE=D.parents[1]
sys.path.insert(0,str(PRE/'round049/transfer'))
from design49 import d,historic,old
PRIOR='e76e0a4685a5f7f1a674f18fc898817d9bdc42e6dd08c9cc9f8062a9edf8e060'
LINES=[
 ('C','continuo','hold',None,'C3*3 | E3:6*1.5 F3*1.5 | A2*1.5 D3*1.5 | B2:6*1.5 G2*1.5'),
 ('Gm','diruta','hold',None,'G2*1.5 C3*1.5 | F3*1.5 Bb2*1.5 | Eb3*1.5 A2:6*1.5 | D3:5#3*3'),
 ('D','diruta','hold',None,'D3*3 | A2*1.5 G2*1.5 | F#3:6*1.5 E3*1.5 | A2*3'),
 ('F','continuo','hold',None,'F3*1.5 A2:6*1.5 | D3*3 | C3*1.5 Bb2*1.5 | G2*1.5 C3*1.5'),
 ('Am','diruta','moving',None,'A2 C3:6*.5 D3*1.5 | F3 E3 D3 | G2*1.5 B2:6*.5 C3 | D3 B2:6 E3:5#3'),
 ('Bb','continuo','moving',None,'Bb2*1.5 D3:6*.5 Eb3 | G2 C3 F3 | D3:6*.5 Eb3*.5 C3*2 | A2:6 Bb2 F2'),
 ('Cm','continuo','seventh','V','C3*3 | D3:6 Eb3*2 | G2*1.5 F3*1.5 | Ab2:763*1.5 G2:85n3*1.5'),
 ('Gm','diruta','seventh','v','G2 C3 F3 | G3 Bb2:6 D3 | Eb3:763*3 | D3:853*3'),
]
def make():
    assert __debug__ and sys.dont_write_bytecode
    lock=PRE/'round057/transfer/frozen.json'
    assert d.digest(lock)==PRIOR
    previous=json.loads(lock.read_bytes())
    pins=dict(previous['sources'])
    pins['057/transfer/panel']=previous['panel']
    for helper,pin in previous['helpers'].items():assert d.digest(PRE/helper)==pin
    past=[v for _,v in d.cases()]
    for name,pin in pins.items():
        path=PRE/('round'+name+'.json')
        assert d.digest(path)==pin
        o=json.loads(path.read_bytes())
        past.extend(historic(o) if not name.startswith('033') else (dict(v,seed=-1) for v in o['grounds']))
    past.extend(v for _,v in runpy.run_path(str(PRE/'round051/panel.py'))['cases']())
    prior={d.shape(v['text']) for v in past}
    seeds={v['seed'] for v in past}
    panel=[]; new=set(); bodies=set(); desc=[]
    for k,(key,school,role,degree,text) in enumerate(LINES):
        assert text.count('|')==3
        tokens=text.replace('|',' ').split()
        width=len(tokens)
        assert 5<=width<=12
        finish=tokens[0].split('*')[0]+'*3'
        full=' | '.join([text]*2+[finish])
        for bar in full.split('|'):
            assert sum(Fraction(t.split('*')[1]) if '*' in t else 1 for t in bar.split())==3
        s=d.figures.read(full,key,3.)
        assert s['length']==27 and not s['inferred'] and len(s['slots'])==2*width+1
        assert all(x.b%12==s['tonic'] for x in s['slots'][::width])
        assert all(x.b%12==(s['tonic']+7)%12 for x in s['slots'][width-1::width])
        if role=='hold':assert all(x.d in (1.5,3) for x in s['slots'])
        if role=='moving':
            assert width>=10 and all(any(x.t%unit for x in s['slots']) for unit in (1,1.5))
        shape=d.shape(text)
        shapes={shape,d.shape(text+' | '+finish),d.shape(full)}
        assert len(shapes)==3 and not (prior|new)&shapes,('shape',k)
        assert all(v[j:j+len(shape)]!=shape for v in prior|bodies for j in range(1+len(v)-len(shape))),('run',k)
        assert all(shape[j:j+len(v)]!=v for v in bodies for j in range(1+len(shape)-len(v))),('overlap',k)
        bodies.add(shape)
        new.update(shapes)
        seed=591037+113*k
        assert seed not in seeds
        seeds.add(seed)
        desc.append(dict(line=k,shape=shape,width=width,slots=[[x.t,x.d,x.b] for x in s['slots']]))
        for meter,styles in [('3/4',['chaconne','passacaille']),('6/8',['sicilienne','gigue'])]:
            for instrument in ('harpsichord','organ'):
                cfg=dict(text=text,key=key,meter=meter,school=school,bpm=80,instrument=instrument,
                         timing='micro',closing='key',seed=seed,passes=2,finish=finish)
                if degree:
                    parsed=old.parse(cfg,degree)
                    assert all(s['slots'][j].d>=1.5 for j in parsed['approaches'])
                panel.append(dict(line=k,role=role,width=width,styles=styles,degree=degree,whole=cfg))
    assert len(panel)==32 and len(bodies)==8 and len(new)==24 and 'reader' not in sys.modules
    d.freeze(D/'panel.json',panel)
    d.freeze(D/'frozen.json',dict(plan=d.digest(D/'PLAN.md'),design=d.digest(D/'freeze59.py'),
        panel=d.digest(D/'panel.json'),previous=PRIOR,prior_shapes=len(prior),disjoint=len(new),
        bodies=desc,clock=previous['helpers']['round033/recognize/run.py']))
    print(len(prior),d.digest(D/'panel.json'),d.digest(D/'frozen.json'))
if __name__=='__main__':make()
