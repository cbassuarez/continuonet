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
MODES=['held_up','crush','passing','held_down','alternate','redistribute']
LINES=[
 ('Cm','4/4',72,'continuo','C3*2 F3*2 | D3:6*2 Bb2*2 | Eb3*2 Ab2:763*2 | G2:85{}3*4'),
 ('Dm','3/4',74,'diruta','D3*3 | F3*3 | G3*2 E3:6 | A2*3 | Bb2:763*2 A2:85{}3'),
 ('Am','4/4',81,'couperin','A2*2 E3*2 | F3*2 D3*2 | G2*2 C3*2 | F2:763*2 E2:85{}3*2'),
 ('Gm','6/8',75,'santamaria','G2*3 | A2:6*3 | C3*3 | Bb2 D3*2 | Eb3:763*1.5 D3:85{}3*1.5'),
 ('Cm','3/4',79,'continuo','C3*3 | G3*3 | F3*3 | Eb3 D3:6*2 | Ab2:763 G2:85{}3*2'),
 ('Dm','4/4',84,'continuo','D3*4 | C3*2 F3*2 | A2*2 E3:6*2 | G3*4 | Bb2:763*2 A2:85{}3*2'),
 ('C','4/4',76,'continuo','C3*4 | F3*4 | E3:6*4 | A2*4 | D3*4 | F3*4 | G3*4'),
 ('G','3/4',84,'santamaria','G3*3 | E3*3 | C3*3 | A3*3 | B3:6*3 | C4*3 | D3*3'),
 ('D','4/4',71,'diruta','D3*2 A3*2 | B3*2 G3*2 | E3*2 F#3:6*2 | A3*4'),
 ('F','3/4',75,'couperin','F3*3 | G3*3 | E3:6*3 | D3*3 | Bb2*3 | G2*3 | C3*3'),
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
                 '044/unseen/panel','045/transfer/panel','046/transfer/panel','046/challenge/panel','047/transfer/panel'):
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
        minor=k<6
        width=len(text.replace('|',' ').split())
        for q in range(4):
            degree=('V','v')[q//2] if minor else 'I'
            seed=481007+k*43+(0 if minor else (q//2)*11)
            assert seed not in seeds
            sign=('n' if key=='Cm' else '#') if degree=='V' else ''
            cfg=dict(text=text.format(sign),key=key,meter=meter,bpm=bpm,school=school,passes=2,
                     instrument=('harpsichord','organ')[q%2],timing='micro',seed=seed,finish=terminal)
            if minor:desc=old.parse(cfg,degree)
            else:desc=dict(width=width,approaches=[],positions=2*width+1,root=None,intervals=d.shape(text))
            music=' | '.join([cfg['text']]*2+[terminal])
            parsed=d.figures.read(music,key,float(length))
            slots=parsed['slots']
            assert len(slots)==desc['positions'] and not parsed['inferred']
            for bar in music.split('|'):
                assert sum(Fraction(tok.split('*')[1]) if '*' in tok else 1 for tok in bar.split())==length,bar
            assert slots[-1].b%12==parsed['tonic']
            desc.update(bounds=[[round(x.t*960),round((x.t+x.d)*960),x.b] for x in slots])
            assert info.setdefault(name,desc)==desc
            if minor:
                active=dict(mode=MODES[(k+3*(q//2))%6])
                if q//2==k%2:control=dict(mode='off')
                else:control=dict(mode=MODES[(k+1)%6],event=desc['approaches'][k%2]+q%2)
                requests=[active,control]
            else:
                base=(k-6)*5+(q//2)*2
                requests=[dict(mode=MODES[(base+h)%6]) for h in range(2+q//2)]
            panel.append(dict(cfg=cfg,design=name,degree=degree,requests=requests))
    assert not collisions,collisions
    assert len({z['intervals'] for z in info.values()})==len(info)==10
    assert len(panel)==40 and sum(len(r['requests']) for r in panel)==88 and 'reader' not in sys.modules
    d.freeze(HERE/'panel.json',panel)
    d.freeze(HERE/'frozen.json',dict(plan=d.digest(HERE/'PLAN.md'),method=d.digest(HERE/'design48.py'),
                  panel=d.digest(HERE/'panel.json'),sources=sources,earlier_shapes=len(shapes),designs=info))
    print(d.digest(HERE/'frozen.json'),d.digest(HERE/'panel.json'),len(shapes))


if __name__=='__main__':main()
