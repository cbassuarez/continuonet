"""Generate complete ordinary and requested takes with the identical native reader."""
from pathlib import Path
import json,sys
D=Path(__file__).resolve().parent
L=D.parents[1]/'local/round061'
sys.path.insert(0,str(D.parent))
from round024.takes import reading
from round054.regression import capture as audit
from round028.exercises import panel
version=sys.argv[1]
assert version in ('060','061')
spec=audit.read(D.parent/('round'+version)/'candidate.json')
player=L.parent/('round'+version)/spec['source']
audit.check(player,version,spec['after_sha256'])
import reader,keyaudit,substitution15,mr09
from r029 import join29
from r055 import guard55
from r044 import back44
out=L/('takes-'+player.name)
out.mkdir(exist_ok=True)
bank=dict(checkpoint=spec['checkpoint'],takes={})
report=dict(checkpoint=spec['checkpoint'],cases={},matched=[],memoryPairs=[])
original=[v['cfg']for v in audit.read(D.parent/'round048/contact/panel.json') if 'study'not in v['cfg']]
trials=audit.read(D.parent/'round054/trials/panel.json')
major,minor=[r['cfg'] for r in panel(True) if r['cfg']['seed']==71103 and r['cfg']['instrument']=='harpsichord']
jobs=[('brush',original[0],2,True),('held',original[6],4,True),('short',original[38],0,True),
      ('major',major,3,False),('minor',minor,3,False),('bass',trials[20]['jobs']['single'],5,False),
      ('wave',trials[22]['jobs']['single'],4,True)]
for name,config,target,ask in jobs:
    ids=[]
    for explicit in ([False,True] if ask else [False]):
        tag=('return' if explicit else 'source')+'-r061-'+name
        ids.append(tag)
        cfg=dict(config,stroke=dict(mode='alternate')) if explicit else config
        p=reader.chains(**cfg)
        midi=reader.verified24(p)
        ns,tempo,ppq=dec=keyaudit.decode(midi)
        hands=p['fingering']['assignments']
        assert substitution15.verify(*dec,hands) and keyaudit.scan(*dec)['passed'] and ppq==960
        assert mr09.verify(p,dec)==p['mr09']['joined']
        assert reader.performance(p)['midi']==audit.digest(midi)
        assert all(back44.physical(p,m)for m in back44.motions(p))
        required=join29.sevenths(p,None)
        join29.complete(p,required,hands)
        checks=[]
        for slot,rule in required.items():
            s,t=p['structure'][slot:slot+2]
            checks.append(dict(slot=slot,bass=s['b'],to=t['b'],quality=rule['degree'],
                before=s['voicing'],after=t['voicing'],coverage=[v/join29.MS for v in guard55.coverage(p,slot)]))
        q=dict(reading(p),rounds=cfg.get('passes',1))
        bank['takes'][tag]=dict(config=cfg,take=q)
        trace=p['round024']
        case=dict(seed=p['seed'],instrument=p['instrument'],sha256=audit.digest(midi),events=len(p['bass']),
          seconds=q['length'],contacts=len(hands),archive=spec['checkpoint'],joins=checks,arrival=trace.get('arrival61'))
        if explicit:
            log=p['strokes24'];change=log.get('change')or{}
            case.update(status=log['status'],reduced=change.get('reduced61'))
            assert log['reference']==report['cases'][ids[0]]['sha256']
            if version=='061':
                assert log['status']=='explicit'
                assert p['structure'][change['slot']]['event']==target
            elif name!='wave':assert log['status']=='declined'
        if name=='bass'and version=='061':assert case['arrival']
        report['cases'][tag]=case
        (out/(tag+'.mid')).write_bytes(midi)
        print(tag,case['sha256'][:10],len(hands),q['bass'][target],checks[0]if name in ('major','minor','bass')else '',flush=True)
    report['memoryPairs'].append(dict(name=name,event=target,ids=ids,at=q['bass'][target]))
report['workerCount']=len(report['cases'])
(out/'source.json').write_bytes(audit.jsonbytes(bank))
(D/('takes.json'if version=='061'else 'before.json')).write_text(json.dumps(report,indent=1)+'\n')
