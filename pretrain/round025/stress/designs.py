"""Deliberately difficult original fast 2/4 contours. Freeze the complete grid before testing."""
from hashlib import sha256
import ast
import json
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OLD=HERE.parent/'anticipate'
R24=ROOT/'pretrain/round024'
PLAYER=ROOT/'local/round024/player-5ac06f1b0ab5'
PIN='5ac06f1b0ab530d76316ace320ec006959fe39e583388021b2935e87de5644e3'
OUT=ROOT/'local/round025/stress'
FROZEN='34998099e1d90cdc7dc711b481bdff9318945e4e7ded9837825fd5fd0190e9d6'
SEED=25636

# Each approach ends with a physical bass a semitone above the local fifth.
SCORES=(
    ('near','arch','Cm','C3 Eb3:6 | F3*2 | C3 Bb2 | F2:6*2 | Ab2:763*2 | G2:'),
    ('near','circle','Cm','C3 A2:6 | D3:6*2 | C3 Bb2 | F2:6*2 | Ab2:763*2 | G2:'),
    ('near','drop','Cm','Eb3 F2 | G3:n3*2 | C3 Bb2 | F2:6*2 | Ab2:763*2 | G2:'),
    ('near','neighbour','Cm','F3 D3:6 | G3:n3*2 | C3 Bb2 | F2:6*2 | Ab2:763*2 | G2:'),
    ('near','rise','Bm','B2 D3:6 | E3*2 | B2 A2 | E3:6*2 | G3:763*2 | F#3:'),
    ('near','answer','Bm','D3 A2 | F#3:#*2 | B2 A2 | E3:6*2 | G3:763*2 | F#3:'),
    ('near','pedal','Bm','F#2 B2:64 | F#3:#*2 | B2 A2 | E3:6*2 | G3:763*2 | F#3:'),
    ('near','fall','Bm','E3 D3 | C#3:6*2 | B2 A2 | E3:6*2 | G3:763*2 | F#3:'),
    ('preparation','bass_fourth','Cm','C3 F2 | G3:n3*2 | Eb3 F3:64 | F2:863*2 | Ab2:763*2 | G2:'),
    ('preparation','first_inversion','Cm','C3 Eb3:6 | G2:n3*2 | C3 D3:6 | F2:6*2 | Ab2:763*2 | G2:'),
    ('preparation','root_position','Cm','Eb3 Bb2 | F3*2 | C3 Bb2 | D3:53*2 | Ab2:763*2 | G2:'),
    ('preparation','second_inversion','Cm','C3 D3:6 | Eb3*2 | D3 Bb2 | Ab2:64*2 | Ab2:763*2 | G2:'),
    ('preparation','high_fourth','Bm','D3 C#3:6 | B2*2 | E3 A2 | G2:64*2 | G3:763*2 | F#3:'),
    ('preparation','diminished','Bm','B2 E3 | A2*2 | D3 A2 | C#3:53*2 | G3:763*2 | F#3:'),
    ('preparation','upper_sixth','Bm','F#2:# B2 | D3*2 | B2 C#3:6 | E3:863*2 | G3:763*2 | F#3:'),
    ('preparation','return','Bm','B2 C#3:6 | D3*2 | B2 E3:64 | E3:6*2 | G3:763*2 | F#3:'),
    ('spacing','dotted','Cm','D3:6*1.5 Eb3:6*.5 | G3:n3*2 | C3*1.5 Bb2*.5 | F2:6*2 | Ab2:763*2 | G2:'),
    ('spacing','offbeat','Cm','C3*.5 Bb2*1.5 | G2:n3*2 | C3*.5 Bb2*1.5 | F2:6*2 | Ab2:763*2 | G2:'),
    ('spacing','cross','Cm','Eb3:6 D3:6 | C3*2 | G3:n3 Bb2 | F3:6*2 | Ab2:763*2 | G2:'),
    ('spacing','raised','Bm','B2*1.5 A2*.5 | D3*2 | F#3:# A2 | E2:6*2 | G3:763*2 | F#3:'),
    ('spacing','high_descent','Bm','E2 D3 | F#3:#*2 | B3 A3 | E3:6*2 | G3:763*2 | F#3:'),
    ('spacing','low_descent','Dm','D3 F2 | G2*2 | D3 C3 | G2:863*2 | Bb2:763*2 | A2:'),
    ('spacing','octave','Am','A2 B2:6 | C3*2 | E3:# G3 | D3:6*2 | F3:763*2 | E3:'),
    ('spacing','compact','Em','E3 C3 | B2:#*2 | E3 D3 | A3:863*2 | C3:763*2 | B2:'),
)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def save(path,data):
    path.write_text(json.dumps(data,allow_nan=False,sort_keys=True,indent=1)+'\n')


def draw_set():
    # decisions.grip_path samples backwards from the terminal grip.
    def numbers(seed):
        return np.random.default_rng(seed+9089).random(5)
    target=numbers(SEED)
    ranked=sorted((float(np.linalg.norm(numbers(s)-target)),s) for s in range(30001,38001))
    for j,(group,name,key,line) in enumerate(SCORES):
        old=('harpsichord','organ')
        choices=[('known',SEED,inst) for inst in old]+[
            ('matched',ranked[j][1],old[j%2]),('other',28500+j*17,old[(j+1)%2])]
        for mode,seed,inst in choices:
            for degree in ('V','v'):
                third='853' if degree=='v' else '85n3' if key=='Cm' else '85#3'
                cfg=dict(text=line+third+'*2',key=key,bpm=106,seed=seed,meter='2/4',
                         school='diruta',timing='micro',instrument=inst,florid=1)
                yield dict(group=group,name=name,mode=mode,degree=degree,cfg=cfg)


def written():
    sys.path.insert(0,str(PLAYER))
    import figures
    def pattern(text,key,meter):
        result=figures.read(text,key,meter)
        bass=[m for m,*_ in result['events']]
        return tuple(m-bass[0] for m in bass)
    def literals(path,field):
        for node in ast.parse(path.read_text()).body:
            if isinstance(node,ast.Assign) and getattr(node.targets[0],'id',None)==field:
                return ast.literal_eval(node.value)
        raise ValueError(field)
    def end(key):
        return '85n3' if key in ('Cm','Fm') else '85#3'
    seen=set()
    for label,length in [('SHORT',2),('LINES',3)]:
        for key,line in literals(R24/'check_compound.py',label).items():
            seen.add(pattern(line+end(key)+'*'+str(length),key,length))
    for _,key,meter,line,length in literals(OLD/'panel.py','FRESH'):
        m,d=map(int,meter.split('/'))
        seen.add(pattern(line+end(key)+'*'+str(length),key,4*m/d))
    for _,key,line in literals(OLD/'pressure.py','LINES'):
        seen.add(pattern(line+end(key)+'*2',key,2))
    for _,name,key,line in SCORES:
        seq=pattern(line+end(key)+'*2',key,2)
        assert seq not in seen,name
        seen.add(seq)
    return sorted(seen)


def bindings():
    manifest=json.loads((PLAYER/'r024/manifest.json').read_bytes())
    assert manifest['sha256']==PIN and digest(OLD/'anticipate25.py')==FROZEN
    assert all(digest(PLAYER/k)==v for k,v in manifest['files'].items())
    assert len({row[1] for row in SCORES})==len(SCORES)==24
    lines=written()
    grid=list(draw_set())
    assert len(grid)==192
    return dict(archive=PIN,law=FROZEN,distinct_contours=len(lines),
                plan=digest(HERE/'PLAN.md'),code=digest(HERE/'designs.py'),requests=grid)


if __name__=='__main__':
    evidence=bindings()
    save(HERE/'frozen.json',evidence)
    print(len(evidence['requests']),evidence['distinct_contours'])
