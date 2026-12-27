"""Freeze interval-distinct written grounds before either reader runs."""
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
 # key, meter, quarter pulse, practice, cycles, separate tonic, preparation contains held pc
 ('Cm','2/4',82,'continuo',3,True,True,'C3 G2 | F2 Bb2:6 | D3:6 Eb3:53 | Ab2:763*1.5 G2:85{}3*.5'),
 ('Dm','3/4',78,'couperin',2,False,False,'D3 A2*2 | C3:6 G2:53*2 | Bb2:763*2.5 A2:85{}3*.5'),
 ('Gm','6/8',72,'diruta',3,True,True,'G2 A2:6*2 | Eb3:6 C3*2 | Bb2:53*3 | Eb3:763*2.5 D3:85{}3*.5'),
 ('Am','4/4',89,'santamaria',2,True,False,'A2*2 B2:6*2 | G2 C3:6 D3:53*2 | F3:763*3.5 E3:85{}3*.5'),
 ('Em','2/4',76,'continuo',3,False,True,'E3 A2 | C3 D3:6 | G2:53*2 | C3:763*1.5 B2:85{}3*.5'),
 ('Dm','2/4',87,'santamaria',3,True,True,'D3 G2 | C3:6 E3:6 | F3:53*2 | Bb2:763 A2:85{}3'),
 ('Cm','3/4',73,'diruta',2,False,False,'C3*2 Eb3:6 | F3 Bb2:53*2 | Ab2:763*2 G2:85{}3'),
 ('Bm','4/4',80,'couperin',3,False,False,'B2*2 G2*2 | C#3:6*2 E3:53*2 | G2:763*2 F#2:85{}3*2'),
 ('Am','6/8',85,'continuo',2,False,True,'A2 G2*2 | D3 B2:6 C3:53 | F3:763*1.5 E3:85{}3*1.5'),
 ('Fm','3/4',75,'couperin',2,True,False,'F2*2 Ab2:6 | C3*2 G2:6 | Eb3:53*3 | Db3:763 C3:85{}3*2'),
]


def main():
    assert __debug__ and sys.dont_write_bytecode
    sources={str(helper.relative_to(PRE)):d.digest(helper)}
    past=[c for _,c in d.cases()]
    for source in (*d.OLD,'040/transfer/panel','042/transfer/panel','043/transfer/panel','044/unseen/panel','045/transfer/panel'):
        path=PRE/('round'+source+'.json')
        sources[str(path.relative_to(PRE))]=d.digest(path)
        doc=json.loads(path.read_bytes())
        if source=='042/transfer/panel':past.extend(j for r in doc for j in r['jobs'])
        else:past.extend(d.prior(doc))
    seeds={c['seed'] for c in past}
    shapes={d.shape(c['text']) for c in past}
    info={}
    panel=[]
    duplicates=[]
    for k,(key,meter,bpm,school,passes,finish,prepared,text) in enumerate(LINES):
        name=f'{key}-{meter}'
        end=text.split()[0].split('*')[0]+'*'+str(4*Fraction(meter))
        if d.shape(text) in shapes:duplicates.append(name)
        for seed,instrument,degree in product((461003+41*k,461017+41*k),('harpsichord','organ'),('V','v')):
            assert seed not in seeds
            sign=('n' if key in ('Cm','Fm') else '#') if degree=='V' else ''
            cfg=dict(text=text.format(sign),key=key,meter=meter,passes=passes,bpm=bpm,school=school,
                     seed=seed,instrument=instrument,timing='micro')
            if finish:cfg['finish']=end
            desc=old.parse(cfg,degree)
            score=' | '.join([cfg['text']]*passes+([cfg['finish']] if finish else []))
            slots=d.figures.read(score,key,float(4*Fraction(meter)))['slots']
            assert (desc['root'] in slots[-3-int(finish)].must)==prepared
            assert all((desc['root'] in slots[i-1].pcs)==prepared for i in desc['approaches'])
            desc.update(prepared=prepared,short=slots[-1-int(finish)].d==.5,
                        bounds=[[round(960*s.t),round(960*(s.t+s.d)),s.b] for s in slots])
            assert info.setdefault(name,desc)==desc
            panel.append(dict(cfg=cfg,design=name,degree=degree))
    assert not duplicates,duplicates
    assert len({row['intervals'] for row in info.values()})==len(info)==10
    assert len(panel)==80 and sum(x['cfg']['passes'] for x in panel)==200
    assert all(sum(s[k] for s in info.values())==5 for k in ('terminal','short','prepared'))
    assert 'reader' not in sys.modules
    d.freeze(HERE/'panel.json',panel)
    d.freeze(HERE/'frozen.json',dict(method=d.digest(HERE/'design46.py'),plan=d.digest(HERE/'PLAN.md'),
             sources=sources,panel=d.digest(HERE/'panel.json'),designs=info,earlier_shapes=len(shapes)))
    print(d.digest(HERE/'frozen.json'),d.digest(HERE/'panel.json'),len(shapes))


if __name__=='__main__':main()
