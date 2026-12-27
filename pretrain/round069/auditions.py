"""All primary examples come from normal Play. Reissue the same plan as a separate parity check."""
from pathlib import Path
import json,sys
D=Path(__file__).resolve().parent
L=D.parents[1]/'local/round069'
sys.path.insert(0,str(D.parent))
from round024.takes import reading
from round054.regression import capture as audit
version=sys.argv[1]
assert version in ('068','069')
spec=audit.read(D.parent/('round'+version)/'candidate.json')
player=L.parent/('round'+version)/spec['source']
audit.check(player,version,spec['after_sha256'])
import reader,keyaudit,substitution15,mr09,record
from r029 import join29
from r055 import guard55
from r044 import back44
out=L/('takes-'+player.name)
out.mkdir(exist_ok=True)
bank=dict(checkpoint=spec['checkpoint'],takes={},extra={})
report=dict(checkpoint=spec['checkpoint'],cases={},extra={},matched=[],memoryPairs=[],promptParity={})
trials=audit.read(D.parent/'round054/trials/panel.json')
tests=[('down','draw4',0,655243),('up','draw4',2,655357),('neighbor','draw4',20,657006),
       ('repeat','draw1',2,648292),('return','ordinary',4,622013),
       ('coda','later',4,680280),('control','ordinary',4,622003),
       ('support','Bbm',1,6830020),('major','Bbm',0,6830020)]
def measure(p):
    midi=reader.verified24(p)
    ns,tempo,ppq=dec=keyaudit.decode(midi)
    hands=p['fingering']['assignments']
    assert substitution15.verify(*dec,hands) and keyaudit.scan(*dec)['passed']and ppq==960
    assert mr09.verify(p,dec)==p['mr09']['joined']
    assert reader.performance(p)['midi']==audit.digest(midi)
    assert all(back44.physical(p,m)for m in back44.motions(p))
    return midi,hands
for name,panel,idx,seed in tests:
    tag='source-r069-'+name
    if panel=='Bbm':
        cfg=dict(trials[4]['jobs']['single'],seed=seed,key='Bbm',finish='Bb2*3',
            text='Bb2*3 | Ab2*3 | Db3*3 | Eb3 C3:6*2 | Gb2:763*3 | F2:'+('853' if idx else'85n3')+'*3')
    else:cfg=dict(trials[idx]['jobs']['single'],seed=seed)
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
    q=dict(reading(p),rounds=cfg.get('passes',1))
    extra=panel=='Bbm'
    bank['extra'if extra else'takes'][tag]=dict(config=cfg,take=q)
    trace=p['round024']
    sound=trace['performance54']
    sec=record.clock(p)[1]
    flow=[(i,f)for i,v in enumerate(p['voicelines'])if (f:=v.get('flow54')) and f.get('brush69')]
    ref=audit.read(D/'before.json')['extra'if extra else'cases'][tag]if version=='069'else None
    gesture={}
    if flow:
        (slot,f),=flow
        j=f['brush69']['index']
        at=f['times'][j]
        gesture=dict(slot=slot,voice=f['pitches'][j:j+9],index=j,times=[sec(t/960)for t in f['times'][j:j+9]],
                     ends=[sec(t/960)for t in f['brush69']['release']],history=f['tail64'],
                     bridge=f.get('bridge'),guide=f['brush69']['original'])
    elif extra or name=='control':
        at=round(960*p['structure'][5]['t'])
        if name=='support':
            row=next(x for x in hands if x['pitch']==77 and at<=x['tick']<14400)
            at=row['tick']
        gesture=dict(upper=p['voicelines'][5].get('meet69'),support=checks)
    else:at=0
    target=next(i for i,t in reversed(list(enumerate(q['bass'])))if t<=sec(at/960)+.0001)
    case=dict(seed=p['seed'],instrument=p['instrument'],sha256=audit.digest(midi),events=len(p['bass']),
        seconds=q['length'],contacts=len(hands),archive=spec['checkpoint'],joins=checks,performance=sound,
        gesture=gesture,at=sec(at/960),tick=at,configuration=cfg,
        lower=audit.digest(audit.jsonbytes([(r['tick'],r['end'],r['pitch'],r['track']) for r in hands if r['track']!=2])))
    assert not sound['explicit']
    if version=='069':
        assert sound['status']=='played'
        assert case['contacts']==ref['contacts'] and case['lower']==ref['lower']
        if extra or name=='control':
            assert len(checks)==1 and min(checks[0]['coverage'])>=80
            assert (gesture['upper']is None)==(name in ('control','major'))
        else:
            assert flow and len(gesture['voice'])==9
            if name in ('neighbor','repeat'):assert gesture['bridge']==name
            if name in ('up','down'):assert (gesture['voice'][0]<gesture['voice'][1])==(name=='up')
        plan=sound['wanted_roll']if sound.get('roll') else None
        if plan:plan={k:v for k,v in plan.items()if k!='clock'}
        mode=(sound.get('ending')or{}).get('mode')
        prompted=reader.chains(**cfg,stroke=plan,ending=mode)
        again,other=measure(prompted)
        assert again==midi and other==hands
        report['promptParity'][name]=dict(plan=plan,ending=mode,sameMidi=True,sameHands=True)
        assert (case['sha256']==ref['sha256'])==(name in ('control','major'))
    report['extra'if extra else'cases'][tag]=case
    (out/(tag+'.mid')).write_bytes(midi)
    print(name,case['sha256'][:10],len(hands),'at',round(case["at"],3),'settle',sound.get('ending',{}).get('settle_ms'),flush=True)
    if not extra:report['memoryPairs'].append(dict(name=name,event=target,ids=[tag],at=q['bass'][target]))
report['workerCount']=len(report['cases'])
(out/'source.json').write_bytes(audit.jsonbytes(bank))
(D/('takes.json'if version=='069'else'before.json')).write_text(json.dumps(report,indent=1)+'\n')
