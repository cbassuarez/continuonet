"""Freeze independent designs before importing either player."""
from pathlib import Path
import json,runpy,sys
D=Path(__file__).resolve().parent
PRE=D.parents[1]
sys.path.insert(0,str(PRE/'round049/transfer'))
from design49 import d,historic,old
PREV='865733855cd218d0f195bb9e440c67456550ca37b19c28fbddd69e5978dd5cf6'
LINES=[
 ('Cm',75,'continuo','C3*3 | F3*3 | Bb2 Eb3 D3:6 | Ab2:763*1.5 G2:85{}3*1.5'),
 ('Gm',83,'diruta','G2*3 | C3*3 | A2:6*1.5 Bb2*1.5 | Eb3:763*2 D3:85{}3'),
 ('Cm',73,'diruta','C3 Eb3 G2 | F3 D3:6 Bb2 | Ab2:763*3 | G2:85{}3*3'),
 ('Dm',79,'continuo','D3 F3:6 E3:6 | A2 G2 C3 | Bb2:763*3 | A2:85{}3*3')]
def main():
    src=PRE/'round059/transfer/frozen.json'
    assert __debug__ and sys.dont_write_bytecode and d.digest(src)==PREV
    latest=json.loads(src.read_bytes())
    prev=PRE/'round057/transfer/frozen.json'
    assert d.digest(prev)==latest['previous']
    frozen=json.loads(prev.read_bytes())
    past=[q for _,q in d.cases()]
    files={**frozen['sources'],'057/transfer/panel':frozen['panel'],'059/transfer/panel':latest['panel']}
    for name,pin in files.items():
        path=PRE/('round'+name+'.json')
        assert d.digest(path)==pin
        payload=json.loads(path.read_bytes())
        past.extend(historic(payload) if not name.startswith('033') else (dict(g,seed=-1) for g in payload['grounds']))
    past.extend(q for _,q in runpy.run_path(str(PRE/'round051/panel.py'))['cases']())
    used={d.shape(q['text']) for q in past};seeds={q['seed'] for q in past}
    designs=[];panel=[];bodies=set()
    for j,(key,bpm,school,text) in enumerate(LINES):
        seed=611519+101*j
        assert seed not in seeds
        finish=text.split()[0].split('*')[0]+'*3'
        for degree in ['V','v']:
            sign=('n' if key=='Cm' else '#') if degree=='V' else ''
            body=text.format(sign)
            for meter in ['3/4','6/8']:
                for instrument in ['harpsichord','organ']:
                    cfg=dict(text=body,key=key,bpm=bpm,school=school,passes=2,finish=finish,meter=meter,
                             instrument=instrument,seed=seed,timing='micro',closing='key')
                    desc=old.parse(cfg,degree)
                    sh=desc['intervals']
                    assert not any(v[k:k+len(sh)]==sh for v in used for k in range(1+len(v)-len(sh))),('seen',j)
                    if len(designs)==j:
                        assert sh not in bodies
                        bodies.add(sh);designs.append(desc)
                    assert desc==designs[j]
                    for arm in (['ordinary','wave'] if j<2 else ['ordinary']):
                        req=cfg if arm=='ordinary' else dict(cfg,stroke=dict(mode='wave',event=0,count=2))
                        panel.append(dict(line=j,degree=degree,arm=arm,cfg=req))
    assert len(panel)==48 and 'reader' not in sys.modules
    d.freeze(D/'panel.json',panel)
    info=dict(plan=d.digest(D/'PLAN.md'),method=d.digest(Path(__file__)),panel=d.digest(D/'panel.json'),
        previous=PREV,prior_shapes=len(used),designs=designs)
    d.freeze(D/'frozen.json',info)
    print(len(panel),len(used),d.digest(D/'frozen.json'))
if __name__=='__main__':main()
