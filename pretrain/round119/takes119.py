"""Matched development comparisons at a fixed input clock, with struck-key witnesses."""
from pathlib import Path
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from panel119 import examples,detail,reading,run,save,L
CHOICE={'G2-chaconne':'g-group','G2-passacaille':'g-line',
        'Dm5-chaconne':'d-group','Dm5-passacaille':'d-line',
        'Am7-sicilienne':'a-sway','F7-sicilienne':'f-sway','Am7-air':'control'}
def take(v):
    spec=run.init(v)
    import reader
    bank=dict(checkpoint=spec['checkpoint'],takes={})
    report=dict(checkpoint=spec['checkpoint'],cases={},matched=[])
    for k,c in examples():
        if k not in CHOICE:continue
        label=CHOICE[k];name='source-r119-'+label
        p=reader.chains(**c)
        info=detail(p,c)
        t=dict(reading(p),rounds=1)
        bank['takes'][name]=dict(config=c,take=t)
        selected=[j for j,a in enumerate(p['actions'])if a['hand']=='R'and a['kind']=='response119']
        if v=='119':assert bool(selected)==(label!='control')
        report['cases'][name]=dict(label=label,ordinary=True,seed=c['seed'],events=len(p['bass']),
              instrument=c['instrument'],contacts=info['contacts'],sha256=info['midi'],seconds=t['length'],
              marks=info['marks'],witness=[t['notes'][j]for j in selected])
    path=L/('takes-'+spec['source']);path.mkdir(exist_ok=True)
    save(path/'source.json',bank)
    save(D/('takes.json'if v=='119'else 'before.json'),report)
if __name__=='__main__':take(sys.argv[1])
