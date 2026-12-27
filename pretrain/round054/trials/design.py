"""Notation lock. No invocation of the keyboard reader."""
from pathlib import Path
from fractions import Fraction
import sys,json,runpy
HERE=Path(__file__).resolve().parent
PRE=HERE.parents[1]
sys.path.insert(0,str(PRE/'round049/transfer'))
from design49 import historic,d
# Ids 2/6/10 are the repeat and stream controls. Even ids use a separate finish.
LINES=[
 ('F','3/4',68,'continuo','F2*3 | G2*3 | Bb2*3 | A2:6 D3*2 | C3*3 | F3*3'),
 ('D','3/4',78,'couperin','D3*3 | G2*3 | B2*3 | E3*2 F#3:6 | G3*3 | A2*3 | D3*3'),
 ('Cm','3/4',73,'diruta','C3*3 | Bb2*3 | Eb3*3 | F3 D3:6*2 | Ab2:763*3 | G2:85n3*3 | C3*3'),
 ('G','3/4',91,'santamaria','G2*3 | A2*3 | E3*2 B2:6 | C3*3 | D3*3 | G2*3'),
 ('Am','4/4',82,'couperin','A2*4 | F3*4 | D3*4 | B2:6*2 C3*2 | D3*4 | E3:5#3*4 | A2*4'),
 ('F','4/4',74,'diruta','F3*4 | Bb2*4 | G2*4 | D3*2 A2:6*2 | Bb2*4 | C3*4 | F2*4'),
 ('C','4/4',87,'santamaria','C3*4 | D3*4 | A2*4 | F3*2 E3:6*2 | D3*4 | G2*4 | C3*4'),
 ('Dm','4/4',65,'continuo','D3*4 | A2*4 | F3*2 G2*2 | E3:6*4 | Bb2:763*4 | A2:85#3*4 | D3*4'),
 ('D','6/8',83,'diruta','D3*3 | B2*3 | G2*3 | F#3:6*1.5 E3*1.5 | A2*3 | D3*3'),
 ('C','6/8',89,'santamaria','C3*3 | F3*3 | A2*3 | E3:6*1.5 C3*1.5 | D3*3 | G3*3 | C3*3'),
 ('Gm','6/8',71,'continuo','G2*3 | Bb2*3 | C3*3 | F3*1.5 A2:6*1.5 | Eb3:763*3 | D3:85#3*3 | G2*3'),
 ('Am','6/8',76,'couperin','A2*3 | D3*3 | G2*3 | C3*1.5 B2:6*1.5 | E3:5#3*3 | A2*3'),
]
def main():
    assert __debug__ and sys.dont_write_bytecode
    sources=json.loads((PRE/'round052/transfer/frozen.json').read_bytes())['sources']
    for name in ('052/transfer/panel','054/behavior/panel'):
        sources[name]=d.digest(PRE/('round'+name+'.json'))
    past=[j for _,j in d.cases()]
    for name,h in sources.items():
        path=PRE/('round'+name+'.json')
        assert d.digest(path)==h
        payload=json.loads(path.read_bytes())
        if name.startswith('033'):past.extend(dict(j,seed=-1) for j in payload['grounds'])
        else:past.extend(historic(payload))
    past.extend(cfg for _,cfg in runpy.run_path(str(PRE/'round051/panel.py'))['cases']())
    seen={d.shape(q['text']) for q in past}
    panel=[]
    fresh=set()
    for i,(key,meter,bpm,school,music) in enumerate(LINES):
        body,tail=map(str.strip,music.rsplit('|',1))
        text=music if i%2 else body
        shape={d.shape(text),d.shape(music)}
        assert not (shape & (fresh|seen)),(i,shape&(fresh|seen))
        fresh.update(shape)
        seed=547013+i*79
        assert not {seed,seed+37}&{j['seed'] for j in past}
        width=4*Fraction(meter)
        notes=body.replace('|',' ').split()
        for bar in music.split('|'):
            assert sum(Fraction(t.split('*')[1]) if '*' in t else 1 for t in bar.split())==width
        x=d.figures.read(music,key,float(width))
        sl=x['slots']
        assert not x['inferred'] and len(sl)==len(notes)+1
        assert sl[-1].b%12==x['tonic'] and sl[-2].b%12==(x['tonic']+7)%12
        assert all(':' not in t for t in notes[:2])
        assert all(s.d==width for s in sl[:2]) and sl[0].b!=sl[1].b
        for inst in ('harpsichord','organ'):
            cfg=dict(key=key,meter=meter,bpm=bpm,school=school,instrument=inst,timing='micro',closing='key')
            one=dict(cfg,seed=seed,passes=1,text=text)
            if i%2==0:one['finish']=tail
            jobs=dict(single=one)
            if i in (2,6,10):
                jobs.update(whole=dict(cfg,seed=seed+37,text=body,passes=2,finish=tail),
                            lead=dict(cfg,seed=seed,text=body,passes=1,finish=' '.join(notes[:2])),
                            return_=dict(cfg,seed=seed+37,text=body,passes=1,finish=tail))
            panel.append(dict(line=i,width=len(notes),seventh='763' in body,jobs=jobs))
    assert len(panel)==24 and 'reader' not in sys.modules
    d.freeze(HERE/'panel.json',panel)
    d.freeze(HERE/'frozen.json',dict(plan=d.digest(HERE/'PLAN.md'),method=d.digest(HERE/'design.py'),
              earlier_shapes=len(seen),sources=sources,panel=d.digest(HERE/'panel.json')))
    print(d.digest(HERE/'frozen.json'),d.digest(HERE/'panel.json'),len(seen))

if __name__=='__main__':main()
