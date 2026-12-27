"""Replay all chosen jobs in their actual order, and export only committed notes."""
from pathlib import Path
import sys,json,subprocess
from hashlib import sha256
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parent),str(D.parent/'round029')]
from probe import init,play,requests,L,job,reading,history,target
from runner import cases
read=lambda path:json.loads(path.read_bytes())

def save(path,v):
    path.write_text(json.dumps(v,indent=1,default=lambda n:n.item())+'\n')

def original():
    return dict(read(D.parent/'round025/returns/echo_results.json')['prompts']['steps'],seed=25133)

def whole(root):
    reader=init(root)
    import keyaudit,substitution15
    from r024.ledger24 import fingerprint
    p=reader.chains(**original())
    data=reader.verified24(p)
    assert keyaudit.scan(*keyaudit.decode(data))['passed']
    assert substitution15.verify(*keyaudit.decode(data),p['fingering']['assignments'])
    t=dict(reading(p),rounds=original()['passes'])
    name=Path(root).name
    (L/(name+'.mid')).write_bytes(data)
    save(L/(name+'-whole.json'),dict(config=original(),take=t,sha256=sha256(data).hexdigest(),
               schedule=fingerprint(t),memory=p['round024'].get('memory42')))

def stream(req,tag,folder):
    from clock29 import append,export,verify
    from r024.ledger24 import fingerprint
    pieces=play(req)
    t=dict(rounds=len(req),notes=[],bass=[],length=0)
    parts=[]
    seq=None
    for i,p in enumerate(pieces):
        log=job(p)
        seq=append(seq,log['after']['body']['physical'],log['pause_ms'])
        cut=log['keep']
        start=t['length']+log['pause_ms']/1000
        event=reading(p)
        seconds=event['bass'][cut] if cut else event['length']
        t['bass'].extend(start+x for x in event['bass'][:cut])
        kept=[[m,start+a,start+min(seconds,b),r] for m,a,b,r in event['notes'] if not cut or a<seconds-.01]
        assert len(kept)==log['notes']
        t['notes'].extend(kept)
        t['length']=start+seconds
        parts.append(dict(seed=p['seed'],keep=cut,pause=log['pause_ms'],source=log['source'],
                          hand=log['after']['digest']))
    audit=verify(seq,t['notes'],t['length'])
    midi=export(folder/(tag+'.mid'),p,seq)
    cfg={k:v for k,v in req[-1].items() if k!='continuation'}
    cfg.update(seed=req[0]['seed'],passes=len(pieces))
    decision=p['round024']['memory42']
    return dict(config=cfg,take=t,requests=req,sha256=midi,schedule=fingerprint(t),parts=parts,
                audit=audit,memory=decision,upper=target(p)),pieces

def main(root):
    player=Path(root).resolve()
    parent=L.parent/'round041/player-724c04d7e33e'
    for path in (parent,player):
        subprocess.run([sys.executable,'-IB',__file__,str(path),'whole'],check=True)
    init(player)
    tag=read(player/'r042/manifest.json')['sha256']
    folder=L/('takes-'+player.name)
    folder.mkdir(exist_ok=True)
    src=dict(checkpoint=tag,takes={})
    report=dict(checkpoint=tag,workerCount=1,cases={},memoryPairs=[],probes=[],comparisons={})
    def add(id,row):
        v=row['take']
        src['takes'][id]={k:row[k] for k in ('config','take','requests','parts') if k in row}
        report['cases'][id]=dict(seed=row['config']['seed'],instrument=row['config']['instrument'],
            contacts=len(v['notes']),events=len(v['bass']),seconds=v['length'],
            **{k:q for k,q in row.items() if k not in ('config','take','requests')})
    ids=['plain-r042-steps','return-r042-steps']
    for id,path in zip(ids,[parent,player]):
        row=read(L/(path.name+'-whole.json'))
        (folder/(id+'.mid')).write_bytes((L/(path.name+'.mid')).read_bytes())
        add(id,row)
    old,new=[report['cases'][id] for id in ids]
    assert new['memory']['reference']==old['sha256']
    report['memoryPairs'].append(dict(name='steps',ids=ids,event=11,instrument='harpsichord'))
    fixed=[('8-arc',320060),('8-organ',320085)]
    more=[json.loads(s) for i in range(2) for s in (L/f'more{i}.jsonl').read_text().splitlines()]
    assert len(more)==2048
    for v in more:
        if v.get('changed') and set(v['played'][0][-1])!=set(v['played'][1][-1]):
            fixed.append(('16-rise',v['seed']))
            break
    for name,seed in fixed:
        lag=int(name.split('-')[0])
        prefix=320030 if lag==16 else seed
        series=[rows for key,rows in requests().items() if str(prefix) in key and 'rise' in key] if lag==16 else [
                rows for key,rows in requests().items() if str(prefix) in key]
        assert len(series)==2 and 'stroke' not in series[0][0] and 'stroke' in series[1][0]
        ids=['r042-'+name+suffix for suffix in ('-a','-b')]
        chains=[]
        for id,req in zip(ids,series):
            req[-1]['seed']=seed
            assert all('recall' not in r['continuation'] for r in req)
            row,chain=stream(req,id,folder)
            add(id,row)
            chains.append(chain)
        p,q=(c[-1] for c in chains)
        a,b=[history(c[-2]) for c in chains]
        assert len(a)==lag==len(b) and a[:1]==b[:1] and a[2:]==b[2:]
        assert a[1]['written']==b[1]['written'] and a[1]['x'][1:]==b[1]['x'][1:]
        assert a[1]['x'][0]!=b[1]['x'][0]
        assert set(target(p))!=set(target(q))
        assert job(p)['after']['body']['physical']['tempo']==job(q)['after']['body']['physical']['tempo']
        report['memoryPairs'].append(dict(ids=ids,name=name,event=lag+1,lag=lag,cue=1,seed=seed,instrument=p['instrument']))
    for pair in report['memoryPairs']:
        print(pair)
    save(folder/'source.json',src)
    save(D/'takes.json',report)

if __name__=='__main__':
    if len(sys.argv)>2:whole(sys.argv[1])
    else:main(sys.argv[1])
