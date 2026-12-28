"""Audition gestures as performed within ordinary wave sections."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path[:0]=[str(P/f'round{s}')for s in ('163','104')]
from capture163 import load,sources,verify,digest,run
from panel104 import reading,save
AUDITION=[
    ('reply','light-wave-1',0),('gather','plain-wave-0',0),
    ('turn','back-wave-1',0),('return','span-wave-0',3),
    ('lift','through-wave-2',3),('hold','line-wave-0',2),
]

def take(v):
    current=load('165')
    check=load(v)
    cases=dict(sources('first'))
    spec=run.init(v)
    import reader,record,keyaudit
    bank=dict(checkpoint=spec['checkpoint'],takes={})
    doc=dict(checkpoint=spec['checkpoint'],cases={},matched=[])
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
        windows=[]
        evidence=[]
        for s in current[n]['slots']:
            f=s['flow'];k=s['i']
            if 'reply164'in f:
                j,size,side=f['reply164']['window']
                a,b=f['times'][j],f['times'][j+(6 if size==9 else 5)]
                form='gather'if size==9 else 'turn'
            elif k==i and label=='hold':
                j=f['brush69']['index']
                a,b=f['times'][j],f['times'][j+8]
                form='control';size=9
            else:continue
            heard=[note for action,note in zip(p['actions'],t['notes'],strict=True)
                   if action['hand']=='R'and a<=round(action['on']*960)<=b]
            assert len(heard)==size
            evidence.extend(heard)
            windows.append(dict(slot=k,form=form,start=sec(a/960),stop=sec(b/960),
                end=max(row[2]for row in heard),count=size))
        focus,=[w for w in windows if w['slot']==i]
        ident='source-r165-'+label
        bank['takes'][ident]=dict(config=c,take=t)
        doc['cases'][ident]=dict(label=label,name=n,slot=i,events=len(t['bass']),sha256=checked['midi'],
            contacts=len(ns),seconds=t['length'],start=focus['start'],stop=focus['stop'],
            witness=evidence,windows=windows,instrument=c['instrument'],seed=c['seed'],
            ordinary=True,shape=check[n]['architecture'],lower=check[n]['lower'],
            ending=check[n]['exit'],clock=digest(tempo))
        print(label,len(ns),len(evidence),round(focus['start'],3),round(focus['stop'],3),flush=True)
    folder=L/('takes-'+spec['source'])
    folder.mkdir(exist_ok=True,parents=True)
    save(folder/'source.json',bank)
    save(D/('takes.json'if v=='165'else 'before.json'),doc)

if __name__=='__main__':take(sys.argv[1])
