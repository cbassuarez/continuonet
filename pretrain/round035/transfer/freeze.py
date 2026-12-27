"""Fresh, paired repeated grounds for a prospective test of the R035 lookback."""
from pathlib import Path
import json
from itertools import product

HERE=Path(__file__).resolve().parent
# The blank at the arrival selects the third over the bass, independently of the global key.
LINES=[
 ('Fm','4/4',77,'continuo','F3*2 C3*2 | Bb2*2 Ab2:6*2 | Db3:763*2 C3:85{}3*2','F2*4'),
 ('Fm','3/4',88,'couperin','F2 Ab2:6 Bb2 | Eb3*2 Ab2 | Db3:763*2 C3:85{}3',None),
 ('Am','6/8',76,'diruta','A2*3 | D3*1.5 C3:6*1.5 | F3:763*1.5 E3:85{}3*1.5','A2*3'),
 ('Am','2/4',93,'santamaria','A2 E3 | C3:6*2 | B2:6 A2 | F3:763*2 | E3:85{}3*2',None),
 ('Dm','4/4',82,'couperin','D3*2 A2*2 | G2*2 F2:6*2 | Bb2:763*2 A2:85{}3*2',None),
 ('Dm','3/4',72,'continuo','D3*2 C3 | F3*2 G3:6 | Bb2:763 A2:85{}3*2','D3*3'),
 ('Bm','6/8',81,'santamaria','B2*3 | E3*2 D3:6 | G2:763*1.5 F#2:85{}3*1.5',None),
 ('Bm','2/4',96,'diruta','B2 D3:6 | E3 F#3 | B2*2 | G2:763 F#2:85{}3','B2*2'),
]
def data():
    for i,(key,meter,bpm,school,line,end) in enumerate(LINES):
        for instrument,seed,degree in product(('harpsichord','organ'),range(35071,35074),('V','v')):
            third=('n' if key=='Fm' else '#') if degree=='V' else ''
            cfg=dict(text=line.format(third),passes=2 if end else 3,key=key,instrument=instrument,
                     seed=seed,school=school,bpm=bpm,meter=meter,timing='micro')
            if end:cfg['finish']=end
            yield dict(design=key+'-'+meter,degree=degree,cfg=cfg)
if __name__=='__main__':
    old=json.loads((HERE.parents[1]/'round028/frozen.json').read_text())['test']
    frozen=list(data())
    assert not {r['cfg']['text'] for r in old}&{r['cfg']['text'] for r in frozen}
    assert len(frozen)==96 and sum(x['cfg']['passes'] for x in frozen)==240
    (HERE/'panel.json').write_text(json.dumps(frozen,indent=1)+'\n')
