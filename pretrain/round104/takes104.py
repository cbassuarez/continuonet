"""Keep the rest of the performance when isolating a four-second comparison."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from panel104 import *
LABELS={(926155,1):'folia',(926146,1):'late',(431015,.75):'antico',
        (431015,.5):'plain',(437013,1):'italian',(430016,1):'romanesca'}
def build(v):
    spec=run.init(v)
    import reader,record
    bank=dict(checkpoint=spec['checkpoint'],takes={})
    doc=dict(checkpoint=spec['checkpoint'],matched=[],cases={})
    for (_,j,mode,amount),c,result in read(v):
        k=c['seed'],amount
        if mode!='plain' or k not in LABELS or c['style']=='chaconne' and c['seed']>=926145:continue
        name=LABELS[k];ident='source-r104-'+name
        p=reader.chains(**c);checked=verify(p,c);assert checked==result
        take=dict(reading(p),rounds=1)
        log=result['turns']
        assert len(log)==int(v=='104'and name!='plain')
        row=dict(label=name,ordinary=True,instrument=c['instrument'],seed=c['seed'],events=result['bass'],
            contacts=result['contacts'],sha256=result['midi'],seconds=take['length'])
        if log:
            mark,=log
            sec=record.clock(p)[1]
            def get(t,u,m):
                note,=[n for n in take['notes'] if n[0]==m and abs(sec(t/960)-n[1])<1.e-8 and abs(sec(u/960)-n[2])<1.e-8]
                return note
            row.update(witness=[get(*n)for n in mark['notes']],fingers=mark['fingers'],event=mark['event'],
                at=mark['onset'],source=mark['reference'])
        elif name=='plain':row.update(at=take['bass'][1])
        doc['cases'][ident]=row
        bank['takes'][ident]=dict(config=c,take=take)
    assert len(bank['takes'])==len(LABELS)
    folder=L/('takes-'+spec['source']);folder.mkdir(exist_ok=True)
    save(folder/'source.json',bank);save(D/('takes.json'if v=='104'else'before.json'),doc)
if __name__=='__main__':build(sys.argv[1])
