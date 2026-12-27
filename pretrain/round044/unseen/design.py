"""Fixed before inference. Reuse just the old parser and written checks."""
from fractions import Fraction
from itertools import product
from importlib.util import spec_from_file_location,module_from_spec
from pathlib import Path
import json,sys
HERE=Path(__file__).resolve().parent
PRE=HERE.parents[1]
helper=PRE/'round043/transfer/freeze.py'
spec=spec_from_file_location('design43',helper)
d=module_from_spec(spec)
spec.loader.exec_module(d)
LINES=[
 ('Em','4/4',73,'continuo',2,440761,'E3*2 G2:6*2 | D3*2 B2*2 | G2:6*2 A2*2 | C3:763*2 B2:85{}3*2'),
 ('Cm','4/4',88,'diruta',3,440779,'C3*2 D3:6*2 | G2 F2 Eb3:6*2 | Bb2*2 F3*2 | Ab2:763*2 G2:85{}3*2'),
 ('Fm','3/4',71,'couperin',3,440783,'F2 C3*2 | Eb3:6 F3*2 | G2:6*2 Ab2:6 | Db3:763 C3:85{}3*2'),
 ('Gm','3/4',85,'santamaria',2,440797,'G2*2 F3 | D3*2 A2:6 | Bb2:6 C3 F3:6 | Eb3:763*2 D3:85{}3'),
 ('Bm','6/8',77,'diruta',2,440801,'B2*1.5 E3*1.5 | A2*2 G2 | C#3:6 D3:6*2 | G2:763*1.5 F#2:85{}3*1.5'),
 ('Am','6/8',80,'continuo',3,440813,'A2*2 D3 | B2:6*1.5 E3*1.5 | G2 C3:6*2 | F3:763*2 E3:85{}3'),
 ('Dm','2/4',84,'couperin',3,440827,'D3 C3:6 | F3:6 Bb2 | G2 E3:6 | Bb2:763 A2:85{}3'),
 ('Cm','2/4',75,'santamaria',2,440839,'C3 Bb2 | D3:6 G2 | F3 Eb3:6 | F2 C3 | Ab2:763 G2:85{}3'),
]


def main():
    assert __debug__ and sys.dont_write_bytecode
    sources={str(helper.relative_to(PRE)):d.digest(helper)}
    old=[c for _,c in d.cases()]
    for source in (*d.OLD,'040/transfer/panel','042/transfer/panel','043/transfer/panel'):
        path=PRE/('round'+source+'.json')
        sources[str(path.relative_to(PRE))]=d.digest(path)
        doc=json.loads(path.read_bytes())
        if source=='042/transfer/panel':old.extend(j for r in doc for j in r['jobs'])
        else:old.extend(d.prior(doc))
    oldseed={c['seed'] for c in old}
    shapes={d.shape(c['text']) for c in old}
    info={}
    panel=[]
    for key,meter,bpm,school,passes,seed,text in LINES:
        assert seed not in oldseed
        name=f'{key}-{meter}'
        end=text.split()[0].split('*')[0]+'*'+str(4*Fraction(meter))
        for instrument,degree in product(('harpsichord','organ'),('V','v')):
            sign=('n' if key in ('Cm','Fm') else '#') if degree=='V' else ''
            cfg=dict(text=text.format(sign),key=key,meter=meter,passes=passes,bpm=bpm,school=school,
                     seed=seed,instrument=instrument,finish=end,timing='micro')
            musical=d.verify(cfg,degree)
            assert musical['intervals'] not in shapes,name
            assert info.setdefault(name,musical)==musical
            panel.append(dict(cfg=cfg,design=name,degree=degree))
    assert len({row['intervals'] for row in info.values()})==len(info)==8
    assert len(panel)==32 and sum(x['cfg']['passes'] for x in panel)==80
    assert 'reader' not in sys.modules
    d.freeze(HERE/'panel.json',panel)
    d.freeze(HERE/'frozen.json',dict(method=d.digest(Path(__file__)),plan=d.digest(HERE/'PLAN.md'),
             sources=sources,panel=d.digest(HERE/'panel.json'),designs=info,earlier_shapes=len(shapes)))
    print(d.digest(HERE/'frozen.json'),d.digest(HERE/'panel.json'),len(shapes))


if __name__=='__main__':main()
