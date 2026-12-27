"""Package the two original ordinary requests that could not be played in R033."""
from hashlib import sha256
from pathlib import Path
import os,sys,json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round033.auditions import parent

def add(player,folder_root=HERE):
    sys.path.insert(0,str(player))
    os.chdir(player)
    import reader,keyaudit,substitution15,mr09
    from r024.ledger24 import fingerprint
    folder=player.parent/('takes-'+player.name)
    src=parent.read(folder/'source.json')
    book=parent.read(folder_root/'takes.json')
    assert book['checkpoint']==src['checkpoint']==parent.read(player/('r'+folder_root.name[-3:])/'manifest.json')['sha256']
    report=parent.read(HERE.parent/'round033/releases-646faf48671a.json')
    rows=[r['config'] for r in report['changed'] if r['config']['meter']=='3/4' and r['config']['style']=='unspecified']
    assert len(rows)==2
    book['recovered']={}
    for cfg in rows:
        p=reader.chains(**cfg)
        raw=reader.verified34(p)
        decoded=keyaudit.decode(raw)
        assert keyaudit.scan(*decoded)['passed'] and substitution15.verify(*decoded,p['fingering']['assignments'])
        joins=mr09.verify(p,decoded)
        i=len(p['bass'])-2
        join,=[j for j in joins if j['slot']==i]
        row=p['voicelines'][i]['clausula09']
        take=dict(parent.earlier.prior.takes.reading(p),rounds=cfg['passes'])
        name='release-'+('held' if cfg['seed']==33006 else 'renewed')+'-closing'
        book['recovered'][name]=dict(slot=i,join=join['actual'],held=row['held_at_start'],
            time=take['bass'][i],arrival=take['bass'][i+1])
        book['cases'][name]=dict(events=len(take['bass']),contacts=len(take['notes']),seconds=take['length'],
            seed=p['seed'],sha256=sha256(raw).hexdigest(),schedule=fingerprint(take))
        src['takes'][name]=dict(config=cfg,take=take)
        (folder/(name+'.mid')).write_bytes(raw)
        print(name,i,take['length'],take['bass'][i],row['held_at_start'],len(join['actual']))
    book['workerCount']=63
    assert len(book['cases'])==len(src['takes'])==143
    (folder/'source.json').write_text(json.dumps(src)+'\n')
    (folder_root/'takes.json').write_text(json.dumps(book,indent=2)+'\n')
if __name__=='__main__':add(Path(sys.argv[1]).resolve())
