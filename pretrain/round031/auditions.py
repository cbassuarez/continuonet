"""Regenerate inherited performances, including all 12 repeated memory studies."""
from pathlib import Path
from hashlib import sha256
import sys,json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round029 import auditions as earlier

read=lambda f:json.loads(f.read_bytes())
def add(player):
    import reader, keyaudit
    from clock29 import append,verify,export
    from r024.ledger24 import fingerprint
    from r029.join29 import complete,sevenths
    folder=player.parent/('takes-'+player.name)
    src=read(folder/'source.json')
    bank=read(HERE/'takes.json')
    prior=read(HERE.parent/'round030/takes.json')
    raw=read(ROOT/'local/round030'/('takes-player-'+prior['checkpoint'][:12])/'source.json')
    bank['memoryPairs']=prior['memoryPairs']
    for pair in prior['memoryPairs']:
        for tag in pair['ids']:
            record=raw['takes'][tag]
            previous=whole=None
            t=dict(rounds=len(record['requests']),bass=[],notes=[],length=0)
            for cfg,part in zip(record['requests'],prior['cases'][tag]['parts'],strict=True):
                p=reader.chains(**dict(cfg,continuation=dict(cfg['continuation'],after=previous)))
                log=p['round024']['join29']
                previous=log['after']
                assert previous['digest']==part['hand'] and log['pause_ms']==part['pause']
                assert sha256(reader.verified31(p)).hexdigest()==part['source']
                whole=append(whole,previous['body']['physical'],log['pause_ms'])
                now=t['length']+part['pause']/1000
                take=earlier.prior.takes.reading(p)
                cut=part['keep']
                end=take['bass'][cut] if cut else take['length']
                t['bass'].extend(now+a for a in take['bass'][:cut])
                t['notes'].extend([m,now+a,now+min(end,b),r] for m,a,b,r in take['notes'] if not cut or a<end-.01)
                t['length']=now+end
            old=prior['cases'][tag]
            assert verify(whole,t['notes'],t['length'])==old['audit']
            assert export(folder/(tag+'.mid'),p,whole)==old['sha256']
            assert t==record['take'] and fingerprint(t)==old['schedule']
            bank['cases'][tag]=old
            src['takes'][tag]=dict(record,take=t)
    assert all(bank['cases'][k]['sha256']==v['sha256'] for k,v in prior['cases'].items())
    assert src['takes']==raw['takes']
    bank['bassPairs']=[]
    for quality,figure,third in [('major','85n3',11),('minor','853',10)]:
        before=None
        names=[]
        for turn in (False,True):
            name='flank-'+quality+('-pince' if turn else '-plain')
            names.append(name)
            cfg=dict(text=f'C3*2 F3 Eb3 | Ab2:763*2 G2:{figure}*2',seed=71102,key='Cm',
                     meter=4,bpm=70,instrument='harpsichord',school='continuo',continuation={})
            if turn:cfg['pince']={'event':2}
            p=reader.chains(**cfg)
            data=reader.verified31(p)
            hand=p['round024']['join29']
            body=hand['after']['body']
            seq=body['physical']
            take=dict(earlier.prior.takes.reading(p),rounds=1)
            assert hand['notes']==len(take['notes']) and body['closed'] and not hand['pause_ms']
            assert p['bass'][3][0]==44 and p['bass'][4][0]==43
            assert {m%12 for m in p['structure'][3]['voicing']}=={0,5,7}
            assert {m%12 for m in p['structure'][4]['voicing']}=={2,third,7}
            must=sevenths(p,None)
            assert list(must)==[3]
            complete(p,must,seq['rows'])
            if turn:
                log=p['round024']['pince']
                assert log['status']=='explicit'
                swept=[r for r in seq['rows'] if 2880<=r['tick']<3840 and r['track']!=2]
                assert [r['pitch'] for r in swept]==[51,50,51]
                plain,=[r for r in before['rows'] if 2880<=r['tick']<3840 and r['track']!=2]
                def rest(s):
                    return [r for r in s['rows'] if not (2880<=r['tick']<3840 and r['track']!=2)]
                assert before['tempo']==seq['tempo'] and rest(seq)==rest(before)
                assert plain['tick']==swept[0]['tick'] and plain['end']==swept[-1]['end']
                sec=keyaudit.clock(seq['tempo'])
                bank['bassPairs'].append(dict(ids=names,quality=quality,turn=swept,untouched=len(rest(seq)),
                   at=take['bass'][2],approach=take['bass'][3],arrival=take['bass'][4],
                   sustain_ms=(sec(plain['end'])-sec(swept[-1]['tick']))/960000))
                bank['probes'].append([*names,2,.065,.55])
            before=seq
            bank['cases'][name]=dict(events=len(take['bass']),contacts=len(take['notes']),seconds=take['length'],
                audit=verify(seq,take['notes'],take['length']),seed=p['seed'],sha256=sha256(data).hexdigest())
            src['takes'][name]=dict(config=cfg,take=take)
            (folder/(name+'.mid')).write_bytes(data)
    (folder/'source.json').write_text(json.dumps(src)+'\n')
    (HERE/'takes.json').write_text(json.dumps(bank,indent=2)+'\n')
    print(len(src['takes']),bank['bassPairs'])

if __name__=='__main__':
    player=Path(sys.argv[1]).resolve()
    earlier.prior.takes.main(player,report=HERE,extra=earlier.prior.extra)
    earlier.add(player,directory=HERE)
    add(player)
