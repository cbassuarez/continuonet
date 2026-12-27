"""Select written events without seeing realized hand or sound."""
from importlib.util import module_from_spec,spec_from_file_location
from fractions import Fraction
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
 ('Cm','4/4',70,'continuo','C3*2 G2*2 | Bb2*2 F3 Eb3 | Ab2:763*2 G2:85{}3*2'),
 ('Dm','3/4',73,'santamaria','D3*2 E3:6 | C3 G3 F3 | Bb2:763*2 A2:85{}3'),
 ('Am','4/4',75,'couperin','A2*2 D3*2 | E3:6*2 G2 C3 | F3:763*2 E3:85{}3*2'),
 ('Gm','2/4',68,'diruta','G2 Bb2:6 | F3 C3 | Eb3:763 D3:85{}3'),
 ('Cm','3/4',72,'couperin','C3 Bb2*2 | D3:6 F2 Eb3 | Ab2:763 G2:85{}3*2'),
 ('Dm','6/8',76,'continuo','D3 E3:6*2 | G2 A2 F3 | Bb2:763*1.5 A2:85{}3*1.5'),
 ('Am','3/4',69,'diruta','A2 B2:6 E3 | G2 C3:6 E3 | F2:763 E2:85{}3*2'),
 ('Cm','4/4',78,'santamaria','C3 D3:6 F3*2 | Eb3:6*2 G2 C3 | Ab2:763*2 G2:85{}3*2'),
 ('C','4/4',70,'continuo','C3*2 A2*2 | E3:6*2 D3 G2'),
 ('G','3/4',71,'couperin','G2*2 B2:6 | A2 F#3 D3'),
]


def main():
    assert __debug__ and sys.dont_write_bytecode
    past=[c for _,c in d.cases()]
    sources={str(helper.relative_to(PRE)):d.digest(helper)}
    for source in (*d.OLD,'040/transfer/panel','042/transfer/panel','043/transfer/panel',
                 '044/unseen/panel','045/transfer/panel','046/transfer/panel','046/challenge/panel'):
        path=PRE/('round'+source+'.json')
        doc=json.loads(path.read_bytes())
        sources[str(path.relative_to(PRE))]=d.digest(path)
        if source=='042/transfer/panel':past.extend(j for r in doc for j in r['jobs'])
        else:past.extend(d.prior(doc))
    shapes={d.shape(c['text']) for c in past}
    seeds={c['seed'] for c in past}
    info={}
    panel=[]
    collisions=[]
    for k,(key,meter,bpm,school,text) in enumerate(LINES):
        name=f'{k+1}-{key}-{meter}'
        terminal=text.split()[0].split('*')[0]+'*'+str(4*Fraction(meter))
        if d.shape(text) in shapes:collisions.append(name)
        minor=k<8
        width=len(text.replace('|',' ').split())
        for q in range(4):
            degree=('V','v')[q%2] if minor else 'I'
            seed=471001+k*47+(q//2 if minor else q)*7
            assert seed not in seeds
            sign=('n' if key=='Cm' else '#') if degree=='V' else ''
            cfg=dict(text=text.format(sign),key=key,meter=meter,bpm=bpm,school=school,passes=2,
                     instrument='harpsichord',timing='micro',seed=seed,finish=terminal)
            if minor:desc=old.parse(cfg,degree)
            else:desc=dict(width=width,approaches=[],positions=2*width+1,root=None,intervals=d.shape(text))
            music=' | '.join([cfg['text']]*2+[terminal])
            parsed=d.figures.read(music,key,float(4*Fraction(meter)))
            slots=parsed['slots']
            assert len(slots)==desc['positions'] and not parsed['inferred']
            for bar in music.split('|'):
                assert sum(Fraction(tok.split('*')[1]) if '*' in tok else 1 for tok in bar.split())==4*Fraction(meter)
            assert slots[-1].b%12==parsed['tonic']
            desc.update(bounds=[[round(x.t*960),round((x.t+x.d)*960),x.b] for x in slots])
            assert info.setdefault(name,desc)==desc
            e=width*(q//2+1)-(3 if minor else 2)
            s=slots[e]
            assert s.b>=48 and .5<=s.d<=1.5 and s.role in ('_','6','53'),(name,s)
            assert all(abs(n.b-s.b)>1 for n in (slots[e-1],slots[e+1])),name
            if minor:assert e+1 in desc['approaches']
            target=dict(cfg=cfg,design=name,degree=degree,event=e,control=e+1+k%2 if q==0 else None)
            panel.append(target)
    assert not collisions,collisions
    assert len({z['intervals'] for z in info.values()})==len(info)==10
    for k in (0,32):
        item=panel[k]
        panel.append(dict(item,cfg=dict(item['cfg'],instrument='organ'),control=None))
    assert len(panel)==42 and sum(r['control'] is not None for r in panel)==10
    assert 'reader' not in sys.modules
    d.freeze(HERE/'panel.json',panel)
    d.freeze(HERE/'frozen.json',dict(plan=d.digest(HERE/'PLAN.md'),method=d.digest(HERE/'design47.py'),
                  panel=d.digest(HERE/'panel.json'),sources=sources,earlier_shapes=len(shapes),designs=info))
    print(d.digest(HERE/'frozen.json'),d.digest(HERE/'panel.json'),len(shapes))


if __name__=='__main__':main()
