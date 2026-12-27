"""Reperform the selected one-pass examples in both archives and keep a native cadence check."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from requests110 import *
from panel104 import reading,save
def selections():
    rows=json.loads((LAB/'examples.json').read_bytes())['found']
    seeds={961154:'compound',961200:'triple',961206:'breathing',961224:'thirds'}
    assert set(seeds)<={r['c']['seed']for r in rows}
    for q in rows:
        name=seeds.get(q['c']['seed'])
        if name:yield name,q['c'],q
    yield 'control',next(examples()),None
def make(v):
    spec=run.init(v)
    import reader,record,keyaudit
    bank=dict(checkpoint=spec['checkpoint'],takes={})
    report=dict(checkpoint=spec['checkpoint'],matched=[],cases={})
    for name,c,sample in selections():
        p=reader.chains(**c)
        doc=verify(p,c);sec=record.clock(p)[1]
        take=dict(reading(p),rounds=1)
        ident='source-r110-'+name
        r=dict(label=name,ordinary=True,instrument=c['instrument'],seed=c['seed'],events=doc['bass'],
            contacts=doc['contacts'],sha256=doc['midi'],seconds=take['length'])
        if sample:
            t=sample['changes'][0]
            if v=='110':assert sample['sha']==doc['midi']
            line=p['voicelines'][t['slot']]
            x=t['start'];end=x+t['width']
            stop=round((p['structure'][t['slot']]['d']+p['structure'][t['slot']]['t'])*960)
            at=sec(x/960);last=sec(stop/960)
            keys=[n for n,a in zip(take['notes'],p['actions'],strict=True)
                if a['hand']=='R'and at-1e-9<=n[1]<last-1e-9]
            r.update(witness=sorted(keys,key=lambda n:n[1]),at=at,last=last,cut=sec(end/960),
              imagined=t['was']if v=='107'else t['now'],slot=t['slot'],keys=line.get('keys'),
              length=t['history'])
        report['cases'][ident]=r
        bank['takes'][ident]=dict(config=c,take=take)
        print(name,r['seed'],r.get('at'),r.get('keys'),flush=True)
    k='119-0';c=jobs('common')[k]
    p=reader.chains(**c);doc=verify(p,c)
    match=load(v,'common','old'if v=='107'else'byte')[k]
    assert doc['midi']==match['sha']
    sec=record.clock(p)[1]
    example=dict(seed=c['seed'],config=c,sha=doc['midi'],take=dict(reading(p),rounds=2),
        start=sec(9),arrival=sec(11),end=sec(12))
    report['native']=dict((k,x)for k,x in example.items()if k!='take')
    save(LAB/('approach-'+v+'.json'),example)
    folder=LAB/('takes-'+spec['source']);folder.mkdir(exist_ok=True)
    save(folder/'source.json',bank)
    save(HERE/('takes.json'if v=='110'else'before.json'),report)
if __name__=='__main__':make(sys.argv[1])
