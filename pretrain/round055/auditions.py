"""Replay R054, then isolate the crossing between explicit figures and the same-text cadence."""
from pathlib import Path
from hashlib import sha256
import json,os,sys
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round054.auditions import read,save,tag,cases,SCORE,reading

def added():
    cfg=dict(SCORE,text='C3:53*3 | A2:6*3 | D3*3 | G2*3',meter='3/4',finish='C3:53*3',seed=55104)
    for kind in ('plain','repeat','neighbor'):
        controls=dict(ending='plain') if kind=='plain' else dict(stroke=dict(mode='elide',event=0,bridge=kind))
        yield ('source' if kind=='plain' else 'return')+'-r055-'+kind,1,dict(cfg,**controls)
    panel=read(D.parent/'round054/trials/panel.json')
    for i,label in ((14,'dm'),(15,'organ'),(4,'major'),(4,'minor')):
        cfg=dict(panel[i]['jobs']['single'])
        if i==4:cfg['text']+=' | '+cfg.pop('finish')
        if label=='minor':cfg['text']=cfg['text'].replace('85n3','853')
        yield 'return-r055-'+label,6,cfg

def main(player):
    folder=L/('takes-'+player.name)
    folder.mkdir(exist_ok=True)
    assert sha256(player.with_suffix('.zip').read_bytes()).hexdigest()==read(D/'compression.json')['after_sha256']
    sys.path.insert(0,str(player))
    os.chdir(player)
    import reader,keyaudit,substitution15
    from r029 import join29
    seal=read(player/'r055/manifest.json')['sha256']
    old=read(D.parent/'round054/takes.json')
    previous=read(L.parent/'round054/takes-player-0be3c97ec64a/source.json')['takes']
    report=dict(checkpoint=seal,cases={},memoryPairs=[],workerCount=0,matched=[])
    source=dict(checkpoint=seal,takes={})
    for ident,j,cfg in [*added(),*((tag(name),j,cfg) for name,j,cfg in cases())]:
        p=reader.chains(**cfg)
        data=reader.verified55(p)
        dec=keyaudit.decode(data)
        rows=p['fingering']['assignments']
        assert keyaudit.scan(*dec)['passed'] and substitution15.verify(*dec,rows)
        join29.judge(p,{},None,None)
        perf=p['round024'].get('performance54',{})
        digest=sha256(data).hexdigest()
        assert reader.performance(p)['midi']==digest
        take=dict(reading(p),rounds=cfg['passes'])
        if ident in previous:
            assert digest==old['cases'][ident]['sha256'] and take==previous[ident]['take'],ident
            report['matched'].append(ident)
        elif j==1:
            if 'stroke' in cfg:
                crossing=perf['link']
                assert crossing['kind']==cfg['stroke']['bridge']
                assert crossing['left']<crossing['bar']<crossing['returned']
                assert (crossing['off']>crossing['bar'])==(crossing['kind']=='neighbor')
                assert perf['reference']==report['cases']['source-r055-plain']['sha256']
                assert take['bass'][:2]==source['takes']['source-r055-plain']['take']['bass'][:2]
        else:
            target=join29.sevenths(p,None)
            assert list(target)==[5] and target[5]['degree']==('v' if ident.endswith('minor') else 'V')
            join29.complete(p,target,rows)
            q,t=p['structure'][5:7]
            perf=dict(perf,approach=q['voicing'],arrival=t['voicing'],bass=t['b'])
        report['cases'][ident]=dict(seed=p['seed'],instrument=p['instrument'],sha256=digest,
             events=len(take['bass']),seconds=take['length'],contacts=len(rows),archive=seal,
             performance=perf,at=take['bass'][j])
        if ident not in previous:
            report['memoryPairs'].append(dict(event=j,ids=[ident],name=ident.split('-')[-1]))
        source['takes'][ident]=dict(config=cfg,take=take)
        (folder/(ident+'.mid')).write_bytes(data)
        print(ident,len(rows),digest[:10],perf.get('arrival') or perf.get('link',''),flush=True)
    assert len(report['matched'])==len(previous)==21
    report['workerCount']=len(source['takes'])
    save(folder/'source.json',source)
    save(D/'takes.json',report)
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
