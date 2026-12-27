"""Bind all score requests before candidate evaluation."""
import sys
import json
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from trace26 import HERE,OLD,PIN,check,panel,digest,save
import figures

LINES=(
    ('opening','repeat_fourth','Bm',2,'E3 D3 | G2*2 | B2 A2 | E3:6*2 | G3:763*2 | F#3:'),
    ('opening','wide_entry','Bm',2,'B2 E3 | C#3:6*2 | B2 A2 | E3:6*2 | G3:763*2 | F#3:'),
    ('opening','low_answer','Cm',2,'C3*.5 Bb2*1.5 | Eb3:6*2 | C3*.5 Bb2*1.5 | F2:6*2 | Ab2:763*2 | G2:'),
    ('opening','inversion','Cm',2,'C3*.5 D3:6*1.5 | G2:n3*2 | C3*.5 Bb2*1.5 | F2:6*2 | Ab2:763*2 | G2:'),
    ('support','sixth','Bm',2,'E3 D3 | C#3:6*2 | B2 C#3:6 | E3:6*2 | G3:763*2 | F#3:'),
    ('support','third','Bm',2,'E3 D3 | C#3:6*2 | B2 D3:6 | E3:6*2 | G3:763*2 | F#3:'),
    ('support','step_up','Cm',2,'C3*.5 Bb2*1.5 | G2:n3*2 | C3*.5 D3:6*1.5 | F2:6*2 | Ab2:763*2 | G2:'),
    ('support','colour','Cm',2,'C3*.5 Bb2*1.5 | G2:n3*2 | F2*.5 Bb2*1.5 | F2:6*2 | Ab2:763*2 | G2:'),
    ('register','below','Bm',2,'E3 D3 | C#3:6*2 | B2 A2 | E2:6*2 | G3:763*2 | F#3:'),
    ('register','change','Bm',2,'E3 D3 | C#3:6*2 | B2 A2 | G2:64*2 | G3:763*2 | F#3:'),
    ('register','above','Cm',2,'C3*.5 Bb2*1.5 | G2:n3*2 | C3*.5 Bb2*1.5 | F3:6*2 | Ab2:763*2 | G2:'),
    ('register','hold','Cm',2,'C3*.5 Bb2*1.5 | G2:n3*2 | C3*.5 Bb2*1.5 | Ab2:64*2 | Ab2:763*2 | G2:'),
    ('other','dotted','Am',2,'D3*.5 C3*1.5 | B2:6*2 | A2 E3:# | D3:6*2 | F3:763*2 | E3:'),
    ('other','split','Em',2,'E3 B2:# | E3*2 | C3*.5 D3*1.5 | A2:6*2 | C3:763*2 | B2:'),
    ('other','triple','Bm',3,'E3 D3*2 | C#3:6*3 | B2 A2*2 | D3*3 | G3:763*3 | F#3:'),
    ('other','return','Cm',3,'C3*.5 Bb2*2.5 | G2:n3*3 | Eb3*.5 Bb2*2.5 | F2:6*3 | Ab2:763*3 | G2:'),
)


def old():
    return json.loads((OLD/'frozen.json').read_bytes())['requests']


def relative(text,key,meter):
    s=figures.read(text,key,meter)
    b=[x.b for x in s['slots']]
    return tuple(p-b[0] for p in b)


def fresh():
    seen={relative(s['cfg']['text'],s['cfg']['key'],2) for s in old()}
    assert len(seen)==24
    for j,(group,name,key,d,prefix) in enumerate(LINES):
        order=(35239,25636) if key in ('Bm','Am') else (37482,25636)
        contour=relative(prefix+'853*'+str(d),key,d)
        assert contour not in seen, name
        seen.add(contour)
        for i,seed in enumerate((*order,41207+31*j)):
            inst='organ' if not i else 'harpsichord' if i==1 or j%2 else 'organ'
            for degree in ('V','v'):
                quality='853' if degree=='v' else '85n3' if key=='Cm' else '85#3'
                cfg=dict(key=key,meter=str(d)+'/4',bpm=106,seed=seed,school='diruta',timing='micro',
                         florid=1,instrument=inst,text=prefix+quality+'*'+str(d))
                yield dict(name=name,group=group,mode='fresh' if i==2 else 'targeted',
                           degree=degree,cfg=cfg)


def controls():
    old_rows=old()
    results=json.loads((OLD/'results.json').read_bytes())['results']
    for s,r in zip(old_rows,results,strict=True):
        if s['name']=='first_inversion' and s['mode']=='known' or (
              s['name']=='diminished' and s['mode'] in ('other','matched')):
            yield dict(s,expected=r['result'])
    cfg=dict(meter='4/4',bpm=80,timing='micro',seed=71102)
    for name,options in [
        ('ordinary',dict(text='C3*2 F2:6*2 | G2:7*2 C3*2',key='C')),
        ('short312',dict(text='E3:53*2 F#3:#3*2 G3:6*2 | F#3:#3*3',key='Bm',meter='3/4')),
        ('plain',dict(text='C3*2 F2:6*2 | Ab2:6*2 G2:85n3*2',key='Cm')),
        ('inside',dict(text='C3*2 F2:6*2 | Ab2:763*2 G2:85n3*2 | C3*4',key='Cm')),
        ('reference',dict(text='C3*2 F2:6*2 | Ab2:763*2 G2:85n3*2',key='Cm',study=dict(mode='reference')))]:
        yield dict(name=name,group='control',mode='old',degree=None,cfg=dict(cfg,**options))


def freeze():
    check()
    dev=panel()
    test=list(fresh())
    control=list(controls())
    assert len(dev)==8 and len(test)==96 and len(control)==13
    files=['PLAN.md','PANEL.md','binds26.py','trace26.py','panel26.py','evaluate26.py']
    return dict(pin=PIN,files={k:digest(HERE/k) for k in files},
                development=dev,controls=control,new=test)


if __name__=='__main__':
    save(HERE/'frozen.json',freeze())
