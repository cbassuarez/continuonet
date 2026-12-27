"""Notation, independent interval checks and fresh inputs only."""
from fractions import Fraction
from itertools import product
from importlib.util import spec_from_file_location,module_from_spec
from pathlib import Path
import json,sys
HERE=Path(__file__).resolve().parent
PRE=HERE.parents[1]
helper=PRE/'round045/transfer/design.py'
spec=spec_from_file_location('design45',helper)
old=module_from_spec(spec)
spec.loader.exec_module(old)
d=old.d

LINES=[
 ('Dm','4/4',74,'santamaria','D3*2 F3:63 G3 | E3:63 C3:53 D3:53*2 | Bb2:763*2 A2:85{}3*2'),
 ('Dm','3/4',85,'continuo','D3*1.5 Bb2:53*1.5 | G3:53 C3:63 D3:53 | Bb2:763*2 A2:85{}3'),
 ('Dm','3/4',82,'couperin','D3 A2:53 E3:63 | G3:53 C3:63 D3:53 | Bb2:763*2 A2:85{}3'),
 ('Cm','4/4',76,'continuo','C3 Eb3:53*2 F3 | Eb3:63 Bb2:53 C3:53*2 | Ab2:763*2 G2:85{}3*2'),
 ('Dm','6/8',80,'diruta','D3*1.5 C3:53*1.5 | G2*3 | C3:63 D3:53 F3:53 | Bb2:763*2.5 A2:85{}3*.5'),
 ('Gm','2/4',73,'continuo','G2*2 | F3:53 C3:53 | G2:53*2 | Bb2:53*2 | Eb3:763*1.5 D3:85{}3*.5'),
 ('Cm','2/4',75,'diruta','C3*2 | D3:63 G2:53 | C3:53*2 | Eb3:53*2 | Ab2:763*1.5 G2:85{}3*.5'),
 ('Dm','6/8',78,'continuo','D3 E3:63*2 | Bb2:53*1.5 G2:53*1.5 | C3:63 D3:53 F3:53 | Bb2:763*2.5 A2:85{}3*.5'),
]


def main():
    assert __debug__ and sys.dont_write_bytecode
    sources={str(helper.relative_to(PRE)):d.digest(helper)}
    past=[c for _,c in d.cases()]
    for source in (*d.OLD,'040/transfer/panel','042/transfer/panel','043/transfer/panel',
                   '044/unseen/panel','045/transfer/panel','046/transfer/panel'):
        path=PRE/('round'+source+'.json')
        sources[str(path.relative_to(PRE))]=d.digest(path)
        doc=json.loads(path.read_bytes())
        if source=='042/transfer/panel':past.extend(j for r in doc for j in r['jobs'])
        else:past.extend(d.prior(doc))
    seeds={c['seed'] for c in past}
    shapes={d.shape(c['text']) for c in past}
    designs={}
    panel=[]
    duplicates=[]
    for k,(key,meter,bpm,school,text) in enumerate(LINES):
        name=f'{k+1}-{key}-{meter}'
        seed=462101+17*k
        assert seed not in seeds
        end=text.split()[0].split('*')[0]+'*'+str(4*Fraction(meter))
        if d.shape(text) in shapes:duplicates.append(name)
        for instrument,degree in product(('harpsichord','organ'),('V','v')):
            sign=('n' if key=='Cm' else '#') if degree=='V' else ''
            cfg=dict(text=text.format(sign),key=key,meter=meter,passes=3,bpm=bpm,school=school,
                     seed=seed,instrument=instrument,timing='micro',finish=end)
            desc=old.parse(cfg,degree)
            score=' | '.join([cfg['text']]*3+[cfg['finish']])
            slots=d.figures.read(score,key,float(4*Fraction(meter)))['slots']
            short=k>=4
            root=desc['root']
            for i in desc['approaches']:
                assert slots[i+2].b%12==slots[0].b%12
                assert slots[i-1].b%12==(slots[0].b+3*short)%12
                assert root in slots[i-1].must and len(slots[i-1].must)==2
                assert (slots[i+1].d==.5)==short
            desc.update(prepared=True,short=short,bounds=[[round(960*s.t),round(960*(s.t+s.d)),s.b] for s in slots])
            assert designs.setdefault(name,desc)==desc
            panel.append(dict(cfg=cfg,design=name,degree=degree))
    assert not duplicates,duplicates
    assert len({row['intervals'] for row in designs.values()})==len(designs)==8
    assert len(panel)==32 and sum(x['cfg']['passes'] for x in panel)==96
    assert 'reader' not in sys.modules
    d.freeze(HERE/'panel.json',panel)
    d.freeze(HERE/'frozen.json',dict(method=d.digest(HERE/'design.py'),plan=d.digest(HERE/'PLAN.md'),
             sources=sources,panel=d.digest(HERE/'panel.json'),designs=designs,earlier_shapes=len(shapes)))
    print(d.digest(HERE/'frozen.json'),d.digest(HERE/'panel.json'),len(shapes))


if __name__=='__main__':main()
