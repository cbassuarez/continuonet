"""Original grounds for closed, open and explicit clauses."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bench import *
import figures

LINES=(
 ('down','C','2/4','C3 B2:6 | A2 F2 | D3 G2','C3*2'),
 ('high','G','2/4','G3 E3 | C3 B2:6 | A2 D3','G2*2'),
 ('up','Dm','2/4','D2 F2:6 | G2 Bb2 | G3 A2:#','D3*2'),
 ('repeat','D','3/4','D3 F#3:6*2 | E3 A2*2 | E2 A2*2','D3*3'),
 ('middle','Am','3/4','A2*2 C3 | G3*2 F3 | D3*2 E3:#','A3*3'),
 ('last','F','3/4','F3*2 D3 | Bb2*2 G2 | A2:6*2 C3','F3*3'),
 ('long','Em','6/8','E2*1.5 A2*1.5 | B2*1.5 G2*1.5 | A3*1.5 B3:#*1.5','E3*3'),
 ('cycle','F','6/8','F3*1.5 C3*1.5 | D3*1.5 A2*1.5 | G2*1.5 C3*1.5','F2*3'),
 ('low','G','6/8','G2*1.5 A2*1.5 | C3*1.5 B2:6*1.5 | C3*1.5 D3*1.5','G2*3'),
 ('pivot','Bm','4/4','B2*2 A2 G2 | F#2*2 C#3:6 F#3:#','B2*4'),
 ('third','C','4/4','C3 E3:6 F3*2 | A3 D3 G2*2','C3*4'),
 ('answer','Dm','4/4','D3*2 E3 G3 | F3*2 E3 A3:#','D3*4'),
 ('support','G','2/4','G3 A3 | B3 C3 | D3 A2','D3*2 G2*2'),
 ('fall','D','2/4','D3 A2 | G2 D3 | B2 E2','A2*2 D3*2'),
 ('below','F','2/4','F2 A2 | C3 D3 | Bb2 G3','C3*2 F2*2'),
 ('invert','C','3/4','C3*2 E3:6 | A3*2 F3 | G2*2 D3','G2*3 C3*3'),
 ('second','G','3/4','G3 C3*2 | D3 G2*2 | C3 A2*2','D3*3 G3*3'),
 ('above','Am','3/4','A3*2 E3 | C3*2 D3 | F3*2 B2:6','E2:#*3 A2*3'),
 ('odd','Dm','6/8','D2*1.5 A2*1.5 | G3*1.5 Bb3*1.5 | A3*1.5 E3:6*1.5','A2:#*3 D3*3'),
 ('through','C','6/8','C3*1.5 E3*1.5 | F2*1.5 G2*1.5 | E2:6*1.5 D3*1.5','G2*3 C3*3'),
 ('mixed','F','6/8','F3*1.5 C3*1.5 | D3*1.5 G3*1.5 | Bb2*1.5 G2*1.5','C3*3 F3*3'),
 ('early','G','4/4','G3*2 D3 E3 | C3 A2*2 B2:6','D3*4 G2*4'),
 ('slope','C','4/4','C3*2 E3 G3 | F3*2 E3 D3','G2*4 C3*4'),
 ('late','Em','4/4','E3 G3 A3*2 | C3 B2 F#2:6*2','B2:#*4 E3*4'),
)

CLAUSES=(
    ('clause_a','C','2/4','C3 E3 | F3 G2 | C3 D3 | E3 A2 | F2 G2 | C3*2',5),
    ('clause_b','G','2/4','G3 D3 | C3 D3 | G2 A2 | B2 C3 | A2 D3 | G3*2',5),
    ('clause_c','Am','3/4','A2 C3 D3 | E3:#*3 | A2*3 | D3*2 F3 | E3:#*3 | A2*3',5),
    ('clause_d','F','3/4','F2*2 A2 | C3*3 | F3*3 | E3:6 D3 C3 | G2 C3*2 | F3*3',4),
    ('clause_e','Em','6/8','E3*1.5 D3*1.5 | C3*1.5 B2:#*1.5 | E2*3 | A2*1.5 G2*1.5 | B2:#*3 | E3*3',5),
    ('clause_f','D','6/8','D2*1.5 F#2:6*1.5 | G2*1.5 A2*1.5 | D3*3 | B2*1.5 E3*1.5 | A2*3 | D3*3',5),
    ('clause_g','Dm','4/4','D3*2 G2 A2:# | D3*4 | F3 E3 D3 Bb2 | G2*2 A2:#*2 | D3*4',4),
    ('clause_h','C','4/4','C3 D3 E3 F3 | D3*2 G2*2 | C3*4 | F2 G2 A2 F2 | D3 G2 C3*2',7),
)


def relative(key,meter,text):
    n,d=map(int,meter.split('/'))
    p=[s.b for s in figures.read(text,key,n*4/d)['slots']]
    return tuple(m-p[0] for m in p)


def fresh():
    seen={relative(c['key'],c['meter'],c['text']) for q in previous() for c in [q['cfg']]}
    for j,(name,key,meter,text,extra) in enumerate(LINES+CLAUSES):
        v=relative(key,meter,text)
        assert v not in seen,name
        seen.add(v)
        group='closed' if j<12 else 'open' if j<24 else 'marked'
        for k in range(2 if j>=24 else 4):
            config=dict(text=text,key=key,meter=meter,florid=(0,.25,.55,1)[k],
                 school=('continuo','couperin','diruta','santamaria')[k],
                 instrument=('harpsichord','organ')[(j+k)%2],seed=28011+4*j+k,
                 bpm=(92,108,76,102)[k],timing='micro')
            if group=='marked':
                config['clauses']=[extra]
            else:
                config.update(passes=3,finish=extra)
            yield dict(group=group,name=name,cfg=config)


def freeze():
    check()
    items=list(fresh())
    assert len(items)==112
    files=['hand28.py','evaluate.py','bench.py','designs.py','PLAN.md','CONFIRM.md','DECISIONS.md']
    return dict(player=PIN,files={k:digest(HERE/k) for k in files},items=items)


if __name__=='__main__':
    save(HERE/'frozen.json',freeze())
