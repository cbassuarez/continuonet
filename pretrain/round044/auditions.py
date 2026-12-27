"""Three same-score comparisons at the final tonic."""
from pathlib import Path
from hashlib import sha256
import sys,json,subprocess
D=Path(__file__).resolve().parent
L=D.parents[1]/'local/round044'
sys.path[:0]=[str(D.parent),str(D.parent/'round042')]
from runner import init
from round024.takes import reading

read=lambda f:json.loads(f.read_bytes())
EXAMPLES=[(74,'d-major-third'),(90,'a-major-third'),(92,'a-organ')]
def capture(player):
    reader=init(player)
    import keyaudit,substitution15
    from r029 import join29
    cases=read(D.parent/'round043/transfer/panel.json')
    result={}
    for i,label in EXAMPLES:
        cfg=cases[i]['cfg']
        p=reader.chains(**cfg)
        data=reader.verified43(p)
        raw=keyaudit.decode(data)
        rows=p['fingering']['assignments']
        assert keyaudit.scan(*raw)['passed'] and substitution15.verify(*raw,rows)
        join29.complete(p,join29.sevenths(p,None),rows)
        seam=round(960*p['bass'][-1][1])
        s=p['structure'][-3:]
        n=next(c for c in p['cadential']['cadences'] if c['arrival']==len(p['structure'])-1)
        assert n['level']=='terminal'
        motions=n['motions']
        for role,rank,m,k in motions:
            assert any(r['pitch']==m and r['track']==2 and r['end']==seam for r in rows)
            assert any(r['pitch']==k and r['track']==2 and r['tick']==seam for r in rows)
        assert p['round024']['rehearsal43']['pinned']
        take=dict(reading(p),rounds=cfg['passes'])
        name=('return-' if player.parent.name=='round044' else 'plain-')+'r044-'+label
        (L/(name+'.mid')).write_bytes(data)
        result[name]=dict(source=dict(config=cfg,take=take),
             item=dict(seed=cfg['seed'],index=i,contacts=len(take['notes']),events=len(take['bass']),
                     instrument=cfg['instrument'],sha256=sha256(data).hexdigest(),seconds=take['length'],
                     final=[v['voicing'] for v in s],motions=motions,back=p['round024'].get('back44')),
             lower=[r for r in rows if r['track']!=2],tempo=raw[1])
        print(name,motions,flush=True)
    (L/(player.name+'-takes.json')).write_text(json.dumps(result,default=lambda v:v.item()))

def main(player):
    players=[L.parent/'round043/player-5e8929a885f9',player]
    for path in players:
        subprocess.run([sys.executable,'-IB',__file__,str(path),'capture'],check=True)
    old,new=[read(L/(p.name+'-takes.json')) for p in players]
    key=read(player/'r044/manifest.json')['sha256']
    src=dict(checkpoint=key,takes={})
    report=dict(checkpoint=key,workerCount=len(new),cases={},memoryPairs=[],changes={})
    folder=L/('takes-'+player.name)
    folder.mkdir(exist_ok=True)
    for name,row in {**old,**new}.items():
        src['takes'][name]=row['source']
        report['cases'][name]=row['item']
        (folder/(name+'.mid')).write_bytes((L/(name+'.mid')).read_bytes())
    for name,b in new.items():
        prior=name.replace('return-','plain-')
        a=old[prior]
        assert a['lower']==b['lower'] and a['tempo']==b['tempo']
        assert not a['item']['motions'] and any(r[0]=='cantizans' for r in b['item']['motions'])
        assert a['item']['sha256'] in b['item']['back']['discarded']
        t=b['source']['take']
        assert a['source']['take']['bass']==t['bass']
        j=len(t['bass'])-1
        report['changes'][name]=dict(position=j,join=t['bass'][j])
        report['memoryPairs'].append(dict(name=name[7:],ids=[prior,name],event=j,instrument=b['item']['instrument']))
    (folder/'source.json').write_text(json.dumps(src)+'\n')
    (D/'takes.json').write_text(json.dumps(report,indent=1)+'\n')
if __name__=='__main__':
    if len(sys.argv)>2:capture(Path(sys.argv[1]).resolve())
    else:main(Path(sys.argv[1]).resolve())
