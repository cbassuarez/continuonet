"""Additional prespecified mechanical pressure cases. Reuse the frozen observer."""
from itertools import product
from pathlib import Path
from importlib.util import module_from_spec, spec_from_file_location
from unittest.mock import patch
import sys

HERE=Path(__file__).resolve().parent
spec=spec_from_file_location('checks25',HERE/'verify.py')
sys.modules['checks25']=module_from_spec(spec)
spec.loader.exec_module(sys.modules['checks25'])
from checks25 import one,summarize,save,digest,read,development,reader,api,lock,panel

LINES=(
 ('treble','Dm','D3 F3:6 | A2:#*2 | D3 C3 | G3:6*2 | Bb3:763*2 | A3:'),
 ('low','Am','A2 C3:6 | E3:#*2 | A2 G2 | D2:6*2 | F2:763*2 | E2:'),
 ('high','Fm','F3 Bb2 | C3:n3*2 | F3 Eb3 | Bb2:6*2 | Db3:763*2 | C3:'),
 ('skip','Em','E3 G3:6 | B2:#*2 | G3:6 D3 | A2:6*2 | C3:763*2 | B2:'),
 ('raised','F#m','F#2 B2 | C#3:#*2 | A2:6 E3 | B2:6*2 | D3:763*2 | C#3:'),
 ('inversion','Gm','G2 Bb2:6 | D3:#*2 | G2 F3 | C2:6*2 | Eb2:763*2 | D2:'),
 ('delay','Cm','C3 Eb3:6 | D3:6*2 | G2:n3 Bb2 | F2:6*2 | Ab2:763*2 | G2:'),
 ('descent','Bm','B2 F#3:# | G3:6*2 | B2:53 A2 | E3:6*2 | G3:763*2 | F#3:'),
)
DRAWS=((25636,106),(26740,102),(26952,114))


def requests():
    for (name,key,line),(seed,bpm),degree,instrument in product(LINES,DRAWS,panel.DEGREES,panel.INSTRUMENTS):
        third='853' if degree=='v' else '85n3' if key in ('Cm','Fm') else '85#3'
        cfg=dict(text=line+third+'*2',key=key,seed=seed,instrument=instrument,meter='2/4',
                 bpm=bpm,timing='micro',school='diruta',florid=1)
        yield name,degree,cfg


def ablate(cfg):
    results={}
    def branch(r,i,saved):
        raw=orders(r,i,saved)
        return {k:v for k,v in raw.items() if (k[1]>=r.a)==fresh}
    orders=api.orders
    for fresh,tag in ((True,'new_only'),(False,'transfer_only')):
        with patch.object(api,'orders',branch),patch.object(reader,'initial',api.initial):
            result=reader.chains(**cfg)
        reader.performance(result)
        results[tag]='anticipate25' in result['round024']
    return results


def main():
    frozen=read(HERE/'frozen.json')
    assert all(frozen[k]==v for k,v in lock().items())
    rows=[]
    for args in requests():
        v=one(*args)
        rows.append(v)
        if v.get('changed'):
            v['ablation']=ablate(args[2])
    tests=summarize(rows)
    tests.update(frozen=digest(HERE/'frozen.json'),spec=digest(HERE/'PRESSURE.md'),
                 code=digest(HERE/'pressure.py'))
    print(tests['summary'],flush=True)
    tests['dev_ablations']=[ablate(cfg) for _,_,cfg in development()]
    save(HERE/'pressure.json',tests)


if __name__=='__main__':
    main()
