"""Keep all earlier takes and add real joined performances from the development panel."""
from pathlib import Path
import json,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from round028 import auditions as prior


def add(player,directory=HERE):
    import reader
    sys.path.insert(1,str(HERE))
    from clock29 import append,export,verify
    from r024.ledger24 import fingerprint
    path=player.parent/('takes-'+player.name)/'source.json'
    data=json.loads(path.read_bytes())
    report=json.loads((directory/'takes.json').read_bytes())
    assert report['cases']==json.loads((HERE.parent/'round028/takes.json').read_bytes())['cases']
    cases=json.loads((HERE/'frozen.json').read_bytes())['cases']
    for i in (35,43,38,46):
        spec=cases[i]
        jobs=spec['jobs']
        name='continued-'+jobs[0]['instrument']+'-'+spec['name']
        hand=whole=None
        t=dict(rounds=3,bass=[],notes=[],length=0)
        parts=[]
        for k,cfg in enumerate(jobs):
            keep=spec['width'] if k<2 else None
            p=reader.chains(**cfg,continuation=dict(keep=keep,after=hand))
            log=p['round024']['join29']
            reader.verified29(p)
            hand=log['after']
            whole=append(whole,hand['body']['physical'],log['pause_ms'])
            reading=prior.takes.reading(p)
            start=t['length']+log['pause_ms']/1000
            stop=reading['bass'][keep] if keep else reading['length']
            t['bass'].extend(start+x for x in reading['bass'][:keep])
            keys=[[m,start+a,start+min(stop,b),u] for m,a,b,u in reading['notes'] if not keep or a<stop-.01]
            assert len(keys)==log['notes']
            t['notes'].extend(keys)
            t['length']=start+stop
            r,=[r for r in p['round024']['details']['approaches'] if r['event']==3]
            assert not r['faults']
            a,b=p['structure'][2:4]
            parts.append(dict(seed=p['seed'],keep=keep,source=log['source'],history=hand['digest'],
                start=start,arrival=t['bass'][-1 if keep else -2],held=sorted(set(a['voicing'])&set(b['voicing'])),
                source_keys=a['voicing'],target_keys=b['voicing'],degree=r['degree'],mode=log['mode'],
                resolved=log['resolved'],delay_ms=log['pause_ms'],support=log.get('support',[])))
        assert hand['body']['closed']
        cfg=dict(jobs[0],passes=3,finish=jobs[-1]['finish'])
        data['takes'][name]=dict(config=cfg,take=t,requests=jobs)
        report['follow'].append([name,7])
        midi=export(path.parent/(name+'.mid'),p,whole)
        audit=verify(whole,t['notes'],t['length'])
        report['cases'][name]=dict(sha256=midi,audit=audit,events=len(t['bass']),contacts=len(t['notes']),seconds=t['length'],
                 instrument=cfg['instrument'],seed=cfg['seed'],schedule=fingerprint(t),parts=parts)
    path.write_text(json.dumps(data)+'\n')
    (directory/'takes.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    player=Path(sys.argv[1]).resolve()
    prior.takes.main(player,report=HERE,extra=prior.extra)
    add(player)
