"""One unchanged site and one reader. Playback witnesses from sounded grips."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path[:0]=[str(D.parent/'round120'),str(D.parent/'round104')]
from panel120 import run,report,moving,dominant,save,verify
from panel104 import reading
def items():
    for tag,f in [('plain',.25),('middle',.5),('rich',.75),('florid',1.)]:
        yield tag,dict(report,florid=f),(0,5)
    yield 'moving',dict(moving,florid=1.),(3,4)
    # The seven-digit native diagnostic cannot be a fixed seed in the site's
    # address codec. Keep its WAV separate from the ordinary replay panel.
    if '--wide-seed'in sys.argv:
        yield 'recovered',dict(moving,florid=1.,seed=4997501),(3,4)
    else:
        yield 'free',dict(moving,florid=1.,seed=71118),(3,4)
    yield 'dominant',dict(dominant,florid=1.),(4,5)
    yield 'control',dict(report,florid=0.),(0,5)
def take(v):
    spec=run.init(v)
    import reader
    version=D.name[5:]
    bank=dict(checkpoint=spec['checkpoint'],takes={})
    packet=dict(checkpoint=spec['checkpoint'],cases={},matched=[])
    for label,c,(a,b) in items():
        p=reader.chains(**c)
        info=verify(p,c);t=dict(reading(p),rounds=1)
        tag='source-r'+version+'-'+label
        bank['takes'][tag]=dict(config=c,take=t)
        keys={(tick,m)for j,r in enumerate(p['voicelines'])if a<=p['structure'][j]['event']<b
            for tick,m in r.get('speaking',{}).get('contacts',[])}
        hits=[j for j,k in enumerate(p['actions'])if k['hand']=='R'and (round(k['on']*960),k['m'])in keys]
        if v==version:assert len(keys)==len(hits)and bool(keys)==(label!='control'),(tag,hits,len(keys))
        packet['cases'][tag]=dict(label=label,ordinary=True,seed=c['seed'],events=len(p['bass']),instrument=c['instrument'],
            contacts=info['contacts'],seconds=t['length'],sha256=info['midi'],start=t['bass'][a],stop=t['bass'][b],
            witness=[t['notes'][j]for j in hits])
        print(tag,len(hits),round(t['bass'][b],3),flush=True)
    path=L/('takes-'+spec['source']);path.mkdir(exist_ok=True)
    save(path/'source.json',bank)
    save(D/('takes.json'if v==version else 'before.json'),packet)
if __name__=='__main__':take(sys.argv[1])
