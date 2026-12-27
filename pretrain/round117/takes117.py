"""Retakes from the shared player with ordinary instrument settings."""
from pathlib import Path
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from pedals117 import run,jobs,save,reading,audit,L

def make(v):
    spec=run.init(v)
    import reader
    rows=json.loads((D/('panel'+v+'.json')).read_bytes())['cases']
    book=dict(checkpoint=spec['checkpoint'],takes={})
    log=dict(checkpoint=spec['checkpoint'],cases={},matched=[])
    for name,n,c in jobs():
        if name not in ('reported','long-0-1','long-3-0','quick-1'):continue
        p=reader.chains(**c)
        proof=audit(p,c,n)
        assert json.loads(json.dumps(proof))==rows[name]
        take=dict(reading(p),rounds=1)
        label={'reported':'pedal','long-0-1':'after','long-3-0':'plain','quick-1':'quick'}[name]
        id='source-r117-'+label
        book['takes'][id]=dict(config=c,take=take)
        held=[j for j,r in enumerate(p['actions']) if r['hand']=='R'and r['event']<n]
        changed=[r['i']for r in proof['renewals']]
        attacks=[j for j in held if p['actions'][j]['i']in changed]
        assert len(attacks)==sum(r['renewed']for r in proof['renewals'])
        if v=='117':assert bool(attacks)==(label!='quick')
        log['cases'][id]=dict(label=label,ordinary=True,seed=c['seed'],events=len(p['bass']),
            instrument=c['instrument'],contacts=proof['contacts'],sha256=proof['midi'],seconds=take['length'],
            upper=held,renewed=attacks,pedal=take['bass'][n],gap=proof['gap'],
            witness=[take['notes'][i]for i in attacks])
    folder=L/('takes-'+spec['source']);folder.mkdir(exist_ok=True)
    save(folder/'source.json',book)
    save(D/('takes.json'if v=='117'else 'before.json'),log)
if __name__=='__main__':make(sys.argv[1])
