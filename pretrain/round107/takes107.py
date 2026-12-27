"""Audible continuations around held fingers, with an untouched control."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from hands107 import *
from panel104 import reading
def choices():
    for tag,c,r in read('107'):
        if tag[2]!='plain':continue
        label={('Folia',7):'folia',('Folia',5):'step',('Chaconne',7):'chaconne',('An Italian Ground',16):'control'}.get(tag[:2])
        if label:yield label,c
def build(v):
    spec=run.init(v)
    import reader,record
    bank=dict(checkpoint=spec['checkpoint'],takes={})
    doc=dict(checkpoint=spec['checkpoint'],matched=[],cases={})
    for name,c in choices():
        ident='source-r107-'+name
        p=reader.chains(**c);checked=verify(p,c)
        take=dict(reading(p),rounds=1)
        sec=record.clock(p)[1]
        row=dict(label=name,ordinary=True,instrument=c['instrument'],seed=c['seed'],events=checked['bass'],
            contacts=checked['contacts'],sha256=checked['midi'],seconds=take['length'])
        if v=='107' and name!='control':
            info=inspect(p,c)
            result,=info['around']
            if name!='step':assert result['held']
            part=p['voicelines'][result['i']]['inside107']
            def note(t,m):
                key,=[x for x in take['notes']if x[0]==m and abs(x[1]-sec(t/960))<1.e-7]
                return key
            extra=[note(*n)for n in part['steps']]
            held=[note(t,m)for m,t,b,*_ in result['held']]
            row.update(witness=sorted(held+extra,key=lambda n:n[1]),at=extra[0][1],
                last=extra[-1][1],newKeys=extra,kept=held,slot=result['i'],fingers=result['held'])
        doc['cases'][ident]=row
        bank['takes'][ident]=dict(config=c,take=take)
        print(name,checked['contacts'],row.get('at'),flush=True)
    assert len(bank['takes'])==4
    folder=F.parents[1]/'local'/F.name/('takes-'+spec['source']);folder.mkdir(exist_ok=True)
    save(folder/'source.json',bank);save(F/('takes.json'if v=='107'else'before.json'),doc)
if __name__=='__main__':build(sys.argv[1])
