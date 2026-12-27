"""Audible evidence of the preserved spread. Both readings use ordinary requests."""
from pathlib import Path
import json,sys
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path[:0]=[str(P/'round143'),str(P/'round139')]
from retained143 import samples,run,verify,digest
from panel120 import save
from panel104 import reading

def choices():
    for key,n,label in [('Cm',4,'answer'),('Em',4,'after'),('Cm',2,'full')]:
        for quality,tag in [('V','major'),('v','minor')]:
            item=f'retained-{quality}-{key}-{n}'
            _,c,_=next(x for x in samples('transfer')if x[0]==item)
            yield f'{label}-{tag}',dict(c,style='air')

def take(v):
    spec=run.init(v)
    import reader,keyaudit
    bank=dict(checkpoint=spec['checkpoint'],takes={})
    out=dict(checkpoint=spec['checkpoint'],cases={},matched=[])
    for label,c in choices():
        p=reader.chains(**c)
        evidence=verify(p,c)
        ns,tempo,_=keyaudit.decode(reader.verified24(p))
        t=dict(reading(p),rounds=1)
        ident='source-r152-'+label
        bank['takes'][ident]=dict(config=c,take=t)
        front,here,depart=p['voicelines'][4:7]
        hits=here.get('speaking',{}).get('contacts',[])
        assert bool(hits)==(v=='152')
        if hits:
            assert here['speaking'].get('landing141')and depart['entrance152']
            assert all(any(k==n and a==t0 and h==2 for a,b,k,h in ns)for n,t0 in depart['entrance152'])
        lo,x,y,z=[round(960*r['t'])for r in p['structure'][4:8]]
        root=p['structure'][5]['b']%12
        held,=[r for r in p['fingering']['assignments']if r['pitch']%12==root and r['track']==2 and r['tick']<x<r['end']]
        prior=here.get('prior')
        bound=None
        if label.startswith('answer'):
            assert held['tick']<lo and front['action']=='bind' and prior
            target=prior[1]
            assert front['keys'][-1]==target and all(m!=target for at,m in hits)
            bound,=[n for n in ns if n[3]==2 and n[0]==x and n[2]==target]
        positions={(a,m)for a,m in hits}
        heard=[t['notes'][i]for i,n in enumerate(p['actions'])if
               n['hand']=='R' and (round(n['on']*960),n['m'])in positions]
        assert len(heard)==len(hits)
        later=[n for n in ns if y<=n[0]<z and n[3]==2]
        row=dict(label=label,ordinary=True,seed=c['seed'],events=len(t['bass']),instrument=c['instrument'],
                 contacts=len(ns),seconds=t['length'],sha256=evidence['midi'],start=t['bass'][4],arrival=t['bass'][5],
                 stop=t['bass'][6],end=t['bass'][7],clock=digest(tempo),lower=digest([n for n in ns if n[3]!=2]),
                 held=held,bound=bound,depart=later,right=[j for j,z in enumerate(p['actions'])if z['hand']=='R'],witness=sorted(heard,key=lambda h:h[1]))
        # Reconstruct the identical R151 hands by cancelling only these retakes.
        keys={(a,m,h):b for a,b,m,h in ns}
        assert len(keys)==len(ns)
        for (a,m),(u,k)in reversed(list(zip(hits,here.get('speaking',{}).get('lifts',[]),strict=True))):
            assert m==k and u<a
            b=keys.pop((a,m,2))
            old,=[n for n,v0 in keys.items()if n[1:]==(m,2)and v0==u]
            keys[old]=b
        row['cancel']=digest(sorted((a,b,m,h)for (a,m,h),b in keys.items()))
        out['cases'][ident]=row
        if v=='152':
            before=json.loads((D/'before.json').read_bytes())['cases'][ident]
            for name in ('lower','clock','bound','depart','arrival','stop','end','cancel'):
                assert json.loads(json.dumps(row[name]))==before[name],name
        print(label,len(ns),len(hits),round(row['arrival'],2),bound,flush=True)
    folder=L/('takes-'+spec['source'])
    folder.mkdir(exist_ok=True,parents=True)
    save(folder/'source.json',bank)
    save(D/('takes.json'if v=='152'else 'before.json'),out)
if __name__=='__main__':take(sys.argv[1])
