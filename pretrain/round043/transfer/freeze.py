"""Generate a written schedule with the reference parser only."""
from fractions import Fraction
from hashlib import sha256
from itertools import product
from pathlib import Path
import json,sys

HERE=Path(__file__).resolve().parent
PRE=HERE.parents[1]
PARSER=PRE.parent/'local/round042/player-9dbbd899f0ff'
sys.path[:0]=[str(PARSER),str(PRE/'round042'),str(PRE/'round040/transfer')]
from panel import cases
from freeze import prior,shape,OLD
import figures,figcheck
SEEDS=(431009,431027)
# Key, meter, pace, practice, repeats and body. All finish by returning to the tonic.
LINES=[
 ('Cm','4/4',80,'continuo',2,'C3*2 G2*2 | Bb2:6*2 F3*2 | D3:6*2 Eb3:6*2 | Ab2:763*2 G2:85{}3*2'),
 ('Dm','4/4',75,'diruta',3,'D3*2 A2*2 | C3:6 G2 Bb2*2 | E3:6*2 D3*2 | Bb2:763*2 A2:85{}3*2'),
 ('Am','4/4',84,'couperin',2,'A2*2 C3:6 D3 | B2:6*2 E3 C3:6 | A2 D3*2 B2:6 | F3:763*2 E3:85{}3*2'),
 ('Gm','3/4',72,'santamaria',3,'G2 D3*2 | Bb2:6*2 C3 | A2:6 G2*2 | Eb3:763 D3:85{}3*2'),
 ('Dm','3/4',91,'continuo',2,'D3*2 C3 | G2 Bb2*2 | A2 C3:6 F3:6 | E3:6*2 D3 | Bb2:763*2 A2:85{}3'),
 ('Cm','3/4',77,'couperin',3,'C3*2 F2 | G2 Bb2:6 C3 | F3*2 D3:6 | Ab2:763*1.5 G2:85{}3*1.5'),
 ('Am','6/8',82,'diruta',3,'A2*1.5 C3:6*1.5 | G2*1.5 B2:6*1.5 | D3 A2*2 | F3:763*1.5 E3:85{}3*1.5'),
 ('Gm','6/8',69,'continuo',2,'G2*2 C3 | D3 Bb2:6*2 | A2:6 F3 G2 | Eb3:763*2 D3:85{}3'),
 ('Cm','6/8',73,'santamaria',2,'C3 F3*2 | D3:6*2 G2 | Eb3:6 Bb2:6 G2 | F2*2 C3 | Ab2:763 G2:85{}3*2'),
 ('Dm','2/4',89,'couperin',2,'D3 F3:6 | E3:6 G3 | C3 A2 | D3 E3:6 | Bb2:763 A2:85{}3'),
 ('Gm','2/4',81,'diruta',3,'G2 Bb2:6 | D3 F3 | C3 A2:6 | Eb3:763*2 | D3:85{}3*2'),
 ('Am','2/4',70,'continuo',3,'A2 E3 | G2 C3:6 | D3 A2 | B2:6 D3 | F3:763 E3:85{}3'),
]


def digest(p):return sha256(p.read_bytes()).hexdigest()


def verify(cfg,degree):
    length=4*Fraction(cfg['meter'])
    score=' | '.join([cfg['text']]*cfg['passes']+[cfg['finish']])
    for bar in score.split('|'):
        assert sum(Fraction(tok.split('*')[1]) if '*' in tok else 1 for tok in bar.split())==length,bar
    n=len(cfg['text'].replace('|',' ').split())
    assert 8<=n<=12
    parsed=figures.read(score,cfg['key'],float(length))
    checked=list(figcheck.parse(score,parsed['sig']))
    slots=parsed['slots']
    assert not parsed['inferred'] and len(slots)==len(checked)==cfg['passes']*n+1<=31
    for s,(i,b,t,d,req) in zip(slots,checked,strict=True):
        assert (s.event,s.b,s.t,s.d)==(i,b,t,d)
        assert set(s.must)=={r['pc'] for r in req} and all(s.degrees[r['digit']]==r['pc'] for r in req)
    root=(parsed['tonic']+7)%12
    assert all(s.b%12==parsed['tonic'] for s in slots[::n])
    approaches=list(range(n-2,cfg['passes']*n,n))
    for i in approaches:
        a,b=slots[i:i+2]
        assert a.b==b.b+1 and b.b%12==root
        assert a.degrees=={7:root,6:(root+10)%12,3:(root+5)%12}
        assert b.degrees=={8:root,5:(root+7)%12,3:(root+(4 if degree=='V' else 3))%12}
        assert b.d+b.beat==length and len(a.must)==len(b.must)==3
    return dict(width=n,approaches=approaches,positions=len(slots),root=root,intervals=shape(cfg['text']))


def freeze(path,obj):
    v=(json.dumps(obj,indent=1)+'\n').encode()
    if path.exists():assert path.read_bytes()==v
    else:path.write_bytes(v)


def main():
    assert __debug__ and sys.dont_write_bytecode and 'reader' not in sys.modules
    sources={str(p.relative_to(PRE)):digest(p) for p in [PRE/'round042/panel.py',PRE/'round040/transfer/freeze.py']}
    old={shape(c['text']) for k,c in cases() if ':763' in c['text']}
    for name in (*OLD,'040/transfer/panel','042/transfer/panel'):
        p=PRE/('round'+name+'.json')
        sources[str(p.relative_to(PRE))]=digest(p)
        seen=list(prior(json.loads(p.read_bytes())))
        assert seen and not set(SEEDS)&{c['seed'] for c in seen}
        old.update(shape(c['text']) for c in seen)
    designs={}
    panel=[]
    for key,meter,bpm,school,passes,text in LINES:
        design=f'{key}-{meter}'
        end=text.split()[0].split('*')[0]+'*'+str(4*Fraction(meter))
        for instrument,seed,degree in product(('harpsichord','organ'),SEEDS,('V','v')):
            sign=('n' if key=='Cm' else '#') if degree=='V' else ''
            cfg=dict(text=text.format(sign),passes=passes,finish=end,key=key,meter=meter,bpm=bpm,seed=seed,
                     school=school,timing='micro',instrument=instrument)
            info=verify(cfg,degree)
            assert info['intervals'] not in old,(design,info['intervals'])
            assert designs.setdefault(design,info)==info
            panel.append(dict(design=design,degree=degree,cfg=cfg))
    assert len(designs)==len({s['intervals'] for s in designs.values()})==12
    assert len(panel)==96 and sum(c['cfg']['passes'] for c in panel)==240
    freeze(HERE/'panel.json',panel)
    freeze(HERE/'frozen.json',dict(plan=digest(HERE/'PLAN.md'),method=digest(HERE/'freeze.py'),
                panel=digest(HERE/'panel.json'),seeds=SEEDS,sources=sources,earlier_shapes=len(old),designs=designs))
    print(digest(HERE/'frozen.json'),digest(HERE/'panel.json'),len(old))


if __name__=='__main__':main()
