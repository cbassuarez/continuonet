"""Paired R044/R045 keyboard plans and exact isolate tests in the actual take codec."""
from pathlib import Path
from hashlib import sha256
import json,subprocess,sys
D=Path(__file__).resolve().parent
L=D.parents[1]/'local/round045'
sys.path[:0]=[str(D.parent),str(D.parent/'round042'),str(D)]
from runner import init
from round024.takes import reading
from round045.diagnose import cases
def load(p):return json.loads(p.read_bytes())

def select(player):
    # First changed transfer performance per keyboard; if absent use the first
    # exposed case on that keyboard. Include the preselected C minor and hand contrasts.
    available=load(L/'transfer'/(player.name+'.json'))['results']
    panel=load(D/'transfer/panel.json')
    keys=set()
    out={}
    for r in available:
        if not r.get('new',{}).get('turn45'):continue
        i=r['index'];cfg=panel[i]['cfg']
        instrument=cfg['instrument']
        if instrument not in keys:
            keys.add(instrument)
            out['transfer-'+instrument]=('transfer',i,cfg)
    for label,i,cfg in cases():
        name={('round028',5):'minor-third',('round028',7):'handoff',('round038',5):'c-organ',
              ('fresh44',25):'d-keys'}.get((label,i))
        if name:out[name]=(label,i,cfg)
    return out

def capture(player):
    items=load(L/'selected.json')
    rd=init(player)
    import keyaudit,substitution15,record
    from r029 import join29
    from r024.ledger24 import fingerprint
    result={}
    for key,(label,i,cfg) in items.items():
        p=rd.chains(**cfg)
        data=rd.verified24(p)
        raw=keyaudit.decode(data)
        hands=p['fingering']['assignments']
        assert keyaudit.scan(*raw)['passed'] and substitution15.verify(*raw,hands)
        join29.complete(p,join29.sevenths(p,None),hands)
        turn=p['round024'].get('turn45')
        assert bool(turn)==(player.parent.name=='round045')
        name=('return-' if turn else 'plain-')+'r045-'+key
        take=dict(reading(p),rounds=cfg['passes'])
        sec=record.clock(p)[1]
        timing=None
        if turn:
            notes=turn['notes']
            t=p['structure'][turn['slot']]
            timing=dict(position=t['event'],bass=sec(t['t']),join=sec(notes[0][1]/960),
                        auxiliary=sec(notes[1][0]/960),home=sec(notes[2][0]/960),
                        key=cfg['key'],voicing=t['voicing'],degrees=t['degrees'])
        (L/(name+'.mid')).write_bytes(data)
        result[name]=dict(source=dict(config=cfg,take=take),hands=hands,clock=raw[1],
           item=dict(seed=cfg['seed'],panel=label,index=i,instrument=cfg['instrument'],contacts=len(take['notes']),
                     sha256=sha256(data).hexdigest(),structure=fingerprint(p['structure']),
                     registration=fingerprint(p['registration']),events=len(take['bass']),seconds=take['length'],
                     turn=turn),timing=timing)
        print(name,timing,flush=True)
    (L/(player.name+'-captures.json')).write_text(json.dumps(result,default=lambda v:v.item()))

def main(player):
    old=L.parent/'round044/player-c54b40fc27ad'
    (L/'selected.json').write_text(json.dumps(select(player))+'\n')
    for r in (old,player):subprocess.run([sys.executable,'-IB',__file__,str(r),'capture'],check=True)
    a,b=[load(L/(s.name+'-captures.json')) for s in (old,player)]
    key=load(player/'r045/manifest.json')['sha256']
    report=dict(checkpoint=key,workerCount=len(b),cases={},changes={},memoryPairs=[])
    folder=L/('takes-'+player.name)
    folder.mkdir(exist_ok=True)
    book=dict(checkpoint=key,takes={})
    for name,x in {**a,**b}.items():
        report['cases'][name]=x['item']
        book['takes'][name]=x['source']
        (folder/(name+'.mid')).write_bytes((L/(name+'.mid')).read_bytes())
    for name,y in b.items():
        first=name.replace('return-','plain-')
        x=a[first]
        t=y['item']['turn']
        assert x['source']['config']==y['source']['config'] and x['clock']==y['clock']
        assert x['source']['take']['bass']==y['source']['take']['bass']
        assert t['reference']==x['item']['sha256']
        assert all(x['item'][k]==y['item'][k] for k in ('structure','registration'))
        notes=t['notes']
        host=[notes[0][0],notes[2][1],notes[0][2]]
        def kept(rows,omit):
            return [n for n in rows if n['track']!=2 or [n['tick'],n['end'],n['pitch']] not in omit]
        assert kept(x['hands'],[host])==kept(y['hands'],notes)
        assert len(y['hands'])==len(x['hands'])+2
        r=y['timing']
        report['changes'][name]=r
        report['memoryPairs'].append(dict(name=name[7:],ids=[first,name],event=r['position'],instrument=y['item']['instrument']))
    (D/'takes.json').write_text(json.dumps(report,indent=1)+'\n')
    (folder/'source.json').write_text(json.dumps(book)+'\n')
if __name__=='__main__':
    (capture if len(sys.argv)>2 else main)(Path(sys.argv[1]).resolve())
