"""Hear the same two passages with and without a later return of the held G."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path.insert(0,str(P/'round146'))
from takes146 import cases,run,save,verify,reading

def take(v):
    spec=run.init(v)
    import reader,keyaudit
    out=dict(checkpoint=spec['checkpoint'],cases={},matched=[])
    bank=dict(checkpoint=spec['checkpoint'],takes={})
    for label,c,i,j,k in cases():
        if not label.startswith('held-'):continue
        p=reader.chains(**c)
        info=verify(p,c)
        ns,tempo,_=keyaudit.decode(reader.verified24(p))
        t=dict(reading(p),rounds=1)
        a,b=[round(960*p['structure'][slot]['t'])for slot in (j,k)]
        root,=[r for r in p['fingering']['assignments']if r['pitch']==55 and r['track']==2 and r['tick']<a<r['end']]
        assert root['end']>a+(b-a)//5
        positions=[n for n,r in enumerate(p['actions'])if r['hand']=='R'and a<=round(960*r['on'])<b]
        hits=sorted([t['notes'][n]for n in positions],key=lambda r:r[1])
        returns=[h for h in hits if h[0]==55]
        assert len(returns)==(4 if v=='148'else 0)
        if returns:
            assert p['voicelines'][j]['speaking']['after147'][2]==root['end']
        ident='source-r148-'+label
        bank['takes'][ident]=dict(config=c,take=t)
        out['cases'][ident]=dict(label=label,ordinary=True,seed=c['seed'],events=len(t['bass']),instrument=c['instrument'],
            contacts=len(ns),seconds=t['length'],sha256=info['midi'],start=t['bass'][i],arrival=t['bass'][j],stop=t['bass'][k],
            witness=hits,held=root,returns=[h[1]for h in returns])
        print(label,len(ns),len(hits),len(returns),flush=True)
    folder=L/('takes-'+spec['source'])
    folder.mkdir(exist_ok=True)
    save(folder/'source.json',bank)
    save(D/('takes.json'if v=='148'else 'before.json'),out)

if __name__=='__main__':take(sys.argv[1])
