"""Unforced same-rank and same-onset release pairs, including an unchanged brush."""
from pathlib import Path
import sys,json
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path[:0]=[str(P/f'round{s}')for s in ('153','104','160')]
from audit153 import read,samples,run,digest,verify
from panel104 import reading,save
from listen160 import fetch
AUDITION=[
    ('dip','down-circle-0',0),
    ('chain','chain-fan-1',2),
    ('circle','plain-circle-0',2),
    ('fan','plain-fan-0',2),
    ('arc','span-arc-0',1),
    ('octave','lean-arc-2',3),
    ('wave','plain-wave-0',2),
]

def take(v):
    current=fetch('161','on')
    check=read(v,'first')
    spec=run.init(v)
    import reader,record,keyaudit
    bank=dict(checkpoint=spec['checkpoint'],takes={})
    doc=dict(checkpoint=spec['checkpoint'],cases={},matched=[])
    cases={n:c for n,c,mode in samples('first')}
    for label,n,i in AUDITION:
        c=cases[n]
        p=reader.chains(**c)
        assert p['seed']==c['seed']
        checked=verify(p,c)
        assert checked['midi']==check[n]['midi']
        ns,tempo,_=keyaudit.decode(reader.verified24(p))
        t=dict(reading(p),rounds=1)
        assert len(ns)==len(t['notes'])
        sec=record.clock(p)[1]
        slot=p['structure'][i]
        low,high=sec(slot['t']),sec(slot['t']+slot['d'])
        requests=[]
        if label!='wave':
            for s in current[n]['slots']:
                f=s['flow']
                for j,u,w in f.get('ring160',[]):
                    requests.append((f['times'][j-2],f['pitches'][j-2],w if v=='161'else u))
        else:
            f=p['voicelines'][i]['flow54']
            j=f['brush69']['index']
            requests=list(zip(f['times'][j:j+9],f['pitches'][j:j+9],f['brush69']['release'],strict=True))
        known={(round(a['on']*960),a['m'],round(a['end']*960)):note
               for a,note in zip(p['actions'],t['notes'],strict=True)if a['hand']=='R'}
        evidence=[known[k]for k in requests]
        focus=[u for u in evidence if low<=u[1]<high]
        assert focus
        ident='source-r161-'+label
        bank['takes'][ident]=dict(config=c,take=t)
        doc['cases'][ident]=dict(label=label,name=n,slot=i,events=len(t['bass']),sha256=checked['midi'],
            contacts=len(ns),seconds=t['length'],start=low,stop=high,witness=evidence,focus=focus,
            instrument=c['instrument'],seed=c['seed'],ordinary=True,shape=check[n]['shape'],
            lower=check[n]['lower'],ending=check[n]['ending'],clock=digest(tempo),
            actions=digest(sorted((m,a,k)for m,a,b,k in t['notes'])))
        print(label,len(ns),len(evidence),len(focus),round(low,3),round(high,3),flush=True)
    folder=L/('takes-'+spec['source'])
    folder.mkdir(exist_ok=True,parents=True)
    save(folder/'source.json',bank)
    save(D/('takes.json'if v=='161'else 'before.json'),doc)

if __name__=='__main__':take(sys.argv[1])
