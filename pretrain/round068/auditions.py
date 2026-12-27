"""All primary examples come from normal Play. Reissue the same plan as a separate parity check."""
from pathlib import Path
import json,sys
D=Path(__file__).resolve().parent
L=D.parents[1]/'local/round068'
sys.path.insert(0,str(D.parent))
from round024.takes import reading
from round054.regression import capture as audit
version=sys.argv[1]
assert version in ('067','068')
spec=audit.read(D.parent/('round'+version)/'candidate.json')
player=L.parent/('round'+version)/spec['source']
audit.check(player,version,spec['after_sha256'])
import reader,keyaudit,substitution15,mr09,record
from r029 import join29
from r055 import guard55
from r044 import back44
out=L/('takes-'+player.name)
out.mkdir(exist_ok=True)
bank=dict(checkpoint=spec['checkpoint'],takes={})
report=dict(checkpoint=spec['checkpoint'],cases={},matched=[],memoryPairs=[],promptParity={})
trials=audit.read(D.parent/'round054/trials/panel.json')
tests=[('major',4,670261),('minor',4,670261),('through',4,670012),('flourish',6,633065),
       ('organ',7,633061),('grace',4,622030),('control',4,622003)]
def measure(p):
    midi=reader.verified24(p)
    ns,tempo,ppq=dec=keyaudit.decode(midi)
    hands=p['fingering']['assignments']
    assert substitution15.verify(*dec,hands) and keyaudit.scan(*dec)['passed']and ppq==960
    assert mr09.verify(p,dec)==p['mr09']['joined']
    assert reader.performance(p)['midi']==audit.digest(midi)
    assert all(back44.physical(p,m)for m in back44.motions(p))
    return midi,hands
for name,idx,seed in tests:
    tag='source-r068-'+name
    cfg=dict(trials[idx]['jobs']['single'],seed=seed)
    if name=='minor':cfg['text']=cfg['text'].replace('85n3','853')
    assert all(k not in cfg for k in ('stroke','study','ending','pince'))
    p=reader.chains(**cfg)
    midi,hands=measure(p)
    required=join29.sevenths(p,None)
    join29.complete(p,required,hands)
    checks=[]
    for slot,rule in required.items():
        s,t=p['structure'][slot:slot+2]
        checks.append(dict(slot=slot,bass=s['b'],to=t['b'],quality=rule['degree'],before=s['voicing'],
                    after=t['voicing'],coverage=[v/join29.MS for v in guard55.coverage(p,slot)]))
    if name in ('major','minor'):
        assert len(checks)==1 and checks[0]['quality']==('V'if name=='major'else'v')
        assert min(checks[0]['coverage'])>=80
    q=dict(reading(p),rounds=cfg.get('passes',1))
    bank['takes'][tag]=dict(config=cfg,take=q)
    trace=p['round024']
    sound=trace['performance54']
    sec=record.clock(p)[1]
    target=len(q['bass'])-1
    at=round(960*p['structure'][-1]['t'])
    ending=p['voicelines'][-1].get('ending54')
    case=dict(seed=p['seed'],instrument=p['instrument'],sha256=audit.digest(midi),events=len(p['bass']),
        seconds=q['length'],contacts=len(hands),archive=spec['checkpoint'],joins=checks,performance=sound,
        end=ending,at=q['bass'][target],voicing=p['structure'][-1]['voicing'],
        final=[[r['pitch'],sec(r['tick']/960),sec(r['end']/960),r['track'],r['finger']] for r in hands if r['end']>at],
        lower=audit.digest(audit.jsonbytes([r for r in hands if r['track']!=2])),prior=audit.digest(audit.jsonbytes([r for r in hands if r['tick']<at])))
    assert not sound['explicit']
    if version=='068':
        assert ending and sound['status']=='played'
        assert ending['mode']==dict(flourish='flourish',grace='neighbor',organ='neighbor',control='spread').get(name,'combined')
        if name!='control':
            assert ending['tie68']
            if name in ('major','minor'):
                assert sound.get('roll')and list(case['voicing'])==[60,63,67]and ending['tie68']['steady']==67
        plan=sound.get('wanted_roll') if sound.get('roll') or sound.get('link')else None
        if plan:plan={k:v for k,v in plan.items()if k!='clock'}
        mode=ending['mode']
        prompted=reader.chains(**cfg,stroke=plan,ending=mode)
        again,other=measure(prompted)
        assert again==midi and other==hands
        report['promptParity'][name]=dict(plan=plan,ending=mode,sameMidi=True,sameHands=True)
        ref=audit.read(D/'before.json')['cases'][tag]
        assert case['lower']==ref['lower']and case['prior']==ref['prior']
        assert (case['sha256']==ref['sha256'])==(name=='control')
    report['cases'][tag]=case
    (out/(tag+'.mid')).write_bytes(midi)
    print(name,case['sha256'][:10],len(hands),'at',round(q['bass'][target],3),'settle',sound.get('ending',{}).get('settle_ms'),flush=True)
    report['memoryPairs'].append(dict(name=name,event=target,ids=[tag],at=q['bass'][target]))
report['workerCount']=len(report['cases'])
(out/'source.json').write_bytes(audit.jsonbytes(bank))
(D/('takes.json'if version=='068'else'before.json')).write_text(json.dumps(report,indent=1)+'\n')
