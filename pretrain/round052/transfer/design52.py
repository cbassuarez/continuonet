"""New interval patterns, notation only. No player evaluation."""
import json,sys,runpy
from pathlib import Path
from fractions import Fraction
HERE=Path(__file__).resolve().parent
PRE=HERE.parents[1]
sys.path.insert(0,str(PRE/'round049/transfer'))
from design49 import d,historic,old

LINES=[
 ('C','4/4',76,'continuo','C3*2 A2*2 | D3*2 E3:6*2 | F3 G3 E3:6 D3 | G2*2 C3*2'),
 ('F','3/4',80,'couperin','F3*3 | C3*3 | A2:6*3 | Bb2*3 | D3 G2*2 | C3*3 | F3*3'),
 ('Am','2/4',72,'continuo','A2*2 | C3*2 | D3*2 | F3*2 | G3 E3 | B2:6*2 | E3:5#3*2 | A2*2'),
 ('G','6/8',78,'diruta','G2*1.5 D3*1.5 | B2:6*1.5 A2*1.5 | E3*3 | C3 A2*2 | D3*3 | G2*3'),
 ('D','3/4',76,'continuo','D3*3 | F#3:6*3 | E3 B2*2 | G2*3 | D3 E3*2 | A2*3 | D3*3'),
 ('Dm','4/4',74,'couperin','D3*2 C3*2 | A2*2 G2*2 | Bb2 G2 F3 G3 | E3:6*2 A2:5#3*2 | D3*4'),
 ('Gm','4/4',83,'santamaria','G2*2 Bb2*2 | Eb3*2 A2:6*2 | D3*2 C3*2 | F3*2 Eb3*2 | D3:5#3*2 G2*2'),
 ('C','2/4',86,'diruta','C3*2 | G2*2 | D3*2 | F3*2 | E3:6 A2 | D3*2 | G3*2 | C3*2'),
 ('Cm','3/4',71,'continuo','C3*3 | Eb3*3 | Ab2*3 | D3:6*3 | F3*2 Eb3 | Bb2*2 F3 | G2:5n3*3 | C3*3'),
 ('F','4/4',78,'santamaria','F2*2 Bb2*2 | G2*2 E3:6*2 | D3*2 A2:6*2 | Bb2 C3 D3 G2 | C3*2 F2*2'),
 ('D','6/8',76,'couperin','D3*3 | B2*1.5 A2*1.5 | F#3:6*1.5 G3*1.5 | D3*3 | E3*1.5 A2*1.5 | D3*3'),
 ('Am','3/4',79,'continuo','A2*3 | G2*3 | E3*3 | B2:6*3 | D3 F3*2 | C3*3 | E3:5#3*3 | A2*3'),
 ('G','4/4',88,'continuo','G2*2 E3*2 | A2*2 F#3:6*2 | G3 E3 D3 B2:6 | C3*2 D3*2 | G2*4'),
 ('Dm','2/4',74,'couperin','D3*2 | Bb2*2 | F3*2 | C3*2 | G2*2 | C3 E3:6 | A2:5#3*2 | D3*2'),
 ('C','3/4',72,'diruta','C3*3 | F3*3 | D3*3 | B2:6*3 | E3*2 A2 | F2*3 | G2*3 | C3*3'),
 ('F','6/8',81,'continuo','F3*3 | D3*3 | Bb2*1.5 C3*1.5 | A2:6*3 | G2*1.5 E3:6*1.5 | C3*3 | F2*3'),
 ('Cm','4/4',76,'continuo','C3*2 Eb3*2 | F3*2 Bb2*2 | D3:6*2 F3*2 | Ab2:763*2 G2:85n3*2'),
 ('Am','3/4',80,'diruta','A2*3 | C3*3 | D3*3 | B2:6*3 | F2:763*3 | E2:853*3'),
 ('Gm','6/8',72,'couperin','G2*3 | A2:6*1.5 Bb2*1.5 | F3*3 | D3 C3*2 | Eb3:763*1.5 D3:85#3*1.5'),
 ('Dm','4/4',75,'continuo','D3*2 A2*2 | F3*2 C3*2 | G3*2 E3:6*2 | Bb2:763*2 A2:853*2'),
 ('Cm','3/4',78,'santamaria','C3*3 | Ab2*3 | Eb3*3 | Bb2*3 | F3*2 D3:6 | Ab2:763*3 | G2:853*3'),
 ('Am','4/4',73,'continuo','A2*2 B2:6*2 | G2*2 D3*2 | C3*2 E3*2 | F2:763*2 E2:85#3*2'),
 ('Gm','2/4',82,'diruta','G2*2 | D3*2 | A2:6*2 | F3*2 | Bb2*2 | Eb3:763*2 | D3:853*2'),
 ('Dm','3/4',74,'couperin','D3*3 | G2*3 | E3:6*3 | A2*3 | F3 C3*2 | Bb2:763*3 | A2:85#3*3'),
]


def main():
    assert __debug__ and sys.dont_write_bytecode
    source=PRE/'round051/transfer/frozen.json'
    pins=json.loads(source.read_bytes())['sources']
    pins['051/transfer/panel']=d.digest(PRE/'round051/transfer/panel.json')
    pins['030/cues/frozen']=d.digest(PRE/'round030/cues/frozen.json')
    past=[j for _,j in d.cases()]
    for name,h in pins.items():
        path=PRE/('round'+name+'.json')
        assert d.digest(path)==h
        obj=json.loads(path.read_bytes())
        if name.startswith('033'):past.extend(dict(j,seed=-1) for j in obj['grounds'])
        else:past.extend(historic(obj))
    prior=PRE/'round051/panel.py'
    past.extend(cfg for _,cfg in runpy.run_path(str(prior))['cases']())
    shapes={d.shape(j['text']) for j in past}
    seeds={j['seed'] for j in past}
    fresh=[d.shape(x[-1]) for x in LINES]
    duplicates=[k for k,x in enumerate(fresh) if x in shapes or fresh.count(x)>1]
    assert not duplicates,duplicates
    data={}
    panel=[]
    for idx,(key,meter,bpm,school,text) in enumerate(LINES):
        length=4*Fraction(meter)
        half=':763' in text
        degree=('V' if ':85n3' in text or ':85#3' in text else 'v') if half else 'I'
        tail=text.split()[0].split('*')[0]+'*'+str(length)
        width=len(text.replace('|',' ').split())
        music=' | '.join([text,text,tail]) if half else text
        parsed=d.figures.read(music,key,float(length))
        slots=parsed['slots']
        assert slots[-1].b%12==parsed['tonic'] and not parsed['inferred']
        for bar in music.split('|'):
            assert sum(Fraction(t.split('*')[1]) if '*' in t else 1 for t in bar.split())==length
        for q in range(5):
            seed=523013+idx*71+13*(q%4)
            assert seed not in seeds
            cfg=dict(text=text,key=key,meter=meter,bpm=bpm,school=school,passes=2 if half else 1,
                       instrument='harpsichord' if q!=4 else 'organ',timing='micro',seed=seed)
            if half:cfg['finish']=tail
            desc=old.parse(cfg,degree) if half else dict(width=width,approaches=[],positions=width,root=None,intervals=fresh[idx])
            assert len(slots)==desc['positions']
            desc['bounds']=[[round(z.t*960),round((z.t+z.d)*960),z.b] for z in slots]
            assert data.setdefault(str(idx),desc)==desc
            ctrl=('rise','even','off')[idx%3] if not q else None
            panel.append(dict(design=str(idx),seed=q%4,cfg=cfg,degree=degree,control=ctrl))
    assert len(panel)==120 and len(set(fresh))==24 and 'reader' not in sys.modules
    d.freeze(HERE/'panel.json',panel)
    d.freeze(HERE/'frozen.json',dict(plan=d.digest(HERE/'PLAN.md'),panel=d.digest(HERE/'panel.json'),
         method=d.digest(HERE/'design52.py'),sources=pins,extra=d.digest(prior),earlier_shapes=len(shapes),designs=data))
    print(d.digest(HERE/'frozen.json'),d.digest(HERE/'panel.json'),len(shapes))


if __name__=='__main__':main()
