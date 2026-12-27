"""New scores. The frozen inputs use notation and interval comparisons only."""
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
 # Key, meter, quarter pulse, practice, passes, separate tonic, written body
 ('Cm','4/4',76,'continuo',2,True,'C3*2 F2*2 | Bb2:6*2 D3:6*2 | Ab2:763*2 G2:85{}3*2'),
 ('Gm','4/4',85,'santamaria',3,False,'G2 Bb2:6 F3*2 | C3*2 G2*2 | Eb3:763 D3:85{}3*3'),
 ('Bm','4/4',80,'diruta',3,True,'B2*2 C#3:6*2 | E3*2 G2*2 | A2:6*2 D3:6*2 | G2:763*3 F#2:85{}3'),
 ('Am','3/4',72,'couperin',2,False,'A2*2 G2 | D3 E3*2 | F3:763*1.5 E3:85{}3*1.5'),
 ('Em','3/4',87,'continuo',3,True,'E3*2 B2 | A2 G2:6 C3 | D3:6*3 | C3:763 B2:85{}3*2'),
 ('Dm','3/4',77,'diruta',2,False,'D3 G2*2 | Bb2*2 F3:6 | C3:6 E3:6*2 | Bb2:763*2 A2:85{}3'),
 ('Fm','6/8',69,'santamaria',3,False,'F2*1.5 C3*1.5 | Eb3:6*2 G2:6 | Db3:763*2 C3:85{}3'),
 ('Cm','6/8',82,'couperin',2,True,'C3 G2*2 | F2 D3:6 Eb3:6 | Ab2:763*1.5 G2:85{}3*1.5'),
 ('Dm','6/8',74,'continuo',3,False,'D3*1.5 A2*1.5 | E3:6*2 C3 | G2*2 F3:6 | Bb2:763 A2:85{}3*2'),
 ('Gm','2/4',90,'diruta',2,True,'G2 C3 | A2:6 F3 | Eb3:763 D3:85{}3'),
 ('Em','2/4',78,'couperin',2,False,'E3 G2:6 | B2*2 | D3:6 A2 | C3:763*2 | B2:85{}3*2'),
 ('Am','2/4',84,'santamaria',3,True,'A2 D3 | G2 B2:6 | E3 C3:6 | F3:763 E3:85{}3'),
]


def parse(cfg,degree):
    width=len(cfg['text'].replace('|',' ').split())
    terminal='finish' not in cfg
    length=4*Fraction(cfg['meter'])
    score=' | '.join([cfg['text']]*cfg['passes']+([] if terminal else [cfg['finish']]))
    for bar in score.split('|'):
        assert sum(Fraction(tok.split('*')[1]) if '*' in tok else 1 for tok in bar.split())==length,bar
    s=d.figures.read(score,cfg['key'],float(length))
    slots=s['slots']
    assert not s['inferred'] and len(slots)==cfg['passes']*width+int(not terminal)
    for n,(i,b,t,z,pcs) in zip(slots,d.figcheck.parse(score,s['sig']),strict=True):
        assert (n.event,n.b,n.t,n.d)==(i,b,t,z)
        assert set(n.must)=={p['pc'] for p in pcs}
        assert all(n.degrees[p['digit']]==p['pc'] for p in pcs)
    root=(s['tonic']+7)%12
    assert all(x.b%12==s['tonic'] for x in slots[::width])
    approaches=list(range(width-2,width*cfg['passes'],width))
    for i in approaches:
        a,b=slots[i:i+2]
        assert a.b==b.b+1 and b.b%12==root
        assert a.degrees=={7:root,6:(root+10)%12,3:(root+5)%12}
        assert b.degrees=={8:root,5:(root+7)%12,3:(root+(4 if degree=='V' else 3))%12}
        assert len(a.must)==len(b.must)==3 and b.beat+b.d==length
    return dict(width=width,approaches=approaches,terminal=terminal,positions=len(slots),
                root=root,intervals=d.shape(cfg['text']))


def main():
    assert __debug__ and sys.dont_write_bytecode
    sources={str(helper.relative_to(PRE)):d.digest(helper)}
    old=[c for _,c in d.cases()]
    for source in (*d.OLD,'040/transfer/panel','042/transfer/panel','043/transfer/panel','044/unseen/panel'):
        path=PRE/('round'+source+'.json')
        sources[str(path.relative_to(PRE))]=d.digest(path)
        doc=json.loads(path.read_bytes())
        if source=='042/transfer/panel':old.extend(j for r in doc for j in r['jobs'])
        else:old.extend(d.prior(doc))
    seeds={c['seed'] for c in old}
    shapes={d.shape(c['text']) for c in old}
    info={}
    panel=[]
    duplicates=[]
    for k,(key,meter,bpm,school,passes,finish,text) in enumerate(LINES):
        name=f'{key}-{meter}'
        end=text.split()[0].split('*')[0]+'*'+str(4*Fraction(meter))
        if d.shape(text) in shapes:duplicates.append(name)
        for seed,instrument,degree in product((451061+37*k,451073+37*k),('harpsichord','organ'),('V','v')):
            assert seed not in seeds
            sign=('n' if key in ('Cm','Fm') else '#') if degree=='V' else ''
            cfg=dict(text=text.format(sign),key=key,meter=meter,passes=passes,bpm=bpm,school=school,
                     seed=seed,instrument=instrument,timing='micro')
            if finish:cfg['finish']=end
            desc=parse(cfg,degree)
            assert info.setdefault(name,desc)==desc
            panel.append(dict(cfg=cfg,design=name,degree=degree))
    assert not duplicates,duplicates
    assert len({row['intervals'] for row in info.values()})==len(info)==12
    assert len(panel)==96 and sum(x['cfg']['passes'] for x in panel)==240
    assert sum('finish' in x['cfg'] for x in panel)==48
    assert 'reader' not in sys.modules
    d.freeze(HERE/'panel.json',panel)
    d.freeze(HERE/'frozen.json',dict(method=d.digest(HERE/'design.py'),plan=d.digest(HERE/'PLAN.md'),
             sources=sources,panel=d.digest(HERE/'panel.json'),designs=info,earlier_shapes=len(shapes)))
    print(d.digest(HERE/'frozen.json'),d.digest(HERE/'panel.json'),len(shapes))


if __name__=='__main__':main()
