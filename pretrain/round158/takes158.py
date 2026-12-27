"""Use the normal player for each gesture, checking all changed onset groups."""
from pathlib import Path
from collections import Counter
import sys,json
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path[:0]=[str(P/'round153'),str(P/'round104')]
from audit153 import read,samples,run,digest,verify
from panel104 import reading,save
LISTEN=[
    ('circle','plain-circle-0',2),
    ('fan','plain-fan-0',2),
    ('arc','plain-arc-0',2),
    ('wave','plain-wave-0',2),
    ('vault','span-arc-0',1),
    ('bridge','line-arc-0',0),
    ('octave','lean-arc-0',2),
    ('single','span-fan-1',1),
]
def take(v):
    a=read('152','first')
    b=read('158','first')
    req={n:c for n,c,m in samples('first')}
    spec=run.init(v)
    import reader,keyaudit,record
    bank=dict(checkpoint=spec['checkpoint'],takes={})
    out=dict(checkpoint=spec['checkpoint'],cases={},matched=[])
    for label,n,i in LISTEN:
        c=req[n]
        p=reader.chains(**c)
        evidence=verify(p,c)
        sec=record.clock(p)[1]
        ns,tempo,_=keyaudit.decode(reader.verified24(p))
        t=dict(reading(p),rounds=1)
        ident='source-r158-'+label
        bank['takes'][ident]=dict(config=c,take=t)
        prev,now=a[n],b[n]
        assert evidence['midi']==(now if v=='158'else prev)['midi']
        changed=set()
        for w,z in zip(prev['windows'],now['windows'],strict=True):
            assert w['slots']==z['slots']
            if z['i']==i:focus=z
            changed.update((at,old if v=='152'else new)for at,old,new in zip(w['slots'],w['line'],z['line'],strict=True)if old!=new)
        assert bool(changed)==(label!='wave')
        witness=[t['notes'][j]for j,x in enumerate(p['actions'])if x['hand']=='R'and
                 (round(960*x['on']),x['m'])in changed]
        assert len(witness)==len(changed)
        f=p['voicelines'][i]['flow54']
        times=set(f['times'])
        lead=[t['notes'][j]for j,x in enumerate(p['actions'])if x['hand']=='R'and round(960*x['on'])in times]
        start=sec(focus['lo']/960)
        stop=sec(focus['hi']/960)
        if label=='wave':
            assert f['brush69']and prev['midi']==now['midi']
            j=f['brush69']['index']
            brush=set(f['times'][j:j+9])
            witness=[t['notes'][j]for j,x in enumerate(p['actions'])if x['hand']=='R'and round(960*x['on'])in brush]
            assert len(witness)==9
        target=[r for r in witness if start<=r[1]<stop]
        assert target
        notes=sorted((d[1],d[0],d[2])for d in t['notes'])
        assert len(notes)==len(ns)and len(t['bass'])==len(p['bass'])
        row=dict(label=label,name=n,ordinary=True,seed=c['seed'],events=len(t['bass']),instrument=c['instrument'],
            contacts=len(ns),seconds=t['length'],sha256=evidence['midi'],clock=digest(tempo),
            onset=digest(sorted(x[1]for x in t['notes'])),lower=digest([z for z in ns if z[3]!=2]),
            hand=focus['grip'],mode=f['mode'],start=start,stop=stop,focus=len(lead),heard=len(target),
            witness=sorted(witness,key=lambda x:x[1]),section=now['shape'],ending=now['ending'],
            upper=[j for j,x in enumerate(p['actions'])if x['hand']=='R'],
            original=next(q['runs']for q in prev['windows']if q['i']==i),after=focus['runs'])
        out['cases'][ident]=row
        if v=='158':
            old=json.loads((D/'before.json').read_bytes())['cases'][ident]
            for key in ('lower','clock','onset','start','stop','hand','heard','focus','ending','contacts','section'):
                assert row[key]==old[key],key
            assert all(x[1]==y[1]and (x[0]==y[0])==(label=='wave')
                       for x,y in zip(row['witness'],old['witness'],strict=True))
        print(label,len(ns),len(witness),len(target),round(start,2),round(stop,2),flush=True)
    folder=L/('takes-'+spec['source'])
    folder.mkdir(exist_ok=True,parents=True)
    save(folder/'source.json',bank)
    save(D/('takes.json'if v=='158'else 'before.json'),out)
if __name__=='__main__':take(sys.argv[1])
