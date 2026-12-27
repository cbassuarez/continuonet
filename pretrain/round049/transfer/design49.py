"""Disjoint interval shapes and event choices before loading either reader."""
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path
from fractions import Fraction
import json,sys
HERE=Path(__file__).resolve().parent
PRE=HERE.parents[1]
helper=PRE/'round045/transfer/design.py'
spec=spec_from_file_location('design45',helper)
old=module_from_spec(spec)
spec.loader.exec_module(old)
d=old.d
LINES=[
 ('C','4/4',79,'continuo','C3*2 E3:6*2 | F3*2 A2*2 | D3 G3 E3:6 F3 | G2*2 C3*2'),
 ('Dm','3/4',77,'diruta','D3*3 | G3*3 | Bb2*3 | E3:6*3 | F3*2 G3 | A2:5#3*2 D3'),
 ('F','3/4',80,'continuo','F3*3 | A3:6*3 | D3*3 | Bb2*3 | G3*3 | C3*3 | F3*3'),
 ('Am','4/4',73,'couperin','A2*2 C3*2 | E3*2 D3*2 | F3*2 B2:6*2 | E3:5#3*2 A2*2'),
 ('G','4/4',88,'santamaria','G3 A3 B3:6 C4 | D3*2 E3*2 | A2*2 C3*2 | D3*2 G2*2'),
 ('Cm','3/4',81,'continuo','C3*3 | Eb3*3 | G3*3 | F3 Bb2 D3:6 | G2:5n3*3 | C3*3'),
 ('D','4/4',83,'diruta','D3*2 E3*2 | F#3:6*2 G3*2 | A3 B3 G3 E3 | A2*2 D3*2'),
 ('Gm','2/4',72,'couperin','G2*2 | Eb3*2 | C3 D3 | A2:6*2 | Bb2*2 | D3:5#3*2 | G2*2'),
 ('Am','4/4',76,'couperin','A2*2 D3*2 | F3*2 E3*2 | G2*2 C3*2 | F2:763*2 E2:85{}3*2'),
 ('Cm','3/4',80,'continuo','C3*3 | Bb2*3 | F3*3 | Eb3 D3:6*2 | Ab2:763 G2:85{}3*2'),
 ('Dm','3/4',78,'diruta','D3*3 | F3*3 | C3*2 E3:6 | G3*3 | Bb2:763*2 A2:85{}3'),
 ('Gm','6/8',70,'santamaria','G2*3 | A2:6*3 | C3*3 | D3 F3*2 | Eb3:763*1.5 D3:85{}3*1.5'),
 ('Cm','4/4',73,'continuo','C3*2 G3*2 | F3*2 D3:6*2 | Bb2*2 Eb3*2 | Ab2:763*2 G2:85{}3*2'),
 ('Dm','4/4',85,'diruta','D3*4 | C3*2 E3:6*2 | A2*2 G3*2 | F3*4 | Bb2:763*2 A2:85{}3*2'),
 ('Am','3/4',70,'continuo','A2*3 | G2*3 | B2:6 D3*2 | E3 C3*2 | F2:763 E2:85{}3*2'),
 ('Gm','4/4',74,'couperin','G2*2 Bb2*2 | F3*2 A2:6*2 | C3*2 D3*2 | Eb3:763*2 D3:85{}3*2'),
]


def historic(obj):
    if isinstance(obj,list):
        for x in obj:yield from historic(x)
    if isinstance(obj,dict):
        if isinstance(obj.get('text'),str) and 'seed' in obj:yield obj
        for x in obj.values():yield from historic(x)


def main():
    assert __debug__ and sys.dont_write_bytecode
    sources={str(helper.relative_to(PRE)):d.digest(helper)}
    past=[c for _,c in d.cases()]
    for source in (*d.OLD,'040/transfer/panel','042/transfer/panel','043/transfer/panel',
                 '044/unseen/panel','045/transfer/panel','046/transfer/panel','046/challenge/panel','047/transfer/panel','048/transfer/panel'):
        path=PRE/('round'+source+'.json')
        sources[str(path.relative_to(PRE))]=d.digest(path)
        past.extend(historic(json.loads(path.read_bytes())))
    shapes={d.shape(c['text']) for c in past}
    seeds={c['seed'] for c in past}
    info={}
    panel=[]
    collisions=[]
    for k,(key,meter,bpm,school,text) in enumerate(LINES):
        name=f'{k+1}-{key}-{meter}'
        length=4*Fraction(meter)
        terminal=text.split()[0].split('*')[0]+'*'+str(length)
        if d.shape(text) in shapes:collisions.append(name)
        minor=k>=8
        width=len(text.replace('|',' ').split())
        for q in range(2):
            degree=('V','v')[q] if minor else 'I'
            seed=491021+k*53+(0 if minor else q*17)
            assert seed not in seeds
            sign=('n' if key=='Cm' else '#') if degree=='V' else ''
            cfg=dict(text=text.format(sign),key=key,meter=meter,bpm=bpm,school=school,passes=(2 if minor else 1),
                     instrument='harpsichord',timing='micro',seed=seed)
            if minor:cfg['finish']=terminal
            if minor:desc=old.parse(cfg,degree)
            else:desc=dict(width=width,approaches=[],positions=width,root=None,intervals=d.shape(text))
            music=' | '.join([cfg['text']]*2+[terminal]) if minor else cfg['text']
            parsed=d.figures.read(music,key,float(length))
            slots=parsed['slots']
            assert len(slots)==desc['positions'] and not parsed['inferred']
            for bar in music.split('|'):
                assert sum(Fraction(tok.split('*')[1]) if '*' in tok else 1 for tok in bar.split())==length,bar
            assert slots[-1].b%12==parsed['tonic']
            desc.update(bounds=[[round(x.t*960),round((x.t+x.d)*960),x.b] for x in slots])
            assert info.setdefault(name,desc)==desc
            panel.append(dict(cfg=cfg,design=name,degree=degree))
    for i in (0,6,12,16,19,25):
        panel.append(dict(panel[i],cfg=dict(panel[i]['cfg'],instrument='organ'),matched=i))
    assert not collisions,collisions
    assert len({z['intervals'] for z in info.values()})==len(info)==16
    assert len(panel)==38 and 'reader' not in sys.modules
    sources['round048/roll/roll48.json']=d.digest(PRE/'round048/roll/roll48.json')
    d.freeze(HERE/'panel.json',panel)
    d.freeze(HERE/'frozen.json',dict(plan=d.digest(HERE/'PLAN.md'),method=d.digest(HERE/'design49.py'),
                  panel=d.digest(HERE/'panel.json'),sources=sources,earlier_shapes=len(shapes),designs=info))
    print(d.digest(HERE/'frozen.json'),d.digest(HERE/'panel.json'),len(shapes))


if __name__=='__main__':main()
