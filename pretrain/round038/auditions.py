"""One native path for both keyboards. Archive the previous diagnostics as such."""
from pathlib import Path
from hashlib import sha256
import os,json,sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round036 import auditions as prior

def add(player):
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader,record,keyaudit,substitution15
    from r024.ledger24 import fingerprint
    read=prior.auditions.parent.read
    folder=player.parent/('takes-'+player.name)
    src=read(folder/'source.json')
    book=read(HERE/'takes.json')
    assert book['checkpoint']==src['checkpoint']==read(player/'r038/manifest.json')['sha256']
    assert len(book['cases'])==len(src['takes'])==151 and book['workerCount']==67
    for case,expected in read(HERE.parent/'round036/takes.json')['cases'].items():
        row=book['cases'][case]
        for key in ('sha256','schedule'):assert row.get(key)==expected.get(key),case
    # Preserve all R037 historical links without presenting the isolated
    # feasibility witnesses as native results of this player.
    for sub,old in [('study',''),('isolated','isolated')]:
        root=ROOT/'local/round037'/('takes-'+sub)
        report=read(HERE.parent/'round037'/old/'takes.json')
        for tag,row in read(root/'source.json')['takes'].items():
            raw=(root/(tag+'.mid')).read_bytes()
            ref=report['cases'][tag]
            assert sha256(raw).hexdigest()==ref['sha256']
            if tag in src['takes']:
                assert row['take']==src['takes'][tag]['take'] and (folder/(tag+'.mid')).read_bytes()==raw
                continue
            (folder/(tag+'.mid')).write_bytes(raw)
            src['takes'][tag]=dict(row,source='R037-'+sub)
            book['cases'][tag]=dict(ref,schedule=fingerprint(row['take']))
        book['probes']+=report['probes']
    assert len(book['cases'])==162
    book['answers']={}
    panel=read(HERE/'transfer/panel.json')
    for k in (10,11,14,15):
        item=panel[k]
        cfg=item['cfg']
        instrument=cfg['instrument']
        quality={'V':'major','v':'minor'}[item['degree']]
        name='answer38-'+instrument+'-'+quality
        assert cfg['seed']==38183 and cfg['key']=='Cm' and cfg['meter']=='3/4'
        for tag,params in [(name+'-plain',cfg),(name,dict(cfg,answer=15))]:
            p=reader.chains(**params)
            trace=p['round024']
            raw=reader.verified38(p)
            decoded=keyaudit.decode(raw)
            assert keyaudit.scan(*decoded)['passed'] and substitution15.verify(*decoded,p['fingering']['assignments'])
            take=dict(prior.auditions.parent.earlier.prior.takes.reading(p),rounds=cfg['passes'])
            book['cases'][tag]=dict(events=len(take['bass']),contacts=len(take['notes']),seconds=take['length'],
                instrument=instrument,seed=p['seed'],sha256=sha256(raw).hexdigest(),schedule=fingerprint(take))
            src['takes'][tag]=dict(config=params,take=take)
            (folder/(tag+'.mid')).write_bytes(raw)
            if tag!=name:continue
            result=trace['answer38']
            assert result['status']=='played' and result['reference']==book['cases'][name+'-plain']['sha256']
            s=p['structure'][15]
            assert s['b']==43 and s['degrees'][3]==(11 if quality=='major' else 10)
            assert [n[2] for n in result['route']['notes']]==[62,63,62]
            sec=record.clock(p)[1]
            start=sec(s['t'])
            at=sec(result['route']['notes'][1][0]/960)
            book['answers'][name]=dict(index=k,slot=15,event=s['event'],start=start,aux=at,
                arrival=s['voicing'],source=p['structure'][14]['voicing'],route=result['route'])
            book['probes'].append([name+'-plain',name,s['event'],0,round(sec(s['t']+s['d'])-start,5),instrument])
            print(name,start,at,s['voicing'])
    assert len(book['cases'])==len(src['takes'])==170
    book['workerCount']+=8
    (folder/'source.json').write_text(json.dumps(src)+'\n')
    (HERE/'takes.json').write_text(json.dumps(book,indent=2)+'\n')

if __name__=='__main__':
    player=Path(sys.argv[1]).resolve()
    if '--append' not in sys.argv:
        prior.HERE=HERE
        prior.main(player)
    add(player)
