"""All primary examples come from normal Play. Reissue the same plan as a separate parity check."""
from pathlib import Path
import json,sys
D=Path(__file__).resolve().parent
L=D.parents[1]/'local/round062'
sys.path.insert(0,str(D.parent))
from round024.takes import reading
from round054.regression import capture as audit
version=sys.argv[1]
assert version in ('061','062')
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
tests=[('through',16,622009,2),('neighbor',18,622009,2),('together',22,622017,1),
    ('major',4,622017,5),('minor',4,622017,5),('circle',8,547329,1),('flourish',22,547882,5),
    ('binding',2,622013,4)]
def measure(p):
    midi=reader.verified24(p)
    ns,tempo,ppq=dec=keyaudit.decode(midi)
    hands=p['fingering']['assignments']
    assert substitution15.verify(*dec,hands) and keyaudit.scan(*dec)['passed']and ppq==960
    assert mr09.verify(p,dec)==p['mr09']['joined']
    assert reader.performance(p)['midi']==audit.digest(midi)
    assert all(back44.physical(p,m)for m in back44.motions(p))
    return midi,hands
nojoin={}
for name,idx,seed,target in tests:
    tag='source-r062-'+name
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
    extras=[]
    sec=record.clock(p)[1]
    for v in p['voicelines']:
        g=v.get('flow54')
        if not g:continue
        for t,m in g.get('extra62',[]):
            lead=g['pitches'][g['times'].index(t)]
            row,=[r for r in hands if (r['tick'],r['pitch'],r['track'])==(t,m,2)]
            extras.append(dict(at=sec(t/960),off=sec(row['end']/960),key=m,lead=lead,finger=row['finger']))
    case=dict(seed=p['seed'],instrument=p['instrument'],sha256=audit.digest(midi),events=len(p['bass']),
          seconds=q['length'],contacts=len(hands),archive=spec['checkpoint'],joins=checks,performance=sound,extras=extras)
    assert sound['status']=='played' and sound['roll']
    if version=='062':
        plan={k:v for k,v in sound['wanted_roll'].items()if k!='clock'}
        prompted=reader.chains(**cfg,stroke=plan,ending=sound.get('wanted_end'))
        again,other=measure(prompted)
        assert again==midi and other==hands
        report['promptParity'][name]=dict(sameMidi=True,sameHands=True,plan=plan)
        if name in ('through','neighbor','together','major','minor'):assert extras
        if name=='binding':assert p['voicelines'][5]['prior']==(1,71)
        # A temporary in-memory ablation, never packaged in the player.
        if extras:
            from r062 import law62
            fn=law62.forecast
            try:
                law62.forecast=lambda *args:0.
                bare=reader.chains(**cfg)
                ref,other=measure(bare)
            finally:law62.forecast=fn
            assert midi!=ref
            nojoin[name]=dict(reading(bare),sha256=audit.digest(ref))
            case['ablation']=dict(midi=audit.digest(ref),bass_equal=q['bass']==nojoin[name]['bass'])
    report['cases'][tag]=case
    (out/(tag+'.mid')).write_bytes(midi)
    print(name,case['sha256'][:10],len(hands),'at',round(q['bass'][target],2),'extra',[round(v['at'],3)for v in extras],flush=True)
    report['memoryPairs'].append(dict(name=name,event=target,ids=[tag],at=q['bass'][target]))
report['workerCount']=len(report['cases'])
(out/'source.json').write_bytes(audit.jsonbytes(bank))
if version=='062':(L/'isolated.json').write_bytes(audit.jsonbytes(nojoin))
(D/('takes.json'if version=='062'else'before.json')).write_text(json.dumps(report,indent=1)+'\n')
