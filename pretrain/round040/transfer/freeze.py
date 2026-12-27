"""Construct and verify the written panel without loading a player or any learned weights."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import re
import sys

HERE=Path(__file__).resolve().parent
PRE=HERE.parents[1]
PARSER=PRE.parent/'local/round039/player-4229d35dfbfe'
OLD=('028/frozen','028/stream/frozen','028/withdrawal/frozen','035/transfer/panel','038/transfer/panel','039/transfer/panel')
SEEDS=(40117,40153)
# Key, metric signature, quarter pulse, practice, consecutive preparatory chords,
# passes, written body, separate tonic ending or a terminal arrival.
LINES=[
 ('Cm','4/4',81,'continuo',0,2,'C3 F3:6*2 Eb3:53 | D3:63*2 Bb2:53 F2 | Ab2:763*3 G2:85{}3','C3*4'),
 ('Dm','4/4',74,'santamaria',1,3,'D3*2 E3:63 G3 | E3:63 C3:53 D3:53*2 | Bb2:763*2 A2:85{}3*2',None),
 ('Am','4/4',88,'couperin',2,3,'A2 C3:53*2 B2:63 | D3:53*2 C3:53 A2:53 | F3:763 E3:85{}3*3','A2*4'),
 ('Gm','4/4',68,'diruta',3,2,'G2*2 A2:63*2 | C3 F3:63 G3:53 Bb2:53 | Eb3:763*4 | D3:85{}3*4',None),
 ('Cm','3/4',92,'diruta',1,2,'C3*2 Ab2:53 | F2*2 D3:63 | F3:53 Eb3:53*2 | Ab2:763*1.5 G2:85{}3*1.5',None),
 ('Dm','3/4',85,'continuo',2,3,'D3*1.5 F3:53*1.5 | G3:53 C3:63 D3:53 | Bb2:763*2 A2:85{}3','D3*3'),
 ('Am','3/4',70,'santamaria',3,2,'A2*2 D3 | B2:63*2 G2:63 | C3:53 A2:53*2 | F2:763*3 | E2:85{}3*3','A2*3'),
 ('Gm','3/4',99,'couperin',0,3,'G2 Bb2:6 D3:53 | Eb3:53 F3:53*2 | C3:53*2 A2:63 | Eb3:763 D3:85{}3*2',None),
 ('Cm','6/8',77,'couperin',2,3,'C3*3 | F3:53*1.5 Bb2:53*1.5 | Eb3:53*1.5 C3:53*1.5 | Ab2:763*1.5 G2:85{}3*1.5',None),
 ('Dm','6/8',80,'diruta',3,2,'D3*1.5 A2:53*1.5 | G2*3 | C3:63 D3:53 F3:53 | Bb2:763*2.5 A2:85{}3*.5','D3*3'),
 ('Am','6/8',64,'continuo',0,2,'A2*1.5 E3:53*1.5 | C3:53 B2:63*2 | F3:53*1.5 D3*1.5 | F3:763*3 | E3:85{}3*3',None),
 ('Gm','6/8',74,'santamaria',1,3,'G2*1.5 D3:53*1.5 | Bb2:6*3 | C3:53 F3:53 Bb2:53 | Eb3:763*2 D3:85{}3','G2*3'),
 ('Cm','2/4',93,'santamaria',3,3,'C3 D3:63 | Eb3:53*2 | Bb2:63 C3:53 | Ab2:763*2 | G2:85{}3*2','C3*2'),
 ('Dm','2/4',78,'couperin',0,2,'D3*2 | F3:6 E3:63 | G3:53*2 | C3:53*2 | Bb2:763 A2:85{}3',None),
 ('Am','2/4',86,'diruta',1,3,'A2 D3 | E3:53*2 | G2:53*2 | B2:63 C3:53 | F3:763*.5 E3:85{}3*1.5',None),
 ('Gm','2/4',73,'continuo',2,2,'G2*2 | Eb3:53 C3:53 | G2:53*2 | Bb2:53*2 | Eb3:763*1.5 D3:85{}3*.5','G2*2'),
]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def prior(o):
    if isinstance(o,dict):
        if ':763' in str(o.get('text','')) and 'seed' in o:
            yield o
        for v in o.values():yield from prior(v)
    if isinstance(o,list):
        for v in o:yield from prior(v)


def shape(text):
    names=re.findall(r'(?<!\w)([A-G])([#bn]?)[1-5](?!\d)',text)
    notes=['C D EF G A B'.index(letter)+{'#':1,'b':-1}.get(acc,0) for letter,acc in names]
    assert len(notes)>=2,text
    return tuple((b-a)%12 for a,b in zip(notes,notes[1:]))


def verify(cfg,degree,depth):
    import figures,figcheck
    length=4*Fraction(cfg['meter'])
    count=len(cfg['text'].replace('|',' ').split())
    arrivals=[count*(k+1)-1 for k in range(cfg['passes'])]
    parts=[cfg['text']]*cfg['passes']+([cfg['finish']] if 'finish' in cfg else [])
    music=' | '.join(parts)
    for bar in music.split('|'):
        assert sum(Fraction(tok.split('*')[1]) if '*' in tok else 1 for tok in bar.split())==length
    parsed=figures.read(music,cfg['key'],float(length))
    checked=list(figcheck.parse(music,parsed['sig']))
    slots=parsed['slots']
    assert not parsed['inferred'] and len(slots)==len(checked)==count*cfg['passes']+int('finish' in cfg)<=28
    for s,(i,b,t,d,req) in zip(slots,checked,strict=True):
        assert (s.event,s.b,s.t,s.d)==(i,b,t,d)
        assert set(s.must)=={r['pc'] for r in req} and all(s.degrees[r['digit']]==r['pc'] for r in req)
    root=(parsed['tonic']+7)%12
    assert all(s.b%12==parsed['tonic'] for s in slots[::count])
    third=4 if degree=='V' else 3
    for i in arrivals:
        a,b=slots[i-1:i+1]
        assert a.b==b.b+1 and b.b%12==root
        assert a.degrees=={7:root,6:(root+10)%12,3:(root+5)%12}
        assert b.degrees=={8:root,5:(root+7)%12,3:(root+third)%12}
        assert len(a.must)==len(b.must)==3
        assert b.beat+b.d==length
        assert root not in slots[i-2-depth].pcs
        assert all(root in s.must for s in slots[i-depth-1:i-1])
    return dict(depth=depth,positions=len(slots),root=root,arrivals=arrivals,
                intervals=shape(cfg['text']),offset=b.beat,duration=b.d)


def make():
    assert __debug__ and sys.dont_write_bytecode
    files=json.loads((PARSER/'r039/manifest.json').read_bytes())['files']
    parser={k:digest(PARSER/k) for k in ('figures.py','train.py','figcheck.py')}
    assert all(files[k]==v for k,v in parser.items())
    sys.path.insert(0,str(PARSER))
    earlier=set()
    sources={}
    for name in OLD:
        path=PRE/('round'+name+'.json')
        configs=list(prior(json.loads(path.read_bytes())))
        assert configs and not set(SEEDS)&{c['seed'] for c in configs}
        values={shape(c['text']) for c in configs}
        sources[name]=dict(sha256=digest(path),requests=len(configs),distinct=len(values))
        earlier.update(values)
    cases=[]
    designs={}
    roles=Counter()
    for key,meter,bpm,school,depth,passes,body,finish in LINES:
        name=f'{key}-{meter}'
        for instrument,seed,degree in product(('harpsichord','organ'),SEEDS,('V','v')):
            third=('n' if key=='Cm' else '#') if degree=='V' else ''
            cfg=dict(text=body.format(third),passes=passes,key=key,instrument=instrument,seed=seed,
                     school=school,bpm=bpm,meter=meter,timing='micro')
            if finish:cfg['finish']=finish
            info=verify(cfg,degree,depth)
            assert info['intervals'] not in earlier,(name,info)
            assert designs.setdefault(name,info)==info
            cases.append(dict(design=name,degree=degree,cfg=cfg))
            roles.update(['return']*(passes-1)+['pre-ending' if finish else 'terminal'])
    assert len(designs)==len({d['intervals'] for d in designs.values()})==16
    assert len(cases)==128 and roles=={'return':192,'pre-ending':64,'terminal':64}
    assert 'reader' not in sys.modules
    return cases,dict(plan=digest(HERE/'PLAN.md'),method=digest(HERE/'freeze.py'),parser=parser,
                      sources=sources,earlier_shapes=len(earlier),roles=roles,seeds=SEEDS,designs=designs)


def freeze(path,obj):
    raw=(json.dumps(obj,indent=1)+'\n').encode()
    if path.exists():assert raw==path.read_bytes(),path
    else:path.write_bytes(raw)


if __name__=='__main__':
    cases,manifest=make()
    freeze(HERE/'panel.json',cases)
    manifest['panel']=digest(HERE/'panel.json')
    freeze(HERE/'frozen.json',manifest)
    print(manifest['panel'],len(cases),manifest['earlier_shapes'],manifest['roles'])
