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
PARSER=PRE.parent/'local/round038/player-16c2763d2d43'
OLD=('028/frozen','028/stream/frozen','028/withdrawal/frozen','035/transfer/panel','038/transfer/panel')
SEEDS=(39127,39181)
# First five positions, then a seventh and its arrival. All preparation tones are explicit.
# Placeholders in the middle stand for three complete bass/figure tokens.
GROUPS=[
    ('Cm','4/4',76,'continuo','C3*2 F2:53*2 | {} {} {}*2 | Ab2:763*2 G2:85{}3*2','C3*4',
     ('Bb2:63 C3:53 Eb3:53', 'D3:63 C3:53 Eb3:53', 'D3:63 F3:53 Bb2:53')),
    ('Dm','3/4',84,'couperin','D3 Bb2:53*2 | {} {} {} | Bb2:763 A2:85{}3*2',None,
     ('C3:63 F3:53 D3:53', 'E3:63 F3:53 D3:53', 'E3:63 G3:53 C3:53')),
    ('Am','6/8',72,'diruta','A2*1.5 B2:63*1.5 | {}*1.5 {}*1.5 | {}*3 | F3:763*1.5 E3:85{}3*1.5',None,
     ('G2:63 A2:53 C3:53', 'D3:53 A2:53 C3:53', 'D3:53 F3:53 D3:53')),
    ('Gm','2/4',90,'santamaria','G2 F2:53 | {}*2 | {} {} | Eb3:763*2 | D3:85{}3*2','G2*2',
     ('Bb2:53 F3:63 G3:53', 'A2:63 F3:63 G3:53', 'A2:63 C3:53 F3:53')),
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
    key=cfg['key']
    length=4*Fraction(cfg['meter'])
    parts=[cfg['text']]*cfg['passes']+([cfg['finish']] if 'finish' in cfg else [])
    music=' | '.join(parts)
    for bar in music.split('|'):
        assert sum(Fraction(tok.split('*')[1]) if '*' in tok else 1 for tok in bar.split())==length
    parsed=figures.read(music,key,float(length))
    checked=list(figcheck.parse(music,parsed['sig']))
    assert not parsed['inferred']
    slots=parsed['slots']
    assert len(slots)==len(checked)==21+int('finish' in cfg)<=24
    for s,(i,b,t,d,req) in zip(slots,checked,strict=True):
        assert (s.event,s.b,s.t,s.d)==(i,b,t,d)
        assert set(s.must)=={r['pc'] for r in req}
        assert all(s.degrees[r['digit']]==r['pc'] for r in req)
    root=(parsed['tonic']+7)%12
    assert all(s.b%12==parsed['tonic'] for s in slots[::7])
    third=4 if degree=='V' else 3
    for i in (6,13,20):
        a,b=slots[i-1:i+1]
        assert a.b==b.b+1 and b.b%12==root
        assert a.degrees=={7:root,6:(root+10)%12,3:(root+5)%12}
        assert b.degrees=={8:root,5:(root+7)%12,3:(root+third)%12}
        assert len(a.must)==len(b.must)==3
        before=slots[i-4:i-1]
        for candidates in ('pcs','must'):
            assert [root in getattr(s,candidates) for s in before]==[False]*(3-depth)+[True]*depth
        assert root not in slots[i-5].pcs
        if depth:assert any(before[-1].degrees.get(k)==root for k in (3,5))
    return dict(depth=depth,positions=len(slots),root=root,
            prior_degree=[next((k for k,v in s.degrees.items() if v==root),None) for s in slots[2:5]],
            intervals=shape(cfg['text']))


def make():
    assert __debug__ and sys.dont_write_bytecode,'use python -IB'
    files=json.loads((PARSER/'r038/manifest.json').read_bytes())['files']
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
    for key,meter,bpm,school,body,finish,triplet in GROUPS:
        assert triplet[0].split()[1:]==triplet[1].split()[1:]
        for depth,middle in zip((3,2,0),triplet,strict=True):
            name=f'{key}-{meter}-{depth}'
            for instrument,seed,degree in product(('harpsichord','organ'),SEEDS,('V','v')):
                third=('n' if key=='Cm' else '#') if degree=='V' else ''
                text=body.format(*middle.split(),third)
                cfg=dict(text=text,passes=3,key=key,instrument=instrument,seed=seed,school=school,bpm=bpm,
                         meter=meter,timing='micro')
                if finish:cfg['finish']=finish
                info=verify(cfg,degree,depth)
                assert info['intervals'] not in earlier,(name,info)
                assert designs.setdefault(name,info)==info
                cases.append(dict(design=name,degree=degree,cfg=cfg))
                roles.update(('return','return','pre-ending' if finish else 'terminal'))
    assert len(designs)==len({d['intervals'] for d in designs.values()})==12
    assert len(cases)==96 and roles=={'return':192,'pre-ending':48,'terminal':48}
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
