"""Ordinary controls and selected changes. No study, roll or ending instructions."""
from pathlib import Path
import sys,json
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path[:0]=[str(D),str(P/'round143'),str(P/'round139')]
from retained143 import samples,verify,run
from endings146 import seventh
from panel120 import report,save
from panel104 import reading

def cases():
    for approach,idx,name in [('retained',6,'held'),('sixth',4,'sixth')]:
        for q,label in [('V','major'),('v','minor')]:
            case=f'{approach}-{q}-Cm-{idx}'
            _,c,w=next(r for r in samples('transfer')if r[0]==case)
            yield name+'-'+label,dict(c,style='air'),4,5,6
    for name,seed,quality in [('spread',71111,'V'),('neighbor',505829,'V'),
                              ('flourish-major',505848,'V'),('flourish-minor',505848,'v')]:
        yield name,seventh(quality,seed),2,3,4
    for name,level in [('control',0.),('sparse',.25),('middle',.50),('rich',.75),('florid',1.)]:
        yield name,dict(report,florid=level),0,0,5

def take(v):
    spec=run.init(v)
    import reader,keyaudit
    version=D.name[5:]
    bank=dict(checkpoint=spec['checkpoint'],takes={})
    out=dict(checkpoint=spec['checkpoint'],cases={},matched=[])
    for name,c,i,j,k in cases():
        p=reader.chains(**c)
        evidence=verify(p,c)
        ns,tempo,_=keyaudit.decode(reader.verified24(p))
        t=dict(reading(p),rounds=1)
        ident='source-r'+version+'-'+name
        bank['takes'][ident]=dict(config=c,take=t)
        def at(a):return t['bass'][a]if a<len(t['bass'])else t['length']
        keys=[];gesture=None
        if k==4:
            gesture=p['voicelines'][-1].get('ending54',{}).get('mode')
            assert gesture==name.split('-')[0],(name,gesture)
            keys=[(a,m)for a,b,m,h in ns if h==2 and a>=7680]
            assert len(keys)==dict(spread=2,neighbor=4,flourish=12)[gesture]
        else:
            for a in range(i,k):
                keys.extend(p['voicelines'][a].get('speaking',{}).get('contacts',[]))
        holds=[]
        if k==6 and v==version:
            old,new=p['structure'][i:j+1]
            target=59 if name.endswith('-major')else 58
            assert old['b']==44 and new['b']==43 and target%12==new['degrees'][3]
            x=round(new['t']*960)
            if name.startswith('held'):
                assert old['voicing']==(55,60,65) and new['voicing']==(55,target,62)
                assert p['round024']['interior143']['selected']
                assert p['voicelines'][i]['speaking']['approach146']
                holds=[r for r in p['fingering']['assignments']if r['track']==2 and r['tick']<x<r['end']and r['pitch']==55]
                assert len(holds)==1 and all(m!=55 for a,m in keys)
            else:
                prev={m for a,b,m,h in ns if h==2 and b==x}
                step=[n for a,b,n,h in ns if a==x and h==2 and n%12==7 and n-2 in prev]
                assert len(step)==1 and not set(step)&{m for a,m in keys}
                holds=step
            assert p['voicelines'][j]['speaking']['landing141']
        idx=[a for a,n in enumerate(p['actions'])if n['hand']=='R'and (round(n['on']*960),n['m'])in keys]
        assert len(idx)==len(keys)
        if v==version:assert bool(keys)==(name!='control')
        out['cases'][ident]=dict(label=name,ordinary=True,seed=c['seed'],events=len(p['bass']),instrument=c['instrument'],
            contacts=len(ns),seconds=t['length'],sha256=evidence['midi'],start=at(i),arrival=at(j),stop=at(k),
            witness=sorted([t['notes'][a]for a in idx],key=lambda r:r[1]),obligation=holds,ending=gesture)
        print(v,name,len(ns),len(keys),round(at(j),3),round(at(k),3),flush=True)
    folder=L/('takes-'+spec['source'])
    folder.mkdir(exist_ok=True)
    save(folder/'source.json',bank)
    save(D/('takes.json'if version==v else 'before.json'),out)

if __name__=='__main__':take(sys.argv[1])
