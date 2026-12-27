"""Ordinary examples from the fixed listening set and counterexamples in the pressure study."""
from pathlib import Path
from hashlib import sha256
import json,sys
D=Path(__file__).resolve().parent;L=D.parents[1]/'local'/D.name
sys.path[:0]=[str(D.parent/'round092'),str(D.parent/'round089')]
from takes89 import reading,save
from requests92 import check
from dense92 import requests
from capture92 import run,pan
def cases(target='093'):
    old=check('listening')
    for name in ('hold-major','hold-minor'):yield name,old[name]
    later=check('later')
    for tag,seed in [('spanish','925314'),('italian','925348')]:yield tag,later[seed]
    tags={926799:'slide',927718:'spaced',927777:'down',927998:'passacaille'}
    if target=='095':
        tags.update({926145:'pulse',926939:'settled',927603:'inner',928572:'return'})
    for c in requests():
        if c['seed']in tags:yield tags[c['seed']],c
def generate(v,target='093'):
    assert target in ('093','095') and v in ('089',target)
    current=D.parent/('round'+target)
    spec=run.init(v)
    import reader,keyaudit,substitution15,mr09
    assert getattr(reader,'round'+v)is reader.chains
    bank=dict(checkpoint=spec['checkpoint'],takes={})
    report=dict(checkpoint=spec['checkpoint'],matched=[],cases={})
    folder=L.parent/current.name/('takes-'+spec['source']);folder.mkdir(parents=True,exist_ok=True)
    for label,c in cases(target):
        if label=='slide'and v=='089':continue
        assert not {'study','ending','stroke','upper','pince','projection','remember','repeat'}&c.keys()
        tag='source-r'+target+'-'+label
        p=reader.chains(**c);raw=reader.verified24(p)
        n,t,u=decoded=keyaudit.decode(raw)
        assert keyaudit.scan(*decoded)['passed']and substitution15.verify(*decoded,p['fingering']['assignments'])
        assert mr09.verify(p,decoded)==p['mr09']['joined']
        assert reader.performance(p)['midi']==sha256(raw).hexdigest()
        take=dict(reading(p),rounds=1)
        bank['takes'][tag]=dict(config=c,take=take)
        clock=keyaudit.clock(t)
        ms=lambda a,b:round((clock(b)-clock(a))/960000,4)
        slots=[]
        for i,r in enumerate(p['voicelines']):
            if r.get('type')!='practice' or len(r['keys'])!=3:continue
            a,b,z=r['onsets']
            assert all(any(m==key and v==x and h==2 for x,y,m,h in n)
                       for key,v in zip(r['keys'],(a,b,z)))
            other=[x for x,y,m,h in n if h==2 and a<x<b and m not in r['keys']]
            if not other:continue
            onset=max(other)
            if 'room92'in r:assert r['room92']['support']==onset
            slots.append(dict(slot=i,first=ms(0,a),support=ms(0,onset),neighbor=ms(0,b),back=ms(0,z),
                clear=ms(onset,b),gaps=[ms(a,b),ms(b,z)],adjusted='room92'in r))
        if label=='slide':
            assert p['voicelines'][0]['grip04']['id']=='fr-a-207'
        else:
            assert slots
            assert any(s['adjusted']for s in slots)==(v==target and label!='spaced')
        if label.startswith('hold'):
            assert p['voicelines'][2]['continuation86']['pitch']==74
            assert list(p['voicelines'][2]['keys'])==[74,76,77,76,74]
        report['cases'][tag]=dict(label=label,ordinary=True,seed=c['seed'],events=len(p['bass']),
            contacts=len(n),instrument=c['instrument'],sha256=sha256(raw).hexdigest(),seconds=take['length'],
            at=take['bass'][-1],slots=slots,bass=take['bass'],keys=[m for x,y,m,h in n if h==2])
        (folder/(tag+'.mid')).write_bytes(raw)
        print(label,len(n),[s['clear']for s in slots],flush=True)
    save(folder/'source.json',bank)
    save(current/('before.json'if v=='089'else'takes.json'),report)
if __name__=='__main__':generate(*sys.argv[1:])
