"""Paired R045/R046 preparation and arrival checks in the actual take codec."""
from pathlib import Path
from hashlib import sha256
import json,subprocess,sys
D=Path(__file__).resolve().parent
L=D.parents[1]/'local/round046'
sys.path[:0]=[str(D.parent),str(D.parent/'round042'),str(D)]
from runner import init
from round024.takes import reading
from round046.panel import jobs
def load(p):return json.loads(p.read_bytes())

def select(player):
    out={}
    for group,i,cfg in jobs():
        label={(40,10):'major',(40,77):'short-minor',(45,8):'g-minor'}.get((group,i))
        if label:out[label]=(group,i,cfg)
    assert len(out)==3
    return out

def rows(player):
    return {(r['group'],r['index']):r for r in map(json.loads,(L/(player.name+'.jsonl')).read_text().splitlines())}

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
        old=rows(L.parent/'round045/player-6dd3c984d187')[label,i]
        row=rows(player)[label,i]
        assert row['midi']==sha256(data).hexdigest() and row['hands']==fingerprint(hands)
        slot=old['errors'][0][0]
        revised=bool(p['round024']['rehearsal43'].get('lead46'))
        assert revised==(player.parent.name=='round046')
        sites=join29.sevenths(p,None)
        if revised:
            join29.complete(p,sites,hands)
        else:
            try:join29.complete(p,{slot:sites[slot]},hands)
            except ValueError as exc:assert str(exc)==old['errors'][0][1]
            else:raise AssertionError('Prior failure missing')
        name=('return-' if revised else 'plain-')+'r046-'+key
        take=dict(reading(p),rounds=cfg['passes'])
        sec=record.clock(p)[1]
        pre,a,b=p['structure'][slot-1:slot+2]
        j=round(960*b['t'])
        locked=[m for lo,hi,m,h in raw[0] if h==2 and lo<j<hi and m%12==b['b']%12]
        if revised:assert len(locked)==1
        timing=dict(position=b['event'],join=sec(b['t']),key=cfg['key'],degree=sites[slot]['degree'],
                    bass=[a['b'],b['b']],duration=b['d'],slot=slot,held=locked,
                    grips=[x['voicing'] for x in (pre,a,b)])
        (L/(name+'.mid')).write_bytes(data)
        result[name]=dict(source=dict(config=cfg,take=take),hands=hands,clock=raw[1],
           item=dict(seed=cfg['seed'],panel=label,index=i,instrument=cfg['instrument'],contacts=len(take['notes']),
                     sha256=sha256(data).hexdigest(),structure=fingerprint(p['structure']),
                     registration=fingerprint(p['registration']),events=len(take['bass']),seconds=take['length'],
                     reading=timing),timing=timing)
        print(name,timing,flush=True)
    (L/(player.name+'-captures.json')).write_text(json.dumps(result,default=lambda v:v.item()))

def main(player):
    old=L.parent/'round045/player-6dd3c984d187'
    (L/'selected.json').write_text(json.dumps(select(player))+'\n')
    for r in (old,player):subprocess.run([sys.executable,'-IB',__file__,str(r),'capture'],check=True)
    a,b=[load(L/(s.name+'-captures.json')) for s in (old,player)]
    key=load(player/'r046/manifest.json')['sha256']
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
        assert x['source']['config']==y['source']['config'] and x['clock']==y['clock']
        assert x['source']['take']['bass']==y['source']['take']['bass']
        def lower(r):return [h for h in r['hands'] if h['track']!=2]
        assert lower(x)==lower(y)
        assert x['item']['sha256']!=y['item']['sha256']
        assert x['timing']['position']==y['timing']['position']>=2
        r=y['timing']
        report['changes'][name]=r
        report['memoryPairs'].append(dict(name=name[7:],ids=[first,name],event=r['position'],instrument=y['item']['instrument']))
    (D/'takes.json').write_text(json.dumps(report,indent=1)+'\n')
    (folder/'source.json').write_text(json.dumps(book)+'\n')
if __name__=='__main__':
    (capture if len(sys.argv)>2 else main)(Path(sys.argv[1]).resolve())
